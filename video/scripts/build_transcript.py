"""Write each slide deck's transcript: what's said in its video, as text.

The transcript is read from a teleprompter while recording, attached to the
video in the LMS for learners to read, and timed into the video's captions by
build_captions.py. It's made in one of two ways:

- From the deck's script: its speaker notes, everything after a line starting
  with `Note:` up to the end of each slide. `[Animate]` tags, which mark where
  a slide's next visual change happens, are cues rather than narration, so
  they're removed. A slide without notes, such as the title slide, adds
  nothing.
- From the video, for a deck with no speaker notes at all, when the presenter
  spoke without a script: Parakeet transcribes it (see transcription.py for
  how), with each sentence its own paragraph. Where paragraphs should go is a
  judgment the words alone don't settle, so it's left to whoever tidies the
  transcript: joining sentences is easier than finding where to break them.

A transcript keeps line breaks to a minimum, since a teleprompter scrolls at a
steady speed and wraps long lines itself, and every short line it shows passes
faster than it can be read aloud. From a script, each paragraph is one morph
sequence (consecutive slides sharing both a title and a `data-morph` name), or
one slide that isn't part of a morph, such as a headshot. A paragraph's text is
joined by spaces, and a blank line separates paragraphs.

    python3 scripts/build_transcript.py slides build/transcript
    python3 scripts/build_transcript.py slides/02-reliability.md build/transcript [--video VIDEO]

Given the slides folder, it writes every deck's transcript: every `.md` file in
the folder except README.md. Given one deck's file, it writes only that deck's.
Each becomes a file of the same name in the output folder. A deck with no
speaker notes needs its video, given with --video, which only works for one
deck at a time; without it, the deck is skipped, the script says so, and if
every deck was skipped it stops with an error.
"""

import argparse
import sys
from pathlib import Path

# The Makefile runs scripts with python3 -I, which leaves the script's own
# folder off the import path, so it's added here for its neighbors.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck import Deck  # noqa: E402
from text import split_sentences  # noqa: E402
from transcription import transcribe  # noqa: E402

# --- From the script ---------------------------------------------------------


def sequence_key(slide):
    """Identify the morph sequence a slide belongs to, or None for a slide on its own.

    Neighboring slides with the same key share a paragraph. Slides that change
    title while keeping a morph name, such as the chart turning into an event
    log, start a new paragraph, since the narration moves to a new idea.
    """
    key = None
    if slide.morph is not None:
        key = (slide.title, slide.morph)
    return key


def transcript_from_script(deck):
    """The deck's transcript, from its speaker notes."""
    paragraphs = []
    previous_key = None
    for slide in deck.slides:
        spoken = slide.notes.spoken_text
        if not spoken:
            continue

        key = sequence_key(slide)
        if paragraphs and key is not None and key == previous_key:
            paragraphs[-1] = paragraphs[-1] + " " + spoken
        else:
            paragraphs.append(spoken)
        previous_key = key

    return "\n\n".join(paragraphs) + "\n"


# --- From the video ----------------------------------------------------------


def transcript_from_video(transcription):
    """The video's transcript, as Parakeet heard it, one sentence to a
    paragraph, with sentences found as in split_sentences (text.py)."""
    heard = " ".join(word.text for word in transcription.words)
    paragraphs = [" ".join(sentence) for sentence in split_sentences(heard)]
    return "\n\n".join(paragraphs) + "\n"


# --- Writing the transcripts -------------------------------------------------


def decks(source):
    """The decks to build: the one deck named, or every deck in the slides
    folder, sorted by name."""
    if source.is_file():
        found = [source]
    else:
        found = sorted(path for path in source.glob("*.md") if path.name != "README.md")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path, help="one deck's Markdown file, or the folder holding every deck")
    parser.add_argument("output_dir", type=Path, help="folder to write the transcripts to")
    parser.add_argument("--video", type=Path, help="the deck's finished video, for a deck with no speaker notes")
    args = parser.parse_args()

    found = decks(args.source)
    if not found:
        sys.exit(f"No decks found in {args.source}")
    if args.video is not None and len(found) > 1:
        sys.exit("--video is for one deck at a time: name the deck's file, not the slides folder.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    skipped = 0
    for path in found:
        deck = Deck.read(path)
        output = args.output_dir / path.name
        has_script = any(slide.notes.spoken_text for slide in deck.slides)
        if has_script:
            output.write_text(transcript_from_script(deck))
            print(f"{path} -> {output}")
        elif args.video is not None:
            if not args.video.is_file():
                sys.exit(f"{path} has no speaker notes, so its transcript comes from its video, "
                         f"but there's no video at {args.video}")
            transcription = transcribe(args.video)
            output.write_text(transcript_from_video(transcription))
            print(f"{path} has no speaker notes, so {output} is transcribed from {args.video}")
            for warning in transcription.warnings:
                print(f"  Warning: {warning}")
        else:
            print(f"Skipped {path}: it has no speaker notes, so its transcript comes from its video. "
                  f"Give the video with --video (VIDEO= with make).")
            skipped += 1
    if skipped == len(found):
        sys.exit("No transcripts written.")


if __name__ == "__main__":
    main()
