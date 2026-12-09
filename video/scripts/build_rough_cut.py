# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow==11.3.0"]
# ///
"""Render a rough cut of a deck's video from its camera recording and slide clips.

The rough cut is laid out like an edit in a video editor: a timeline with
clips on tracks.

- The camera track holds camera clips, cut from the camera recording of the
  narration and laid end to end. The recording can be one take, or several
  joined with a stretch of black between them to mark each cut; the black is
  left out, so each camera clip is one stretch between cuts. The recording's
  sound, the narration, plays under the whole video.
- The slide track holds a slide clip for each slide step, from its cue time,
  less LEAD_SECONDS, to the next step's, or to the end of the timeline for
  the last step. A slide clip plays the step's animation, cut short if the
  next step comes first, then holds its last frame. The first slide clip
  after a change of layout, or after a bumper, uses only its still, since its
  animation opens on the slide before it, which isn't what was just on screen.
  Any change of picture that involves the full-frame camera or a bumper (a
  slide coming in or going out from a headshot, a bumper starting) moves to a
  cut within SWITCH_MIN_SECONDS of it, so the cut's jump hides under the
  change of picture. Changes between two slides stay put, since the camera
  stays in the inset.
- The inset track puts the camera back on top of each slide clip, as set by
  its slide's layout.

Where the slide track has a gap, during a headshot, the camera fills the frame.
A headshot opens wide, and its framing switches between wide and close at each
step boundary inside it, to keep a long headshot moving, and at each cut inside
it, where the switch makes the cut's jump read as a change of framing.

If a slide is marked with data-bumper and a bumper video is given (the DevRel
logo reveal), the bumper plays full frame, with its own audio track (silent for the DevRel logo reveal, so only the music is heard under it), where that slide
falls: the narration stops for it and picks up after. It replaces the slide,
which has no narration of its own, and can't have fragments. Any number of
slides can be marked. A marked slide at the end of the deck closes the video:
the recording is cut CLOSING_BEAT_SECONDS after the last word, and the bumper
plays from there.

The narration is brought to NARRATION_LOUDNESS. If music is given, it opens and
closes the video, ducked under the narration: while the presenter speaks it
sits well below the voice, and when they stop it comes back up. The narration
alone does the ducking, so the bumper's own sound doesn't push the music down.

- The opening plays the start of the track from the start of the video, so it
  swells into the first bumper whenever the hook ends, and fades out once the
  bumper is over. Without a bumper after the hook, it's left out.
- The closing plays the end of the track under the closing bumper, timed so
  the track's own ending lands on the video's last frame. It fades in
  CLOSING_OVERLAP_SECONDS before the bumper, under the presenter's last words.
  Without a closing bumper, it's left out.

If the deck's first slide names a presenter, a lower third with their name and
title fades in over the opening, holds, and fades back out, finishing before
the bumper when there is one. It's drawn by build_lower_third.py, with Pillow.

The three layouts look like this:

- headshot: the camera full frame.
- side-by-side: the slide full frame, with the camera covering the left half,
  where the deck shows its placeholder photo.
- default: the slide full frame, with the camera as a ringed circle in the
  bottom-right corner.

The script reads what the other scripts write: the deck's cue file from
`make cue-times`, in CUE_TIMES_DIR/<deck>.json, and its clips from
`make clips`, in CLIPS_DIR/<deck>/. It writes OUTPUT_DIR/<deck>.mp4, in 4K at
60 fps with the narration's audio. A step whose cue wasn't heard is left out,
and the script says so. Rendering is slow, so it first checks that the cue file
matches the deck and that every clip it needs is there.

The camera crops (FACE_CROP, CLOSE_UP_CROP and STRIP_CROP) are fixed boxes in
the camera's 4K frame, so they hold only while the camera stays where it is.

The file reads from the domain outward: the timeline and its clips, then the
inputs the timeline is built from, then the rendering, then ffmpeg, which does
the video work for the inputs and the rendering alike.

It runs through uv, which fetches Pillow, listed at the top of this file, the
first time:

    uv run scripts/build_rough_cut.py NARRATION DECK CUE_TIMES_DIR CLIPS_DIR OUTPUT_DIR [--bumper BUMPER] [--music MUSIC]
"""

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

# The script's own folder may not be on the import path (python3 -I leaves it
# off), so it's added here for deck.py and build_lower_third.py.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_lower_third import check_fits as check_lower_third_fits  # noqa: E402
from build_lower_third import draw as draw_lower_third  # noqa: E402
from deck import Deck  # noqa: E402

# --- Configuration -----------------------------------------------------------

