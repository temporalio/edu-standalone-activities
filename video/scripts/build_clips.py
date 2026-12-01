"""Cut a screen recording of a slide deck into clips, one set per step.

The deck is recorded with ?beep in its address
(slides/plugin/clip-audio-markers.js), so every step forward plays a high tone
and every step back a low one. This script finds the tones in the recording's
audio, follows them through the deck's steps, and writes, for each step it saw:

    052-where-it-breaks-down-animation.mp4   the step's animation, then its hold as recorded
    052-where-it-breaks-down-still.mp4       the step's last frame, held for STILL_SECONDS

The still is a video, encoded like the animation, so it follows on from the
animation in an editor without a shift in color. An image wouldn't: editors and
viewers convert images and video differently.

A step is a slide, or a fragment appearing on it; fragment steps carry -f1,
-f2 and so on after the slide's name. An animation runs from the tone that
enters its step to the tone that leaves it, and the recording's last step runs
to the end of the recording.

A recording covers one deck, from its first slide. It has to step forward
only: a low tone means a step back, and rather than work out which take of a
step to keep, the script stops so the deck can be recorded again. Steps past
the deck's last slide, as when a recording runs on into the next chapter, are
left out.

    python3 scripts/build_clips.py RECORDING DECK OUTPUT_DIR

The clips go in a folder named after the deck inside OUTPUT_DIR, such as
build/clips/02-reliability/, so each deck's clips stay apart. The script stops,
writing nothing, if it finds no tones or a step back.

Clips are re-encoded at a constant 60 frames per second, without sound, so
editors don't trip over the variable frame timing of a screen recording.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

# The Makefile runs scripts with python3 -I, which leaves the script's own
# folder off the import path, so it's added here for deck.py.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck import Deck  # noqa: E402

# --- Configuration -----------------------------------------------------------

# The plugin plays these pitches; change them together.
FORWARD_HZ = 1000
BACK_HZ = 500

TONE_QUALITY = 10           # bandpass Q for each pass of the filter
TONE_FILTER_PASSES = 3      # one pass lets the other tone through loudly enough to count; three don't
# Filtered audio louder than this counts as a tone. The plugin plays at half
# volume, about -6 dB, and a microphone picking the tone back up from the
# speakers adds a much quieter echo, which this level ignores.
TONE_THRESHOLD_DB = -16
TONE_MIN_SECONDS = 0.02     # the shortest sound that counts as a tone
END_MARGIN_SECONDS = 0.1    # longer than a tone, so the end of the file is never mistaken for one
LEAD_SECONDS = 0.05         # cut this far ahead of each tone, since audio can trail the picture slightly
FRAME_RATE = 60
FRAME_SECONDS = 1 / FRAME_RATE
STILL_SECONDS = 0.5         # short to keep builds fast; an editor stretches it to fit the narration

# --- Finding the tones -------------------------------------------------------


def tone_starts(recording, hertz, end_of_recording):
    """The times, in seconds, at which a tone of this pitch starts, in order.

    silencedetect also reports silence ending at the end of the file, which
    isn't a tone, so anything within END_MARGIN_SECONDS of the end is left out.
    """
    bandpass = f"bandpass=f={hertz}:width_type=q:w={TONE_QUALITY}"
    audio_filter = ",".join([bandpass] * TONE_FILTER_PASSES) + (
        f",silencedetect=noise={TONE_THRESHOLD_DB}dB:d={TONE_MIN_SECONDS}"
    )
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats",
         "-i", str(recording),
         "-vn", "-af", audio_filter,
         "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    # silencedetect reports when silence ends, which is when a tone begins. A
    # recording that opens on a tone reports no silence before it, so that tone
    # is missed; the plugin never beeps on the step a recording starts on.
    starts = [float(value) for value in re.findall(r"silence_end: ([0-9.]+)", result.stderr)]
    return [time for time in starts if time < end_of_recording - END_MARGIN_SECONDS]


def recording_seconds(recording):
    """How long the recording is, in seconds, as ffprobe reports it."""
    result = subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "format=duration", "-of", "csv=p=0",
         str(recording)],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


# --- Following the steps -----------------------------------------------------


def stop_if_stepped_back(back_tones):
    """Stop if the recording steps back anywhere."""
    if back_tones:
        sys.exit(f"The recording steps back at {back_tones[0]:.2f}s. "
                 "Record the chapter again without stepping back.")


def step_times(forward_tones, step_ids, end_of_recording):
    """Each step the recording shows, as {step id: (start, end)}.

    The recording opens on the deck's first step, and each forward tone moves
    to the next, so a step runs from one tone to the next. When the recording
    runs on past the deck's last step, that step ends at the next tone and the
    rest are left out.
    """
    boundaries = [0.0] + forward_tones + [end_of_recording]
    return {step_id: (start, end) for step_id, start, end in zip(step_ids, boundaries, boundaries[1:])}


# --- Writing clips -----------------------------------------------------------

# The encoding settings for every clip.
VIDEO_ENCODING = [
    "-an",
    "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p",
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
]


def output_paths(output_dir, step_id):
    """The animation and still files for a step."""
    return (
        output_dir / f"{step_id}-animation.mp4",
        output_dir / f"{step_id}-still.mp4",
    )


def write_animation(recording, start, end, output):
    """Cut the recording from start to end, both moved LEAD_SECONDS earlier,
    and re-encode it at FRAME_RATE. The clip is always at least one frame long."""
    start = max(start - LEAD_SECONDS, 0.0)
    end = max(end - LEAD_SECONDS, start + FRAME_SECONDS)
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-ss", f"{start:.3f}", "-i", str(recording),
         "-t", f"{end - start:.3f}",
         "-vf", f"fps={FRAME_RATE}",
         *VIDEO_ENCODING, str(output)],
        check=True,
    )


def write_still(animation, output):
    """Hold the animation's last frame for STILL_SECONDS.

    The frame stays in the video's own colors throughout, never passing
    through RGB, so the still matches the animation exactly.
    """
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-sseof", f"-{FRAME_SECONDS * 2:.3f}", "-i", str(animation),
         # setpts starts the frame at zero; seeking from the end leaves it a
         # frame late, which editors show as a frame of black.
         "-vf", f"trim=end_frame=1,setpts=PTS-STARTPTS,"
                f"tpad=stop_mode=clone:stop_duration={STILL_SECONDS},fps={FRAME_RATE}",
         "-t", str(STILL_SECONDS),
         "-tune", "stillimage", *VIDEO_ENCODING, str(output)],
        check=True,
    )


# --- Entry point -------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recording", type=Path, help="the screen recording")
    parser.add_argument("deck", type=Path, help="the deck's Markdown file")
    parser.add_argument("output_dir", type=Path, help="folder to put the deck's clip folder in")
    args = parser.parse_args()

    # The steps the deck should show, in order, and the deck's own clip folder.
    deck = Deck.read(args.deck)
    step_ids = [step.id for step in deck.steps]
    output_dir = args.output_dir / deck.name

    # Where the plugin's tones fall in the recording's audio.
    end_of_recording = recording_seconds(args.recording)
    forward_tones = tone_starts(args.recording, FORWARD_HZ, end_of_recording)
    back_tones = tone_starts(args.recording, BACK_HZ, end_of_recording)
    if not forward_tones and not back_tones:
        sys.exit("No tones found. Was the deck opened with ?beep, and does the recorder capture the computer's sound?")

    # Each forward tone moves to the next step, so the tones give each step's
    # start and end. Checked before anything is written, so a bad recording
    # leaves the clip folder as it was.
    stop_if_stepped_back(back_tones)
    times = step_times(forward_tones, step_ids, end_of_recording)
    print(f"{len(forward_tones)} tones, {len(times)} of the deck's {len(step_ids)} steps, into {output_dir}")
    steps_past_the_end = len(forward_tones) + 1 - len(times)
    if steps_past_the_end > 0:
        plural = "step" if steps_past_the_end == 1 else "steps"
        print(f"  Left out {steps_past_the_end} {plural} the recording ran past the end of the deck.")

    # Two clips per step: the animation as recorded, then a short hold of its
    # last frame, made from the animation so the two match.
    output_dir.mkdir(parents=True, exist_ok=True)
    for step_id, (start, end) in times.items():
        animation, still = output_paths(output_dir, step_id)
        write_animation(args.recording, start, end, animation)
        write_still(animation, still)
        print(f"  {step_id}  {start:7.2f}s to {end:7.2f}s")


if __name__ == "__main__":
    main()
