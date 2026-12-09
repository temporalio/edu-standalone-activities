"""Hearing what's said in a recording: every word, with when it starts.

    transcription = transcribe(Path("narration.mp4"))
    transcription.words         every word heard, in order, each a HeardWord:
                                word.text as transcribed, word.start in seconds
    transcription.length        the recording's length, in seconds
    transcription.warnings      messages, if speech may have been lost
    transcription.find(text, after=seconds)
                                where a phrase is spoken, as a Found with how
                                closely it matched

Those are the module's public parts; everything else is how it gets there.
find compares the phrase and the words heard in their normalized form (see
text.py).

The recording is transcribed locally by Parakeet, which gives a time for every
word. It runs through uvx, so uv has to be installed, and it needs a Mac with
Apple silicon. Its output is only read here, so it's written to a temporary
folder that's deleted afterward.

Parakeet can lose the speech that follows a long silence, sometimes for a
minute or more, and recordings have long silences by design: the stretches of
black that mark each cut. So the recording is split at every silence of at
least LONG_SILENCE_SECONDS, and each section between them is transcribed on
its own, starting just before its speech. Each section's word times are moved
by the section's start, so every time is in seconds of the whole recording.
Splitting at silences, rather than at fixed lengths, means no word is ever cut
in two, and nothing has to be stitched back together. Parakeet's own chunking
does both, and can drop whole sentences. Each section is transcribed in one
piece with local attention, which keeps memory use flat however long the
section is.
"""

import difflib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

from text import normalize

# --- Configuration -----------------------------------------------------------

LONG_SILENCE_SECONDS = 2.0         # a silence at least this long starts a new section
SILENCE_LEVEL = "-40dB"            # sound quieter than this counts as silence
SILENCE_MIN_SECONDS = 0.4          # the shortest quiet stretch that counts as a silence
SECTION_LEAD_SECONDS = 0.25        # how much of the silence on either side a section keeps
ONE_SECTION_WARNING_SECONDS = 120  # a recording this long in one section gets a warning

# --- Splitting the recording -------------------------------------------------


class Section(NamedTuple):
    """A stretch of the recording transcribed on its own, in seconds of the
    recording."""
    start: float
    end: float


class Silence(NamedTuple):
    """A stretch of the recording with no sound above SILENCE_LEVEL, in seconds
    of the recording."""
    start: float
    end: float

    @property
    def length(self):
        return self.end - self.start


def find_silences(audio):
    """The silences in the audio, in order. ffmpeg's silencedetect reports each
    silence's end and length; a silence that runs to the end of the file has
    no end reported and is left out, since no section follows it."""
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(audio),
         "-af", f"silencedetect=noise={SILENCE_LEVEL}:d={SILENCE_MIN_SECONDS}", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    reported = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", result.stderr)
    return [Silence(float(end) - float(length), float(end)) for end, length in reported]


def split_at_long_silences(silences, recording_length):
    """The recording's sections: the stretches between its silences of at
    least LONG_SILENCE_SECONDS, each keeping SECTION_LEAD_SECONDS of the
    silence on either side. A section that would hold only that silence, such
    as before a recording that opens quietly, is left out."""
    long_silences = [silence for silence in silences if silence.length >= LONG_SILENCE_SECONDS]
    starts = [0.0] + [silence.end - SECTION_LEAD_SECONDS for silence in long_silences]
    ends = [silence.start + SECTION_LEAD_SECONDS for silence in long_silences] + [recording_length]

    sections = []
    for start, end in zip(starts, ends):
        holds_more_than_silence = end - start > 2 * SECTION_LEAD_SECONDS
        if holds_more_than_silence:
            sections.append(Section(start, end))
    return sections


# --- Transcribing ------------------------------------------------------------


class HeardWord(NamedTuple):
    """A word heard in the recording: as transcribed, and when it starts in
    seconds of the recording."""
    text: str
    start: float


class NormalizedWord(NamedTuple):
    """A word of a heard word's normalized form, when it starts, and the
    place in the transcription's words of the HeardWord it came from. A heard
    word with a hyphen becomes more than one."""
    text: str
    start: float
    heard_index: int


class Found(NamedTuple):
    """A place a phrase was found: when its first word starts, in seconds of
    the recording; how closely it matched, from 0 to 1; and the words heard
    there, as transcribed."""
    start: float
    score: float
    heard: str


