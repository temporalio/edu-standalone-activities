"""Build a video's captions from its transcript.

The words come from the transcript (see build_transcript.py). Only the timing
comes from the video. Parakeet transcribes the video (see transcription.py
for how), the transcript's words are lined up with the words it heard, in
order, and each transcript word takes the time its match was heard at. A
transcript word with no match, such as "they are" where "they're" was said,
takes a time between its matched neighbors. So spelling and wording are always
the transcript's, and an ad-lib that isn't in it doesn't appear.

A sentence most of whose words weren't heard, such as one cut in the edit, is
taken as not spoken: it's left out of the captions and listed, so its words
never show over something else, and so it can be taken out of the transcript
too. If less than MIN_TRANSCRIPT_HEARD_SHARE of the transcript was heard, the
video probably isn't this transcript's, and it stops rather than write captions
that leave most of it out.

It writes OUTPUT_DIR/<name>.srt, named after the transcript: the captions for
YouTube, a sentence or part of one at a time, at most CAPTION_LINES lines of
CAPTION_LINE_CHARS.

    python3 scripts/build_captions.py TRANSCRIPT VIDEO OUTPUT_DIR
"""

import argparse
import difflib
import sys
from pathlib import Path
from typing import NamedTuple

# The Makefile runs scripts with python3 -I, which leaves the script's own
# folder off the import path, so it's added here for its neighbors.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from text import normalize, split_sentences  # noqa: E402
from transcription import transcribe  # noqa: E402

# --- Configuration -----------------------------------------------------------

MIN_HEARD_SHARE = 0.5             # a sentence counts as spoken when at least this share of its words were heard
MIN_TRANSCRIPT_HEARD_SHARE = 0.5  # below this share of the transcript heard, the video isn't taken as its
CAPTION_LINE_CHARS = 42           # the longest caption line
CAPTION_LINES = 2                 # lines per caption
CAPTION_HOLD_SECONDS = 1.0        # how long a caption stays after its last word starts, if nothing follows sooner
MIN_CAPTION_SECONDS = 0.5         # the shortest a caption shows, when the next one leaves room

# --- Times -------------------------------------------------------------------


def as_clock(seconds):
    """Seconds as YouTube writes a time: m:ss, or h:mm:ss past an hour."""
    whole = int(seconds)
    hours, rest = divmod(whole, 3600)
    minutes, seconds_part = divmod(rest, 60)
    clock = f"{minutes}:{seconds_part:02d}"
    if hours > 0:
        clock = f"{hours}:{minutes:02d}:{seconds_part:02d}"
    return clock