LEAD_SECONDS = 0.15            # show a slide just before its first word is heard
BLACK_MIN_SECONDS = 0.1        # black shorter than this in the camera recording isn't a cut
SWITCH_MIN_SECONDS = 1.0       # framing held for less than this would flash, so switches are kept this far apart
FRAME_RATE = 60
ENCODING = ["-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]

# The camera's frame and the rough cut's, in pixels.
FRAME_WIDTH = 3840
FRAME_HEIGHT = 2160

# The circle in the corner, in pixels of the frame.
CIRCLE_DIAMETER = 480
RING_WIDTH = 8
RING_COLOR = "0x444CE7"        # the deck's brand color (--pal-brand-loud in temporal.css)
CORNER_MARGIN = 72

# Where the face is in the camera's frame, and the square around it that the
# circle shows.
FACE_CENTER_X = 2040
FACE_CENTER_Y = 1050
FACE_SIZE = 2100
FACE_CROP = f"{FACE_SIZE}:{FACE_SIZE}:{FACE_CENTER_X - FACE_SIZE // 2}:{FACE_CENTER_Y - FACE_SIZE // 2}"

# A close-up: the camera's frame, magnified CLOSE_UP_ZOOM times around the face.
CLOSE_UP_ZOOM = 1.25
CLOSE_UP_WIDTH = round(FRAME_WIDTH / CLOSE_UP_ZOOM)
CLOSE_UP_HEIGHT = round(FRAME_HEIGHT / CLOSE_UP_ZOOM)
CLOSE_UP_X = min(max(FACE_CENTER_X - CLOSE_UP_WIDTH // 2, 0), FRAME_WIDTH - CLOSE_UP_WIDTH)
CLOSE_UP_Y = min(max(FACE_CENTER_Y - CLOSE_UP_HEIGHT // 2, 0), FRAME_HEIGHT - CLOSE_UP_HEIGHT)
CLOSE_UP_CROP = f"{CLOSE_UP_WIDTH}:{CLOSE_UP_HEIGHT}:{CLOSE_UP_X}:{CLOSE_UP_Y}"

# The camera strip for side-by-side slides: the left half of the frame, cut
# from the camera at full size, centered on the face.
STRIP_CROP = "1920:2160:1080:0"

# The lower third: when it comes in, how long it stays, and how it moves.
LOWER_THIRD_START_SECONDS = 2.0
LOWER_THIRD_CLEAR_SECONDS = 2.0   # time on camera, without the card, before the bumper
LOWER_THIRD_SECONDS = 6.0
LOWER_THIRD_FADE_SECONDS = 0.5    # how long it takes to fade in, and to fade out

# The sound: how loud the narration is, and how the opening music sits under it.
NARRATION_LOUDNESS = "I=-16:TP=-1.5:LRA=11"   # loudnorm target: -16 LUFS, about where speech in online video sits
MUSIC_LEVEL_DB = -2                           # the music against the narration's loudness, when nothing ducks it
MUSIC_FADE_SECONDS = 2.5                      # how long the music takes to fade out after the bumper
OPENING_FADE_IN_SECONDS = 2.0                 # how long the opening music takes to fade in, so it rises under the voice instead of starting at full level
SILENCE_DB = -60                              # where the fade ends: low enough to be gone under the voice
CLOSING_OVERLAP_SECONDS = 4.0                 # how long the closing music plays under the last words; short, since viewers leave once music signals the end
CLOSING_FADE_IN_SECONDS = 2.0                 # how long the closing music takes to fade in
CLOSING_BEAT_SECONDS = 0.5                    # the pause after the last word before the closing bumper
TRACK_SILENCE = "n=-50dB:d=0.5"               # what counts as silence at the end of a track (silencedetect)
SPEECH_SILENCE = "n=-40dB:d=0.5"              # what counts as silence after the last word in the camera recording
# How hard the narration pushes the music down (about 17 dB under the voice),
# how quickly (attack, in ms), and how slowly it comes back when the voice stops
# (release, in ms). A slower release swells more gently, and pumps less in pauses.
DUCKING = "threshold=0.02:ratio=8:attack=60:release=1200:detection=rms"
SOUND_FORMAT = "aformat=sample_rates=48000:channel_layouts=stereo"

# --- Laying out the timeline -------------------------------------------------


class CameraClip(NamedTuple):
    """A stretch of the camera recording between cuts, in seconds of the
    recording. Camera clips are laid end to end on the camera track."""
    source_start: float
    source_end: float

    @property
    def length(self):
        return self.source_end - self.source_start


class SlideClip(NamedTuple):
    """A slide step's clip on the slide track, in seconds of the rough cut. A
    clip that's still only shows its step's still in place of its animation."""
    step_id: str
    layout: str
    start: float
    end: float
    still_only: bool

    @property
    def length(self):
        return self.end - self.start


class Cuts:
    """The cuts in a camera recording: the stretches of black, as (start, end)
    seconds of the recording in order, that mark where one take ends and the
    next begins. The black is left out of the timeline."""

    def __init__(self, black_stretches):
        self.black_stretches = black_stretches

    @property
    def count(self):
        return len(self.black_stretches)

    def camera_clips(self, recording_length):
        """The recording's stretches between its cuts, for a recording
        `recording_length` seconds long."""
        clips = []
        start = 0.0
        for black_start, black_end in self.black_stretches:
            if black_start > start:
                clips.append(CameraClip(start, black_start))
            start = black_end
        if start < recording_length:
            clips.append(CameraClip(start, recording_length))
        return clips

    def on_timeline(self, time):
        """Where `time` in the recording lands on the timeline: earlier by all
        the black before it."""
        removed = 0.0
        for black_start, black_end in self.black_stretches:
            if black_end <= time:
                removed += black_end - black_start
            elif black_start < time:
                removed += time - black_start
        return time - removed


class CloseUp(NamedTuple):
    """A stretch of the rough cut, in seconds, where the camera is framed close
    rather than wide."""
    start: float
    end: float


class LowerThird(NamedTuple):
    """The presenter's name and title, shown over the rough cut from start to
    end, in seconds."""
    presenter: object
    start: float
    end: float


class Bumper(NamedTuple):
    """A video played full frame at `at` seconds of the narration's timeline,
    for `length` seconds, while the narration waits. A closing bumper comes
    after the last word and ends the video."""
    path: Path
    at: float
    length: float
    closing: bool


class BumperPlace(NamedTuple):
    """Where a slide marked data-bumper falls among the heard steps: the heard
    step before it and the one after it, each None at an end of the deck."""
    before: object
    after: object


class MusicTrack(NamedTuple):
    """A music file, and where its sound ends, in seconds of the track, before
    any silence at the end of the file."""
    path: Path
    ending: float


class OpeningMusic(NamedTuple):
    """The start of the track under the hook and the bumper: it plays from the
    start of the video, and fades out from `fade_at`, in seconds of the video,
    when the bumper ends."""
    track: MusicTrack
    fade_at: float


class ClosingMusic(NamedTuple):
    """The end of the track under the last words and the closing bumper: from
    `track_start`, in seconds of the track, to its ending, played from `start`,
    in seconds of the video, so the track ends with the video."""
    track: MusicTrack
    start: float
    track_start: float


class Switch(NamedTuple):
    """A point in a headshot, in seconds of the rough cut, where the framing
    switches between wide and close, and whether a cut falls there."""
    time: float
    at_cut: bool


class HeardStep(NamedTuple):
    """A step whose cue was heard: when it starts on the timeline, and its
    slide's layout."""
    id: str
    start: float
    layout: str


class Timeline(NamedTuple):
    """The rough cut's clips, track by track, where the camera is framed close,
    its lower third (or None), its bumpers, in order, and its opening and
    closing music, each or None. The inset track follows the slide track, so it
    has no clips of its own. Times are in seconds of the narration's timeline;
    each bumper is spliced in when the timeline is rendered, so everything
    after it plays that much later in the video. The music's times are in
    seconds of the video."""
    camera_clips: list
    slide_clips: list
    close_ups: list
    lower_third: object
    bumpers: list
    opening_music: object
    closing_music: object

    @property
    def length(self):
        """The narration's timeline in seconds, without the bumpers."""
        return self._length_of(self.camera_clips)

    @property
    def video_length(self):
        """The rough cut's length in seconds, with the bumpers."""
        return self.length + sum(bumper.length for bumper in self.bumpers)

    @classmethod
    def lay_out(cls, deck, cue_times, cuts, recording_length, last_word_end, bumper_video, music_track):
        """The timeline for a deck, from its cue times and the camera
        recording's cuts, with the bumper video, a (path, length) pair, or
        None, and the MusicTrack, or None. `last_word_end` is where the
        presenter stops speaking, in seconds of the recording. Prints each step
        that's left out, and why."""
        camera_clips = cuts.camera_clips(recording_length)
        steps = cls._heard_steps(deck, cue_times, cuts)
        bumper_places = cls._bumper_places(deck, steps)
        if bumper_video is None:
            bumper_places = []

        # A closing bumper, with no step after it, comes a beat after the last
        # word, so the rest of the recording is cut.
        if bumper_places and bumper_places[-1].after is None:
            end = cuts.on_timeline(last_word_end) + CLOSING_BEAT_SECONDS
            camera_clips = cls._cut_at(camera_clips, end)

        length = cls._length_of(camera_clips)
        steps_after_bumpers = {place.after.id for place in bumper_places if place.after is not None}
        cut_times = cls._cut_times(camera_clips)
        bumpers = [cls._bumper(place, length, bumper_video) for place in bumper_places]
        slide_clips, bumpers = cls._snap_to_cuts(cls._slide_clips(steps, length, steps_after_bumpers),
                                                 bumpers, cut_times, length)
        bumper_times = [bumper.at for bumper in bumpers]
        close_ups = cls._close_ups(cut_times, steps, slide_clips, length, bumper_times)

        # The lower third goes over the hook, which opens on the presenter, so
        # it's never laid over a slide; with a bumper, it's gone before it.
        lower_third = None
        if deck.presenter is not None:
            start = LOWER_THIRD_START_SECONDS
            end = start + LOWER_THIRD_SECONDS
            if bumpers:
                end = min(end, bumpers[0].at)
            lower_third = LowerThird(deck.presenter, start, end)

        opening_music, closing_music = cls._music(music_track, bumpers)
        return cls(camera_clips, slide_clips, close_ups, lower_third, bumpers, opening_music, closing_music)

    @staticmethod
    def _music(music_track, bumpers):
        """The opening and closing music, each or None. The opening ends with
        the first bumper, so it needs one after the hook; the closing plays
        through the closing bumper, so it needs one at the end. The closing is
        left out if it would start before the opening has faded out, since the
        two would overlap."""
        opening_music = None
        closing_music = None
        if music_track is not None:
            # Where each bumper starts in the video: later by every bumper before it.
            video_starts = []
            earlier = 0.0
            for bumper in bumpers:
                video_starts.append(bumper.at + earlier)
                earlier += bumper.length

            opening_end = 0.0
            if bumpers and not bumpers[0].closing:
                opening_music = OpeningMusic(music_track, video_starts[0] + bumpers[0].length)
                opening_end = opening_music.fade_at + MUSIC_FADE_SECONDS

            if bumpers and bumpers[-1].closing:
                closing_length = min(CLOSING_OVERLAP_SECONDS + bumpers[-1].length, music_track.ending)
                start = video_starts[-1] + bumpers[-1].length - closing_length
                if start >= opening_end:
                    closing_music = ClosingMusic(music_track, start, music_track.ending - closing_length)
        return opening_music, closing_music

    @staticmethod
    def _bumper_places(deck, steps):
        """A BumperPlace for each slide marked data-bumper, in deck order. A
        bumper slide has no fragments, so each one is a single step."""
        order = {step.id: i for i, step in enumerate(deck.steps)}
        marked = [i for i, step in enumerate(deck.steps) if step.slide.data("bumper") is not None]
        places = []
        for position in marked:
            before = [step for step in steps if order[step.id] < position]
            after = [step for step in steps if order[step.id] > position]
            step_before = None
            step_after = None
            if before:
                step_before = before[-1]
            if after:
                step_after = after[0]
            places.append(BumperPlace(step_before, step_after))
        return places

    @staticmethod
    def _bumper(place, timeline_length, bumper_video):
        """A bumper where the picture changes for the step after its place, or
        at the end of the timeline if no step follows. A slide comes in
        LEAD_SECONDS before its step, and so does a headshot that follows a
        slide, since the slide before it ends then. Between two headshots, the
        framing switches on the step itself, so the bumper goes there, or a few
        frames of the previous framing would show after it."""
        path, length = bumper_video
        between_headshots = (place.after is not None and place.after.layout == "headshot"
                             and (place.before is None or place.before.layout == "headshot"))
        if place.after is None:
            bumper = Bumper(path, timeline_length, length, closing=True)
        elif between_headshots:
            bumper = Bumper(path, place.after.start, length, closing=False)
        else:
            bumper = Bumper(path, max(place.after.start - LEAD_SECONDS, 0.0), length, closing=False)
        return bumper

    @staticmethod
    def _cut_at(camera_clips, end):
        """The camera clips up to `end` seconds of the timeline, with the clip
        that crosses it shortened, and any after it left out."""
        kept = []
        position = 0.0
        for clip in camera_clips:
            if position + clip.length <= end:
                kept.append(clip)
            elif position < end:
                kept.append(CameraClip(clip.source_start, clip.source_start + end - position))
            position += clip.length
        return kept

    @staticmethod
    def _snap_to_cuts(slide_clips, bumpers, cut_times, timeline_length):
        """The slide clips and bumpers, with every change of picture that
        involves the full-frame camera or a bumper moved to a cut within
        SWITCH_MIN_SECONDS of it, so the cut's jump hides under the change
        instead of showing a moment before or after it.

        A change of picture is a boundary: every slide edge and bumper that
        falls at the same moment, such as a slide going out where a bumper
        comes in, or a slide coming in where a headshot ends. The whole
        boundary moves together, so its two sides never come apart. A boundary
        between two slides, with no bumper, stays where it is: the camera stays
        in the inset, where a cut barely shows. A boundary with a bumper moves
        only to a cut before it, since moving it later would splice the bumper
        into the next words. Of the cuts in reach, the nearest wins. A boundary
        never moves before the one before it or past the one after it, and
        never shortens a slide to less than SWITCH_MIN_SECONDS, or what was
        already shorter. The very start and end of the timeline aren't changes
        of picture, so a slide edge there stays put."""
        edges = []
        for i, clip in enumerate(slide_clips):
            edges.append((clip.start, "start", i))
            edges.append((clip.end, "end", i))
        for i, bumper in enumerate(bumpers):
            if not bumper.closing:
                edges.append((bumper.at, "bumper", i))

        boundaries = []
        for time, kind, index in sorted(edges):
            if boundaries and abs(boundaries[-1]["time"] - time) < 1e-6:
                boundaries[-1]["edges"].append((kind, index))
            else:
                boundaries.append({"time": time, "edges": [(kind, index)]})

        starts = [clip.start for clip in slide_clips]
        ends = [clip.end for clip in slide_clips]
        bumper_times = [bumper.at for bumper in bumpers]
        floor = -math.inf
        for position, boundary in enumerate(boundaries):
            time = boundary["time"]
            next_time = math.inf
            if position + 1 < len(boundaries):
                next_time = boundaries[position + 1]["time"]
            kinds = {kind for kind, _ in boundary["edges"]}
            has_bumper = "bumper" in kinds
            between_slides = not has_bumper and kinds == {"start", "end"}
            at_an_end = time <= 0.0 or time >= timeline_length
            reach_after = SWITCH_MIN_SECONDS
            if has_bumper:
                reach_after = 0.0
            in_reach = [cut for cut in cut_times
                        if time - SWITCH_MIN_SECONDS <= cut <= time + reach_after and floor <= cut <= next_time]

            target = time
            if in_reach and not between_slides and not at_an_end:
                target = min(in_reach, key=lambda cut: (abs(cut - time), cut))
            # A slide on either side of the boundary keeps at least a second,
            # or its own length if that was already shorter.
            for kind, index in boundary["edges"]:
                if kind == "start" and ends[index] - target < min(SWITCH_MIN_SECONDS, slide_clips[index].length):
                    target = time
                if kind == "end" and target - starts[index] < min(SWITCH_MIN_SECONDS, slide_clips[index].length):
                    target = time

            for kind, index in boundary["edges"]:
                if kind == "start":
                    starts[index] = target
                elif kind == "end":
                    ends[index] = target
                else:
                    bumper_times[index] = target
            floor = target

        snapped_clips = [clip._replace(start=start, end=end) for clip, start, end in zip(slide_clips, starts, ends)]
        snapped_bumpers = [bumper._replace(at=at) for bumper, at in zip(bumpers, bumper_times)]
        return snapped_clips, snapped_bumpers

    @staticmethod
    def _cut_times(camera_clips):
        """Where each cut falls on the timeline: between one camera clip and
        the next."""
        times = []
        position = 0.0
        for clip in camera_clips[:len(camera_clips) - 1]:
            position += clip.length
            times.append(position)
        return times

    @classmethod
    def _close_ups(cls, cut_times, steps, slide_clips, timeline_length, bumper_times):
        """The close-ups in every headshot. A headshot opens wide and toggles
        between wide and close at each of its switches, so every other stretch
        between switches is a close-up, ending at the next switch or at the
        headshot's end. A switch too close to the headshot's end is left out,
        since a slide comes in to cover it almost at once. A step boundary too
        close to the headshot's start is left out too, or the opening framing
        would flash; a cut there still switches, to hide its jump. A bumper ends
        a headshot, so the camera comes back from it wide."""
        close_ups = []
        for headshot_start, headshot_end in cls._headshots(slide_clips, timeline_length, bumper_times):
            cuts = [cut for cut in cut_times if headshot_start < cut < headshot_end]
            boundaries = [step.start for step in cls._steps_after_a_headshot(steps)
                          if headshot_start + SWITCH_MIN_SECONDS <= step.start < headshot_end]
            switches = [switch for switch in cls._switches(cuts, boundaries)
                        if headshot_end - switch.time >= SWITCH_MIN_SECONDS]
            for i in range(0, len(switches), 2):
                if i + 1 < len(switches):
                    close_up_end = switches[i + 1].time
                else:
                    close_up_end = headshot_end
                close_ups.append(CloseUp(switches[i].time, close_up_end))
        return close_ups

    @staticmethod
    def _headshots(slide_clips, timeline_length, bumper_times):
        """The (start, end) of every headshot: each gap in the slide track,
        where the camera fills the frame, split in two wherever a bumper falls
        inside it."""
        gaps = []
        position = 0.0
        for clip in slide_clips:
            if clip.start > position:
                gaps.append((position, clip.start))
            position = clip.end
        if position < timeline_length:
            gaps.append((position, timeline_length))

        headshots = []
        for gap_start, gap_end in gaps:
            splits = [time for time in bumper_times if gap_start < time < gap_end]
            edges = [gap_start] + splits + [gap_end]
            headshots.extend(zip(edges, edges[1:]))
        return headshots

    @staticmethod
    def _steps_after_a_headshot(steps):
        """The headshot steps that follow another headshot step, each one a step
        boundary inside a headshot."""
        return [step for previous, step in zip(steps, steps[1:])
                if previous.layout == "headshot" and step.layout == "headshot"]

    @staticmethod
    def _switches(cuts, boundaries):
        """A Switch at each cut and step boundary, in order, with any that fall
        within SWITCH_MIN_SECONDS of the one before merged into it. A merged
        switch moves to a cut among them, so the cut stays hidden."""
        points = sorted([Switch(cut, at_cut=True) for cut in cuts]
                        + [Switch(boundary, at_cut=False) for boundary in boundaries])
        switches = []
        for point in points:
            if not switches or point.time - switches[len(switches) - 1].time >= SWITCH_MIN_SECONDS:
                switches.append(point)
            elif point.at_cut and not switches[len(switches) - 1].at_cut:
                switches[len(switches) - 1] = point
        return switches

    @staticmethod
    def _length_of(camera_clips):
        """The length of a timeline with these camera clips: the clips, end to end."""
        return sum(clip.length for clip in camera_clips)

    @staticmethod
    def _heard_steps(deck, cue_times, cuts):
        """A HeardStep for every step whose cue was heard, in deck order."""
        layouts = {step.id: step.slide.layout for step in deck.steps}
        steps = []
        for entry in cue_times:
            if entry["status"] == "heard":
                steps.append(HeardStep(entry["id"], cuts.on_timeline(entry["start"]), layouts[entry["id"]]))
            else:
                print(f"  Left out {entry['id']} ({entry['status']})")
        return steps

    @staticmethod
    def _slide_clips(steps, timeline_length, steps_after_bumpers):
        """A SlideClip for every step that isn't a headshot, each lasting until
        LEAD_SECONDS before the next step starts, or until the end of the
        timeline. A clip after a change of layout, or after a bumper (a step
        in `steps_after_bumpers`), shows only its still."""
        clips = []
        for i, step in enumerate(steps):
            if step.layout != "headshot":
                if i + 1 < len(steps):
                    end = steps[i + 1].start - LEAD_SECONDS
                else:
                    end = timeline_length
                layout_changed = i == 0 or steps[i - 1].layout != step.layout
                still_only = layout_changed or step.id in steps_after_bumpers
                clips.append(SlideClip(step.id, step.layout, max(step.start - LEAD_SECONDS, 0.0),
                                       end, still_only=still_only))
        return clips


# --- Reading the inputs ------------------------------------------------------


class CameraRecording:
    """The camera recording of the deck's narration, the file camera clips are
    cut from. Raises a ValueError if there's no file at the path."""

    def __init__(self, path, ffmpeg):
        if not path.is_file():
            raise ValueError(f"No camera recording at {path}")
        self.path = path
        self.ffmpeg = ffmpeg

    @property
    def duration(self):
        """The recording's length, in seconds."""
        return self.ffmpeg.duration(self.path)

    def find_cuts(self):
        """The cuts in the recording, found where its picture is black."""
        return Cuts(self.ffmpeg.black_stretches(self.path, BLACK_MIN_SECONDS))


class CueFile:
    """The deck's cue file from `make cue-times`: when each step is spoken in
    the camera recording. Raises a ValueError if there's no file at the path."""

    def __init__(self, path):
        if not path.is_file():
            raise ValueError(f"No cue file at {path}. Run make cue-times first.")
        self.path = path

    def cue_times_for(self, deck):
        """The file's entry for each of the deck's steps, in deck order. Raises a
        ValueError if its steps aren't the deck's, such as after the deck has
        changed."""
        entries = json.loads(self.path.read_text())["steps"]
        if [entry["id"] for entry in entries] != [step.id for step in deck.steps]:
            raise ValueError(f"The steps in {self.path} don't match the deck's. Run make cue-times again.")
        return entries


class SlideClipCollection:
    """The deck's slide clips as `make clips` writes them: an animation and a
    still for each step, in one folder."""

    def __init__(self, folder):
        self.folder = folder

    def animation(self, step_id):
        return self.folder / f"{step_id}-animation.mp4"

    def still(self, step_id):
        return self.folder / f"{step_id}-still.mp4"

    def find_missing_clips(self, timeline):
        """The clips the timeline's slide clips need that aren't in the collection."""
        needed = [path
                  for clip in timeline.slide_clips
                  for path in (self.animation(clip.step_id), self.still(clip.step_id))]
        return [path for path in needed if not path.is_file()]


# --- Grouping slide clips for rendering --------------------------------------


class Run:
    """Back-to-back slide clips of one layout. A run is rendered as one video
    and laid over the camera once, since one overlay per slide clip would mean
    dozens of overlays in the render. It covers the timeline from its first
    clip's start to its last clip's end."""

    def __init__(self, first_clip):
        self.clips = [first_clip]
        self.layout = first_clip.layout
        self.start = first_clip.start
        self.end = first_clip.end

    @classmethod
    def group(cls, slide_clips):
        """The slide clips, in order, grouped into runs."""
        runs = []
        current_run = None
        for clip in slide_clips:
            if current_run is not None and current_run.continues_with(clip):
                current_run.add(clip)
            else:
                current_run = cls(clip)
                runs.append(current_run)
        return runs

    def continues_with(self, clip):
        """Whether the clip has the run's layout and starts where the run ends."""
        return clip.layout == self.layout and clip.start == self.end

    def add(self, clip):
        self.clips.append(clip)
        self.end = clip.end


# --- Rendering the timeline --------------------------------------------------


class Renderer:
    """Renders a timeline into the rough cut with ffmpeg: the camera clips
    joined, each run of slide clips laid over them in its window with the inset
    on top, and the camera recording's sound, the narration, under all of it.
    Its intermediate files go in the work folder.

    Each run is first rendered to a video of its own; then one ffmpeg command
    lays everything together. That command's filter graph names each video and
    sound stream with a label in brackets, such as [camera], and refers to each
    input by its number, given out as the input is added."""

    def __init__(self, ffmpeg, camera_recording, slide_clips, work):
        self.ffmpeg = ffmpeg
        self.camera_recording = camera_recording
        self.slide_clips = slide_clips
        self.work = work
        self.inputs = []

    def render(self, timeline, output):
        """Render the timeline to the output file."""
        face_mask = self.work / "face-mask.png"
        ring_mask = self.work / "ring-mask.png"
        ring_size = CIRCLE_DIAMETER + 2 * RING_WIDTH
        self.ffmpeg.disc_mask(CIRCLE_DIAMETER, face_mask)
        self.ffmpeg.disc_mask(ring_size, ring_mask)

        self.inputs = []
        camera_input = self._add_input("-i", str(self.camera_recording.path))
        face_mask_input = self._add_input("-loop", "1", "-i", str(face_mask))
        ring_mask_input = self._add_input("-loop", "1", "-i", str(ring_mask))
        ring_color_input = self._add_input(*self.ffmpeg.color_input(RING_COLOR, ring_size))
        runs = Run.group(timeline.slide_clips)
        run_inputs = [self._add_input("-i", str(self._render_run(i, run))) for i, run in enumerate(runs)]
        if timeline.lower_third is None:
            lower_third_input = None
        else:
            lower_third_image = self._draw_lower_third(timeline.lower_third)
            lower_third_input = self._add_input("-loop", "1", "-framerate", str(FRAME_RATE),
                                                "-i", str(lower_third_image))
        bumper_inputs = [self._add_input("-i", str(bumper.path)) for bumper in timeline.bumpers]
        music_input = None
        music_path = None
        if timeline.opening_music is not None:
            music_path = timeline.opening_music.track.path
        elif timeline.closing_music is not None:
            music_path = timeline.closing_music.track.path
        if music_path is not None:
            music_input = self._add_input("-i", str(music_path))

        filters = (self._camera_track_filters(camera_input, timeline.camera_clips)
                   + self._narration_filters()
                   + self._close_up_filters(timeline.close_ups)
                   + self._inset_filters(face_mask_input, ring_mask_input, ring_color_input)
                   + self._inset_copy_filters(runs)
                   + self._run_overlay_filters(runs, run_inputs)
                   + self._lower_third_filters(lower_third_input, timeline.lower_third)
                   + self._bumper_filters(bumper_inputs, timeline.bumpers, timeline.length)
                   + self._music_filters(music_input, timeline.opening_music, timeline.closing_music))
        self.ffmpeg.render_graph(self.inputs, filters, "video", "soundtrack", timeline.video_length, output)

    def _draw_lower_third(self, lower_third):
        """The lower third as a transparent PNG the size of the frame, in the
        work folder, drawn with the presenter's name and title."""
        image = self.work / "lower-third.png"
        draw_lower_third(lower_third.presenter.name, lower_third.presenter.title, image)
        return image

    def _add_input(self, *arguments):
        """Add an input to the render, and give back its number."""
        number = self.inputs.count("-i")
        self.inputs.extend(arguments)
        return number

    # --- The slide track ---

    def _render_run(self, number, run):
        """The run's slide clips, each fitted to its length, joined into one
        video in the work folder."""
        fitted = []
        for clip in run.clips:
            fitted_clip = self.work / f"{clip.step_id}.mp4"
            self._fit(clip, fitted_clip)
            fitted.append(fitted_clip)

            note = " still only" if clip.still_only else ""
            print(f"  {clip.step_id}: {clip.start:6.2f}s to {clip.end:6.2f}s ({clip.length:4.2f}s){note}")

        video = self.work / f"run-{number}.mp4"
        self.ffmpeg.concat(fitted, video, listing=self.work / f"run-{number}.txt")
        return video

    def _fit(self, clip, output):
        """A slide clip's picture for exactly its length: the step's animation,
        cut short or held on its last frame to fill it, or only the step's still."""
        animation = self.slide_clips.animation(clip.step_id)
        if clip.still_only:
            self.ffmpeg.loop_still(self.slide_clips.still(clip.step_id), clip.length, output)
        elif clip.length <= self.ffmpeg.duration(animation):
            # The next step comes before the animation ends, so cut it off there.
            self.ffmpeg.trim(animation, clip.length, output)
        else:
            self.ffmpeg.hold_last_frame(animation, clip.length, output)

    # --- The filter graph ---

    @staticmethod
    def _camera_track_filters(camera_input, camera_clips):
        """Filters that join the camera clips, picture and sound, into [camera]
        and [sound]. Each clip's start and end are rounded inward to the
        millisecond, so a clip never reaches into the black of a cut: its end
        falls on the cut's first black frame, and rounding it up would let
        that frame in."""
        filters = []
        for i, clip in enumerate(camera_clips):
            start = math.ceil(clip.source_start * 1000) / 1000
            end = math.floor(clip.source_end * 1000) / 1000
            trim = f"start={start:.3f}:end={end:.3f}"
            filters.append(f"[{camera_input}:v]trim={trim},setpts=PTS-STARTPTS[camera{i}]")
            filters.append(f"[{camera_input}:a]atrim={trim},asetpts=PTS-STARTPTS[sound{i}]")
        count = len(camera_clips)
        filters.append("".join(f"[camera{i}][sound{i}]" for i in range(count))
                       + f"concat=n={count}:v=1:a=1[camera][sound]")
        return filters

    @staticmethod
    def _narration_filters():
        """Filters that bring [sound], the narration, to NARRATION_LOUDNESS, as
        [narration]."""
        return [f"[sound]loudnorm={NARRATION_LOUDNESS},{SOUND_FORMAT}[narration]"]

    @staticmethod
    def _close_up_filters(close_ups):
        """Filters that frame the camera from [camera]: wide, with a close-up
        laid over it during each close-up's window, into [base]. The camera
        itself carries on, unframed, as [insetsource] for the insets."""
        if close_ups:
            windows = "+".join(f"between(t,{close_up.start:.3f},{close_up.end:.3f})" for close_up in close_ups)
            filters = [
                "[camera]split=3[wide][closesource][insetsource]",
                f"[closesource]crop={CLOSE_UP_CROP},scale={FRAME_WIDTH}:{FRAME_HEIGHT}:flags=lanczos[closeup]",
                f"[wide][closeup]overlay=enable='{windows}'[base]",
            ]
        else:
            filters = ["[camera]split=2[base][insetsource]"]
        return filters

    @staticmethod
    def _inset_filters(face_mask_input, ring_mask_input, ring_color_input):
        """Filters that make the two insets from [insetsource], the unframed
        camera: [circle], a disc in the ring color with the face cut to a
        smaller circle on top, and [strip]."""
        return [
            "[insetsource]split=2[facesource][stripsource]",
            f"[facesource]crop={FACE_CROP},scale={CIRCLE_DIAMETER}:{CIRCLE_DIAMETER},format=rgba[face]",
            f"[{face_mask_input}:v]format=gray[facemask]",
            "[face][facemask]alphamerge[faceround]",
            f"[{ring_color_input}:v]format=rgba[ringcolor]",
            f"[{ring_mask_input}:v]format=gray[ringmask]",
            "[ringcolor][ringmask]alphamerge[ring]",
            f"[ring][faceround]overlay={RING_WIDTH}:{RING_WIDTH}:shortest=1[circle]",
            f"[stripsource]crop={STRIP_CROP}[strip]",
        ]

    @staticmethod
    def _inset_copy_filters(runs):
        """Filters that copy the circle as [circle0], [circle1] and so on, and
        the strip likewise, one copy for each run that shows it, numbered by
        run. ffmpeg can only use a stream once."""
        filters = []
        for name, layout in (("circle", "default"), ("strip", "side-by-side")):
            uses = [i for i, run in enumerate(runs) if run.layout == layout]
            if uses:
                filters.append(f"[{name}]split={len(uses)}" + "".join(f"[{name}{i}]" for i in uses))
            else:
                filters.append(f"[{name}]nullsink")
        return filters

    @staticmethod
    def _run_overlay_filters(runs, run_inputs):
        """Filters that lay each run over [base] during its window, with its
        inset on top, into [withslides]. `run_inputs` holds each run's input
        number, in the same order as the runs."""
        filters = []
        top_layer = "base"
        for i, (run, run_input) in enumerate(zip(runs, run_inputs)):
            window = f"between(t,{run.start:.3f},{run.end:.3f})"
            filters.append(f"[{run_input}:v]setpts=PTS+{run.start:.3f}/TB[slides{i}]")
            filters.append(f"[{top_layer}][slides{i}]overlay=enable='{window}':eof_action=pass[withslides{i}]")
            if run.layout == "default":
                position = f"W-w-{CORNER_MARGIN}:H-h-{CORNER_MARGIN}"
                filters.append(f"[withslides{i}][circle{i}]overlay={position}:enable='{window}'[out{i}]")
            else:
                filters.append(f"[withslides{i}][strip{i}]overlay=0:0:enable='{window}'[out{i}]")
            top_layer = f"out{i}"
        filters.append(f"[{top_layer}]null[withslides]")
        return filters

    @staticmethod
    def _lower_third_filters(lower_third_input, lower_third):
        """Filters that lay the lower third over [withslides] into [picture],
        fading in, holding, and fading out. Without a lower third, [withslides]
        is the picture."""
        if lower_third is None:
            filters = ["[withslides]null[picture]"]
        else:
            start = lower_third.start
            end = lower_third.end
            fade = LOWER_THIRD_FADE_SECONDS
            filters = [
                f"[{lower_third_input}:v]format=rgba,"
                f"fade=t=in:st={start:.3f}:d={fade}:alpha=1,"
                f"fade=t=out:st={end - fade:.3f}:d={fade}:alpha=1[lowerthird]",
                f"[withslides][lowerthird]overlay=x=0:y=0"
                f":enable='between(t,{start:.3f},{end:.3f})'[picture]",
            ]
        return filters


    @staticmethod
    def _bumper_filters(bumper_inputs, bumpers, timeline_length):
        """Filters that splice the bumpers into [picture] and [narration] at
        their times, into [video] and [audio]: the stretch of the timeline
        before each bumper, the bumper scaled to the rough cut's frame and
        rate, and then the rest. They also give [voice], the narration alone on
        the video's timeline, silent through each bumper, for the music to duck
        under. Without bumpers, [picture] and [narration] pass straight
        through. `bumper_inputs` holds each bumper's input number, in the same
        order as the bumpers."""
        same_picture = f"scale={FRAME_WIDTH}:{FRAME_HEIGHT},fps={FRAME_RATE},format=yuv420p,setsar=1"
        if not bumpers:
            filters = ["[picture]null[video]", "[narration]asplit[audio][voice]"]
        else:
            # The stretches of the timeline between bumpers. A closing bumper
            # leaves nothing after it, so an empty stretch is left out.
            edges = [0.0] + [bumper.at for bumper in bumpers] + [timeline_length]
            stretches = [(i, edges[i], edges[i + 1]) for i in range(len(edges) - 1)
                         if edges[i + 1] - edges[i] > 0.001]

            filters = [
                f"[picture]split={len(stretches)}" + "".join(f"[picture{i}]" for i, _, _ in stretches),
                f"[narration]asplit={len(stretches)}" + "".join(f"[narration{i}]" for i, _, _ in stretches),
            ]
            for i, start, end in stretches:
                trim = f"start={start:.3f}:end={end:.3f}"
                filters.append(f"[picture{i}]trim={trim},setpts=PTS-STARTPTS,{same_picture}[stretch{i}]")
                filters.append(f"[narration{i}]atrim={trim},asetpts=PTS-STARTPTS,asplit[sound{i}][voice{i}]")
            for i, (bumper, bumper_input) in enumerate(zip(bumpers, bumper_inputs)):
                filters.append(f"[{bumper_input}:v]setpts=PTS-STARTPTS,{same_picture}[bumper{i}]")
                filters.append(f"[{bumper_input}:a]asetpts=PTS-STARTPTS,{SOUND_FORMAT}[bumpersound{i}]")
                filters.append(f"aevalsrc=0:c=stereo:s=48000:d={bumper.length:.3f}[voicegap{i}]")

            # The pieces in order: each stretch, then the bumper that follows it.
            pieces = []
            voice_pieces = []
            kept = {i for i, _, _ in stretches}
            for i in range(len(edges) - 1):
                if i in kept:
                    pieces.append(f"[stretch{i}][sound{i}]")
                    voice_pieces.append(f"[voice{i}]")
                if i < len(bumpers):
                    pieces.append(f"[bumper{i}][bumpersound{i}]")
                    voice_pieces.append(f"[voicegap{i}]")
            filters.append("".join(pieces) + f"concat=n={len(pieces)}:v=1:a=1[video][audio]")
            filters.append("".join(voice_pieces) + f"concat=n={len(voice_pieces)}:v=0:a=1[voice]")
        return filters

    @staticmethod
    def _music_filters(music_input, opening_music, closing_music):
        """Filters that lay the opening and closing music under [audio] into
        [soundtrack]. The track is brought to the narration's loudness and set
        MUSIC_LEVEL_DB from it, and each part is ducked under [voice]. The mix
        is limited so the music and voice together don't clip. Without music,
        [audio] is the soundtrack.

        The opening ducks only under the hook. After the bumper, its fade alone
        brings it down: ducking against the returning voice would cut it off.
        The fade falls by the same number of decibels each second, from
        MUSIC_LEVEL_DB to SILENCE_DB, which the ear hears as an even fade.

        The closing is cut from the track and ducked on its own timeline, then
        delayed to its start in the video."""
        parts = [name for name, music in (("opening", opening_music), ("closing", closing_music))
                 if music is not None]
        if not parts:
            filters = ["[audio]anull[soundtrack]", "[voice]anullsink"]
        else:
            filters = [
                f"[{music_input}:a]loudnorm={NARRATION_LOUDNESS},{SOUND_FORMAT},asplit={len(parts)}"
                + "".join(f"[{part}source]" for part in parts),
                f"[voice]asplit={len(parts)}" + "".join(f"[{part}voice]" for part in parts),
            ]

            if opening_music is not None:
                fade_at = f"{opening_music.fade_at:.3f}"
                fade_end = f"{opening_music.fade_at + MUSIC_FADE_SECONDS:.3f}"
                fade_progress = f"min(1,max(0,t-{fade_at})/{MUSIC_FADE_SECONDS})"
                level_db = f"{MUSIC_LEVEL_DB}+({SILENCE_DB - MUSIC_LEVEL_DB})*{fade_progress}"
                filters += [
                    f"[openingvoice]volume=0:enable='gte(t,{fade_at})'[openingkey]",
                    f"[openingsource]atrim=end={fade_end},volume='pow(10,({level_db})/20)':eval=frame,"
                    f"afade=t=in:d={OPENING_FADE_IN_SECONDS}[openingmusic]",
                    f"[openingmusic][openingkey]sidechaincompress={DUCKING}[openingducked]",
                ]

            if closing_music is not None:
                start = closing_music.start
                filters += [
                    f"[closingvoice]atrim=start={start:.3f},asetpts=PTS-STARTPTS[closingkey]",
                    f"[closingsource]atrim=start={closing_music.track_start:.3f}:end={closing_music.track.ending:.3f},"
                    f"asetpts=PTS-STARTPTS,volume={MUSIC_LEVEL_DB}dB,"
                    f"afade=t=in:d={CLOSING_FADE_IN_SECONDS}[closingmusic]",
                    f"[closingmusic][closingkey]sidechaincompress={DUCKING},"
                    f"adelay=delays={round(start * 1000)}:all=1[closingducked]",
                ]

            filters.append("[audio]" + "".join(f"[{part}ducked]" for part in parts)
                           + f"amix=inputs={1 + len(parts)}:duration=first:normalize=0,alimiter=limit=0.89[soundtrack]")
        return filters


# --- Running ffmpeg ----------------------------------------------------------


class FFmpeg:
    """The ffmpeg and ffprobe command-line tools, which do all of the script's
    video work. Every video it writes shares one frame rate and encoding, so
    the pieces can be joined without re-encoding. Any failure stops the
    script."""

    def __init__(self):
        self.frame_rate = FRAME_RATE
        self.encoding = ENCODING

    # --- Inspecting videos ---

    def duration(self, path):
        """The length of a video, in seconds."""
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, check=True,
        )
        return float(result.stdout)

    def black_stretches(self, path, min_seconds):
        """Where a video's picture is black for at least `min_seconds`, as
        (start, end) seconds in order. The picture is shrunk first, since black
        looks the same at any size and a small frame is quicker to check."""
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(path), "-an",
             "-vf", f"scale=480:-2,blackdetect=d={min_seconds}", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
        return [(float(start), float(end))
                for start, end in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", result.stderr)]

    def sound_ending(self, path, silence):
        """Where a file's sound ends, in seconds: the start of the silence
        that runs to the end of the file, or the file's end if none does.
        `silence` is silencedetect's definition of silence, such as
        TRACK_SILENCE."""
        length = self.duration(path)
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", f"silencedetect={silence}", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
        starts = [float(start) for start in re.findall(r"silence_start: ([\d.]+)", result.stderr)]
        ends = [float(end) for end in re.findall(r"silence_end: ([\d.]+)", result.stderr)]

        # A silence that runs to the end of the file has a start and either no
        # end or an end at the file's end, depending on the ffmpeg version.
        ending = length
        if len(starts) > len(ends):
            ending = starts[-1]
        elif ends and ends[-1] >= length - 0.1:
            ending = starts[-1]
        return ending

    # --- Making videos ---

    def loop_still(self, still, length, output):
        """Loop a still, a few frames long, until it fills `length` seconds."""
        self._run(["-stream_loop", "-1", "-i", str(still), "-t", f"{length:.3f}", "-an",
                   "-r", str(self.frame_rate), *self.encoding, str(output)])

    def trim(self, video, length, output):
        """The first `length` seconds of a video."""
        self._run(["-i", str(video), "-t", f"{length:.3f}", "-an", *self.encoding, str(output)])

    def hold_last_frame(self, video, length, output):
        """A video played in full, then its last frame repeated until it fills
        `length` seconds."""
        hold = length - self.duration(video)
        self._run(["-i", str(video), "-an", "-vf", f"tpad=stop_mode=clone:stop_duration={hold:.3f}",
                   "-t", f"{length:.3f}", *self.encoding, str(output)])

    def concat(self, videos, output, listing):
        """The videos joined end to end, without re-encoding. The list of
        videos ffmpeg reads is written to `listing`."""
        listing.write_text("".join(f"file '{video}'\n" for video in videos))
        self._run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(output)])

    def disc_mask(self, diameter, output):
        """A white disc on black, with a one-pixel soft edge so it isn't jagged."""
        radius = diameter / 2
        self._run(["-f", "lavfi", "-i", f"color=black:s={diameter}x{diameter}", "-frames:v", "1",
                   "-vf", f"format=gray,geq=lum='255*clip({radius}-hypot(X+0.5-{radius},Y+0.5-{radius})+0.5,0,1)'",
                   str(output)])

    # --- Rendering a filter graph ---

    def color_input(self, color, size):
        """The input arguments for a square of solid color, `size` pixels a side,
        for a filter graph."""
        return ["-f", "lavfi", "-i", f"color={color}:s={size}x{size}:r={self.frame_rate}"]

    def render_graph(self, inputs, filters, picture, sound, length, output):
        """Run a filter graph over the inputs, and write its `picture` and
        `sound` streams, `length` seconds of them, to the output."""
        self._run([*inputs, "-filter_complex", ";".join(filters), "-map", f"[{picture}]", "-map", f"[{sound}]",
                   "-t", f"{length:.3f}", "-r", str(self.frame_rate), *self.encoding,
                   "-c:a", "aac", "-b:a", "192k", str(output)])

    def _run(self, arguments):
        """Run ffmpeg quietly with these arguments."""
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *arguments], check=True)


# --- Entry point -------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("narration", help="the camera recording of the deck's narration")
    parser.add_argument("deck", type=Path, help="the deck's Markdown file")
    parser.add_argument("cue_times_dir", type=Path, help="folder holding the deck's cue file")
    parser.add_argument("clips_dir", type=Path, help="folder holding a folder of clips for each deck")
    parser.add_argument("output_dir", type=Path, help="folder to write the rough cut to")
    parser.add_argument("--bumper", type=Path, help="a video to play where the deck's data-bumper slide falls")
    parser.add_argument("--music", type=Path, help="music to open and close the video with")
    args = parser.parse_args()

    # Everything the render needs, checked before the slow part.
    if not args.narration:
        sys.exit("No camera recording given. With make, pass it as NARRATION=file.mp4.")
    ffmpeg = FFmpeg()
    deck = Deck.read(args.deck)
    for slide in deck.slides:
        if slide.data("bumper") is not None and slide.fragment_clicks > 0:
            sys.exit(f"Slide {slide.id} is marked data-bumper and has fragments. A bumper slide "
                     f"is replaced by the bumper, so it can't have fragments: remove them, or the marker.")
    try:
        if deck.presenter is not None:
            check_lower_third_fits(deck.presenter.name, deck.presenter.title)
        camera_recording = CameraRecording(Path(args.narration), ffmpeg)
        cue_times = CueFile(args.cue_times_dir / f"{deck.name}.json").cue_times_for(deck)
    except ValueError as problem:
        sys.exit(str(problem))

    cuts = camera_recording.find_cuts()
    print(f"{cuts.count} cuts in the camera recording")
    bumper_video = None
    if args.bumper is not None:
        if not args.bumper.is_file():
            sys.exit(f"No bumper video at {args.bumper}")
        bumper_video = (args.bumper, ffmpeg.duration(args.bumper))
    music_track = None
    if args.music is not None:
        if not args.music.is_file():
            sys.exit(f"No music at {args.music}")
        music_track = MusicTrack(args.music, ffmpeg.sound_ending(args.music, TRACK_SILENCE))
    last_word_end = ffmpeg.sound_ending(camera_recording.path, SPEECH_SILENCE)
    timeline = Timeline.lay_out(deck, cue_times, cuts, camera_recording.duration, last_word_end,
                                bumper_video, music_track)

    for bumper in timeline.bumpers:
        kind = "Closing bumper" if bumper.closing else "Bumper"
        print(f"  {kind} at {bumper.at:.2f}s of the narration, {bumper.length:.2f}s long")
    if timeline.bumpers and not timeline.bumpers[0].closing:
        first_bumper = timeline.bumpers[0]
        shortest_hook = LOWER_THIRD_START_SECONDS + LOWER_THIRD_SECONDS + LOWER_THIRD_CLEAR_SECONDS
        if timeline.lower_third is not None and first_bumper.at < shortest_hook:
            print(f"  Warning: the hook is {first_bumper.at:.1f}s, under {shortest_hook:.0f}s, so the lower third "
                  f"is cut short or runs up against the bumper. Lengthen the hook, or move the bumper later.")
    if bumper_video is not None and not timeline.bumpers:
        print("  No slide is marked data-bumper, so the bumper is left out")

    if music_track is not None:
        opening_music = timeline.opening_music
        closing_music = timeline.closing_music
        if opening_music is None:
            print("  No bumper follows the hook, so the opening music is left out")
        else:
            print(f"  Opening music fades out from {opening_music.fade_at:.2f}s of the video")
            if music_track.ending < opening_music.fade_at:
                print(f"  Warning: the music's sound ends at {music_track.ending:.1f}s, before the bumper ends")
        has_closing_bumper = bool(timeline.bumpers) and timeline.bumpers[-1].closing
        if closing_music is None and not has_closing_bumper:
            print("  No closing bumper, so the closing music is left out")
        elif closing_music is None:
            print("  The closing music would start before the opening music fades out, so it's left out")
        else:
            print(f"  Closing music from {closing_music.start:.2f}s of the video, playing the track from "
                  f"{closing_music.track_start:.2f}s to its ending at {music_track.ending:.2f}s")
    for close_up in timeline.close_ups:
        print(f"  Close-up from {close_up.start:.2f}s to {close_up.end:.2f}s")
    if timeline.lower_third is not None:
        lower_third = timeline.lower_third
        print(f"  Lower third for {lower_third.presenter.name} from {lower_third.start:.2f}s to {lower_third.end:.2f}s")

    slide_clips = SlideClipCollection(args.clips_dir / deck.name)
    missing = slide_clips.find_missing_clips(timeline)
    if missing:
        sys.exit("Missing clips. Record the deck and run make clips again:\n  "
                 + "\n  ".join(str(path) for path in missing))

    # The render, with its intermediate files in a temporary folder.
    output = args.output_dir / f"{deck.name}.mp4"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        Renderer(ffmpeg, camera_recording, slide_clips, Path(work)).render(timeline, output)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
