"""Find when each step of a deck happens in a recording of its narration.

Every step has a cue: the words of the narration it happens on. For a slide,
that's the start of its speaker notes; for a fragment click, it's the words
after its [Animate] tag, which can sit before any word. This script finds where
each cue is spoken in a transcription of the narration, and writes each step's
start time to a file named after the deck, such as
build/cue-times/02-reliability.json:

    {"deck": "02-reliability", "steps": [
      {"id": "004-critical-steps-are-not-optional", "status": "heard",
       "start": 55.44, "score": 1.0,
       "cue": "But this sets off a process", "heard": "But this sets off a process."},
      ...]}

A step's status is one of:

    heard          the cue was found; start is when its first word is spoken
    not heard      the cue wasn't found where it should be, such as a skipped or
                   heavily reworded sentence
    no narration   the slide has no speaker notes, such as the title slide

Every fragment click has to have its own [Animate] tag; the script stops,
naming the slides, if a deck's tags and clicks don't match.

The narration is transcribed locally by Parakeet; transcription.py has how.
Anything it warns about, such as speech it may have lost, is printed after the
cues not heard.

Cues are found in deck order, each after the one before, since the narration
is recorded in that order. So a phrase that recurs, such as "For example,",
matches where its own step says it rather than the first time it's said. A cue
matches on its first CUE_WORDS words, allowing for small ad-libs ("And in a
worst case scenario" for "In a worst case scenario").

    python3 scripts/build_cue_times.py NARRATION DECK OUTPUT_DIR
"""

import argparse
import json
import sys
from pathlib import Path

# The Makefile runs scripts with python3 -I, which leaves the script's own
# folder off the import path, so it's added here for its neighbors.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck import Deck  # noqa: E402
from transcription import transcribe  # noqa: E402

# --- Configuration -----------------------------------------------------------

CUE_WORDS = 6               # how many of a cue's first words are matched
MIN_SCORE = 0.6             # how closely a cue has to match what was heard, from 0 to 1

# --- Matching ----------------------------------------------------------------


def find_cue_times(transcription, deck):
    """Each step's entry for the cue file, in deck order. Each cue is looked
    for after the previous heard cue starts."""
    previous_start = None
    entries = []

    for step in deck.steps:
        if step.cue is None:
            entries.append({"id": step.id, "status": "no narration"})
            continue

        phrase = " ".join(step.cue.split()[:CUE_WORDS])
        found = transcription.find(phrase, after=previous_start)
        if found is None or found.score < MIN_SCORE:
            entries.append({"id": step.id, "status": "not heard", "cue": phrase})
            continue

        entries.append({"id": step.id, "status": "heard", "start": found.start,
                        "score": round(found.score, 2), "cue": phrase, "heard": found.heard})
        previous_start = found.start

    return entries


# --- Entry point -------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("narration", help="the recording of the deck's narration")
    parser.add_argument("deck", type=Path, help="the deck's Markdown file")
    parser.add_argument("output_dir", type=Path, help="folder to write the deck's cue file to")
    args = parser.parse_args()

    # The deck, with each step's cue, checked before the slower transcribing.
    deck = Deck.read(args.deck)
    try:
        deck.validate_animation_cues()
    except ValueError as problem:
        sys.exit(str(problem))

    # The words actually spoken.
    if not args.narration:
        sys.exit("No narration recording given. With make, pass it as NARRATION=file.mp4.")
    if not Path(args.narration).is_file():
        sys.exit(f"No narration recording at {args.narration}")
    transcription = transcribe(Path(args.narration))

    # When each cue is spoken, written to the cue file.
    entries = find_cue_times(transcription, deck)
    output = args.output_dir / f"{deck.name}.json"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"deck": deck.name, "steps": entries}, indent=2) + "\n")

    # A summary, then any step whose cue wasn't heard. The cue file has the
    # detail for every step.
    heard = [entry for entry in entries if entry["status"] == "heard"]
    not_heard = [entry for entry in entries if entry["status"] == "not heard"]
    no_narration = [entry for entry in entries if entry["status"] == "no narration"]
    print(f"{len(deck.slides)} slides, {len(entries)} steps: {len(heard)} heard, "
          f"{len(not_heard)} not heard, {len(no_narration)} with no narration.")
    print(f"Wrote {output}")
    for entry in not_heard:
        print(f"  Not heard: {entry['id']}, looking for \"{entry['cue']}\"")
    for warning in transcription.warnings:
        print(f"  Warning: {warning}")


if __name__ == "__main__":
    main()