def as_srt_time(seconds):
    """Seconds as an SRT timestamp, hh:mm:ss,mmm."""
    milliseconds = round(seconds * 1000)
    hours, rest = divmod(milliseconds, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    seconds_part, milliseconds = divmod(rest, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds_part:02d},{milliseconds:03d}"


# --- The transcript ----------------------------------------------------------


class Sentence(NamedTuple):
    """A sentence of the transcript: its words as written, and each word's
    time in the video (None until timed)."""
    words: list
    times: list

    @property
    def text(self):
        return " ".join(self.words)


def transcript_sentences(transcript):
    """Every sentence of the transcript file, in order (see split_sentences in
    text.py). A sentence can run on across a paragraph break."""
    return [Sentence(words, [None] * len(words)) for words in split_sentences(transcript.read_text())]


# --- Lining the transcript up with what was heard ----------------------------


class Alignment(NamedTuple):
    """The transcript, timed: the sentences spoken, with every word's time;
    the ones not spoken; and counts of the transcript's words that were heard,
    and of the transcript's words that could be."""
    spoken: list
    unspoken: list
    words_heard: int
    words_hearable: int


def align(words, heard_words):
    """A time for each of the words, in seconds of the video, or None for a
    word that didn't line up with anything heard. Both sides are compared in
    their normalized form (see text.py), and difflib lines them up in order,
    the way diff lines up two versions of a file, so a word can only line up
    with a heard word at the same point in the narration. Each word takes the
    time of the heard word it lines up with. A word that normalizes to
    several, such as "event-sourced", takes the time of the first of them that
    lines up."""
    to_compare = []
    places = []
    for place, word in enumerate(words):
        for part in normalize(word).split():
            to_compare.append(part)
            places.append(place)

    heard = []
    heard_times = []
    for word in heard_words:
        for part in normalize(word.text).split():
            heard.append(part)
            heard_times.append(word.start)

    matcher = difflib.SequenceMatcher(None, to_compare, heard, autojunk=False)
    times = [None] * len(words)
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            place = places[block.a + offset]
            if times[place] is None:
                times[place] = heard_times[block.b + offset]
    return times


def time_the_transcript(sentences, heard_words):
    """The transcript timed from the words heard: each of its words takes the
    time align gives it. A sentence with less than MIN_HEARD_SHARE of its
    hearable words heard is unspoken; in the spoken ones, a word that wasn't
    heard takes a time between the heard words around it. A word with nothing
    to hear, such as a lone dash, doesn't count against its sentence."""
    every_word = [word for sentence in sentences for word in sentence.words]
    times = align(every_word, heard_words)

    spoken = []
    unspoken = []
    words_heard = 0
    words_hearable = 0
    position = 0
    for sentence in sentences:
        sentence_times = times[position:position + len(sentence.words)]
        position += len(sentence.words)
        hearable = [time for word, time in zip(sentence.words, sentence_times) if normalize(word)]
        heard = [time for time in hearable if time is not None]
        words_heard += len(heard)
        words_hearable += len(hearable)
        if not hearable or (heard and len(heard) / len(hearable) >= MIN_HEARD_SHARE):
            spoken.append(sentence._replace(times=sentence_times))
        else:
            unspoken.append(sentence)
    return Alignment(fill_gaps(spoken), unspoken, words_heard, words_hearable)


def fill_gaps(sentences):
    """The sentences with every unheard word given a time: evenly spaced
    between the heard words around it, or the nearest heard word's time at
    either end."""
    flat = [time for sentence in sentences for time in sentence.times]
    previous_known = [None] * len(flat)
    last = None
    for i, time in enumerate(flat):
        if time is not None:
            last = i
        previous_known[i] = last
    next_known = [None] * len(flat)
    following = None
    for i in range(len(flat) - 1, -1, -1):
        if flat[i] is not None:
            following = i
        next_known[i] = following

    filled = list(flat)
    for i, time in enumerate(flat):
        if time is None:
            left = previous_known[i]
            right = next_known[i]
            if left is not None and right is not None:
                filled[i] = flat[left] + (flat[right] - flat[left]) * (i - left) / (right - left)
            elif left is not None:
                filled[i] = flat[left]
            else:
                filled[i] = flat[right]

    timed = []
    position = 0
    for sentence in sentences:
        count = len(sentence.words)
        timed.append(sentence._replace(times=filled[position:position + count]))
        position += count
    return timed


# --- Captions ----------------------------------------------------------------


class Caption(NamedTuple):
    """One caption: when it shows and goes, in seconds of the video, and its
    lines of text."""
    start: float
    end: float
    lines: list


class Piece(NamedTuple):
    """A run of a sentence's words that fits one caption, and their times."""
    words: list
    times: list


def caption_lines(words):
    """Words broken into lines of at most CAPTION_LINE_CHARS, at spaces. Two
    lines are balanced, broken at the space that leaves them closest in
    length, so a caption never ends on one stray word. A single word longer
    than a line gets a line to itself."""
    lines = []
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if line and len(candidate) > CAPTION_LINE_CHARS:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)

    if len(lines) == 2:
        best = None
        for split in range(1, len(words)):
            first = " ".join(words[:split])
            second = " ".join(words[split:])
            fits = len(first) <= CAPTION_LINE_CHARS and len(second) <= CAPTION_LINE_CHARS
            closer = best is None or abs(len(first) - len(second)) < abs(len(best[0]) - len(best[1]))
            if fits and closer:
                best = (first, second)
        if best is not None:
            lines = list(best)
    return lines


def caption_pieces(sentences):
    """Each sentence cut into runs of words that fit CAPTION_LINES lines."""
    pieces = []
    for sentence in sentences:
        words = []
        times = []
        for word, time in zip(sentence.words, sentence.times):
            if words and len(caption_lines(words + [word])) > CAPTION_LINES:
                pieces.append(Piece(words, times))
                words = []
                times = []
            words.append(word)
            times.append(time)
        if words:
            pieces.append(Piece(words, times))
    return pieces