class Transcription(NamedTuple):
    """What was heard in a recording: every word, in order, as HeardWords; the
    recording's length in seconds; and warnings, as messages, if speech may
    have been lost."""
    words: list
    length: float
    warnings: list

    def find(self, text, after=None):
        """Where the phrase is spoken, as a Found, among the words heard after
        `after`, in seconds, or among all of them without it. None if none of
        its words were heard there, or it has no words to compare.

        The phrase slides along the words heard, and each window of as many
        words is scored by difflib on how well it lines up with the phrase.
        The best score wins, and of equally good windows, the first. The Found
        runs from the window's first word that lines up with the phrase to its
        last, so a word from a neighboring sentence at either edge of the
        window, which can score as well as the right window when one of the
        phrase's words was said differently, is never taken as part of it.
        """
        phrase = normalize(text).split()
        heard = normalized_heard_words(self.words)
        heard_texts = [word.text for word in heard]

        positions = []
        if phrase:
            positions = [i for i, word in enumerate(heard) if after is None or word.start > after]

        best_score = 0.0
        best_index = None
        for i in positions:
            score = difflib.SequenceMatcher(None, phrase, heard_texts[i:i + len(phrase)]).ratio()
            if score > best_score:
                best_score = score
                best_index = i

        found = None
        if best_index is not None:
            window = heard_texts[best_index:best_index + len(phrase)]
            blocks = [block for block in difflib.SequenceMatcher(None, phrase, window).get_matching_blocks()
                      if block.size > 0]
            first = best_index + blocks[0].b
            last = best_index + blocks[-1].b + blocks[-1].size - 1
            spoken = self.words[heard[first].heard_index:heard[last].heard_index + 1]
            found = Found(heard[first].start, best_score, " ".join(word.text for word in spoken))
        return found


def media_length(media):
    """The length of an audio or video file, in seconds."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(media)],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout)


def transcribe(recording):
    """Parakeet's transcription of the recording, with a time for each word,
    transcribed one section at a time.

    Parakeet works on audio, so the recording's sound is extracted first, in
    the 16 kHz mono it expects, then cut into its sections. Parakeet
    transcribes all of the sections in one run, so its model loads once. The
    audio and Parakeet's output go in a temporary folder, deleted when this
    returns.
    """
    for tool in ("ffmpeg", "ffprobe", "uvx"):
        if shutil.which(tool) is None:
            sys.exit(f"{tool} isn't installed, and transcribing the recording needs it.")

    with tempfile.TemporaryDirectory() as work:
        audio = Path(work) / "recording.wav"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(recording),
             "-vn", "-ac", "1", "-ar", "16000",
             str(audio)],
            check=True,
        )
        sections = split_at_long_silences(find_silences(audio), media_length(audio))

        section_files = [Path(work) / f"section-{number:03d}.wav" for number in range(len(sections))]
        for section, section_file in zip(sections, section_files):
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-ss", str(section.start), "-to", str(section.end), "-i", str(audio),
                 str(section_file)],
                check=True,
            )

        result = subprocess.run(
            ["uvx", "parakeet-mlx", "--chunk-duration", "0", "--local-attention",
             "--output-format", "json", "--output-dir", work, *[str(file) for file in section_files]],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            sys.exit(f"Parakeet couldn't transcribe the recording:\n{result.stderr}")

        words = []
        for section, section_file in zip(sections, section_files):
            parakeet_output = json.loads(section_file.with_suffix(".json").read_text())
            words += parakeet_words(parakeet_output, section.start)
        transcription = Transcription(words, media_length(recording), warnings_about(words, sections))

    return transcription


def warnings_about(words, sections):
    """Signs that speech may have been lost, as messages to print.

    A long recording that stayed in one section had no long silences found,
    so it was transcribed in a single pass, the way Parakeet can lose speech.
    A section with no words in it was either all silence or dropped entirely.
    Either way, words that weren't heard are more likely the transcription's
    fault than the recording's.
    """
    warnings = []

    only_section_is_long = len(sections) == 1 and sections[0].end - sections[0].start > ONE_SECTION_WARNING_SECONDS
    if only_section_is_long:
        warnings.append("The recording was transcribed as one section: no silences of "
                        f"{LONG_SILENCE_SECONDS:g} seconds or more were found below {SILENCE_LEVEL}. "
                        "Parakeet can lose speech in a long single pass.")

    for section in sections:
        words_in_section = [word for word in words if section.start <= word.start < section.end]
        if not words_in_section:
            warnings.append(f"No words were heard from {section.start:.2f}s to {section.end:.2f}s.")

    return warnings


# --- Normalizing the heard words ---------------------------------------------


def normalized_heard_words(heard_words):
    """Every word of the heard words' normalized forms, in order, each a
    NormalizedWord."""
    normalized = []
    for heard_index, word in enumerate(heard_words):
        for part in normalize(word.text).split():
            normalized.append(NormalizedWord(part, word.start, heard_index))
    return normalized


# --- Reading Parakeet's words ------------------------------------------------


def parakeet_words(parakeet_output, offset):
    """Every spoken word in Parakeet's output for one stretch of audio, in
    order, as HeardWords. Parakeet times each word from the start of the audio
    it was given, so `offset`, where that audio starts in the recording, is
    added to every time. Parakeet splits words into tokens; a token that starts
    with a space starts a new word, and any other continues the one before. A
    word with nothing left once normalized, such as a lone dash, is left out."""
    words = []
    for sentence in parakeet_output["sentences"]:
        for token in sentence["tokens"]:
            if token["text"].startswith(" ") or not words:
                words.append([token["text"].strip(), offset + token["start"]])
            else:
                words[-1][0] += token["text"]
    return [HeardWord(text, start) for text, start in words if normalize(text)]