def captions(sentences, length):
    """The captions: each piece of a sentence starts on its first word's time
    and ends CAPTION_HOLD_SECONDS after its last word starts, but never after
    the next caption starts or the video ends. A caption shows for at least
    MIN_CAPTION_SECONDS when the next one leaves room. Pieces whose first words
    share a time, such as unheard words at the very start or end, which all
    take their nearest heard word's time, start MIN_CAPTION_SECONDS apart, so
    none is left with no time on screen."""
    pieces = caption_pieces(sentences)
    starts = []
    for piece in pieces:
        start = piece.times[0]
        if starts:
            start = max(start, starts[-1] + MIN_CAPTION_SECONDS)
        starts.append(min(start, length))

    result = []
    for i, (piece, start) in enumerate(zip(pieces, starts)):
        limit = length
        if i + 1 < len(pieces):
            limit = min(limit, starts[i + 1])
        end = min(max(piece.times[-1] + CAPTION_HOLD_SECONDS, start + MIN_CAPTION_SECONDS), limit)
        result.append(Caption(start, end, caption_lines(piece.words)))
    return result


def caption_problems(caption_list, sentences, length):
    """Every way the captions break what they promise, as messages: in order,
    not overlapping, each on screen for some time, inside the video, no more
    than CAPTION_LINES lines of CAPTION_LINE_CHARS each (a single longer word
    gets a line of its own), and holding exactly the sentences' words, in
    order, each once. Empty if there are none."""
    problems = []
    previous_end = 0.0
    for number, caption in enumerate(caption_list, start=1):
        if caption.start < previous_end:
            problems.append(f"Caption {number} starts at {caption.start:.2f}s, before the one before it ends.")
        if caption.end <= caption.start:
            problems.append(f"Caption {number} has no time on screen.")
        if caption.end > length:
            problems.append(f"Caption {number} ends at {caption.end:.2f}s, after the video ends.")
        if len(caption.lines) > CAPTION_LINES:
            problems.append(f"Caption {number} has {len(caption.lines)} lines.")
        for line in caption.lines:
            if len(line) > CAPTION_LINE_CHARS and " " in line:
                problems.append(f'Caption {number} has a line of {len(line)} characters: "{line}"')
        previous_end = caption.end

    caption_words = [word for caption in caption_list for line in caption.lines for word in line.split()]
    sentence_words = [word for sentence in sentences for word in sentence.words]
    if caption_words != sentence_words:
        problems.append("The captions' words aren't exactly the sentences' words, in order.")
    return problems


def as_srt(caption_list):
    """The captions in SubRip (.srt) form, numbered from 1."""
    blocks = []
    for number, caption in enumerate(caption_list, start=1):
        timing = f"{as_srt_time(caption.start)} --> {as_srt_time(caption.end)}"
        blocks.append(f"{number}\n{timing}\n" + "\n".join(caption.lines))
    return "\n\n".join(blocks) + "\n"


# --- Building the captions -------------------------------------------------


def build(args):
    if not args.transcript.is_file():
        sys.exit(f"No transcript at {args.transcript}")
    if not args.video.is_file():
        sys.exit(f"No video at {args.video}")
    sentences = transcript_sentences(args.transcript)
    transcription = transcribe(args.video)
    length = transcription.length

    alignment = time_the_transcript(sentences, transcription.words)
    share = 0.0
    if alignment.words_hearable > 0:
        share = alignment.words_heard / alignment.words_hearable
    print(f"Heard {alignment.words_heard} of the transcript's {alignment.words_hearable} words ({share:.0%}), "
          f"in {len(transcription.words)} words transcribed")
    if share < MIN_TRANSCRIPT_HEARD_SHARE:
        sys.exit(f"Only {share:.0%} of {args.transcript} was heard in {args.video}, under "
                 f"{MIN_TRANSCRIPT_HEARD_SHARE:.0%}. Is it this video's transcript?")

    caption_list = captions(alignment.spoken, length)
    problems = caption_problems(caption_list, alignment.spoken, length)
    if problems:
        sys.exit("The captions came out wrong:\n  " + "\n  ".join(problems))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / f"{args.transcript.stem}.srt"
    output.write_text(as_srt(caption_list))
    print(f"{len(alignment.spoken)} sentences spoken, {len(alignment.unspoken)} not spoken, "
          f"{len(caption_list)} captions, video {as_clock(length)} long")
    print(f"Wrote {output}")
    for sentence in alignment.unspoken:
        print(f"  Not spoken: {sentence.text}")
    for warning in transcription.warnings:
        print(f"  Warning: {warning}")


# --- Entry point -------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("transcript", type=Path, help="the video's transcript, from build_transcript.py")
    parser.add_argument("video", type=Path, help="the finished video")
    parser.add_argument("output_dir", type=Path, help="folder to write the captions to")
    build(parser.parse_args())


if __name__ == "__main__":
    main()
