# Video: Where Did That Email Go?

The slide deck that scripts the "Where Did That Email Go?" video, about why Standalone Activities matter, and the pipeline that turns it into a rough cut. It's built from [edu-template-content](https://github.com/temporalio/edu-template-content). The hands-on companion is the Build a Job Queue with Standalone Activities tutorial, from [edu-standalone-activities](https://github.com/temporalio/edu-standalone-activities).

## The video

| Deck | What it covers |
|:--|:--|
| [`slides/01-why-standalone-activities.md`](slides/01-why-standalone-activities.md) | A five-minute demo. Opens on a password reset email that never arrived, shows the pile of systems teams build around a job queue, then folds it into Temporal: what starting a Standalone Activity takes, the job retrying in the Web UI, a double click that starts one job, and the upgrade path into a Workflow. No SDK code, so it fits any language. |

The narration is in each slide's speaker notes. `make transcript` writes it out as plain text to `build/transcript/` for the teleprompter. Serve the deck with `slides/run.sh` and open <http://localhost:8000/>; press `S` for the speaker notes.

The diagrams and Web UI screenshots, and how to regenerate them, are recorded in [`slides/images/01-why-standalone-activities/README.md`](slides/images/01-why-standalone-activities/README.md).

## Where this piece differs from the template

- The sample decks and `slides/images/sample/` were removed.
- `slides/piece.css`, loaded by `slides/index.html` after `temporal.css`, adds a `stack` slide class that lays later images exactly on top of the first, so fragment images can change part of a diagram in place. The job card slide uses it to ring each row as it's named. It also adds a `thanks` class that indents the closing slide's title further from the left edge.

## Facts in the narration

Claims about Temporal behavior were checked against the Temporal docs: [Standalone Activity](https://docs.temporal.io/standalone-activity) (persisted before any Worker sees it, retries and at-least-once delivery, ID conflict and reuse policies, start delay, heartbeats), [Job queues](https://docs.temporal.io/evaluate/features/job-queue) (what we still operate, moving a job into a Workflow without a rewrite), the [Python Standalone Activities guide](https://docs.temporal.io/develop/python/activities/standalone-activities) (what a start call takes: the Activity and its input, an ID, a Task Queue and a timeout), and the [general availability announcement](https://temporal.io/blog/a-better-job-queue-with-temporal-standalone-activities) (supported SDKs).

## What you need installed

| Tool                                               | Needed by                                                                                                                                                                                                   |
|:---------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Python 3 (no packages beyond the standard library) | every `make` command, and `slides/run.sh`                                                                                                                                                                   |
| [ffmpeg](https://ffmpeg.org/) (with `ffprobe`)     | `make clips`, `make cue-times`, `make rough-cut`                                                                                                                                                            |
| [uv](https://docs.astral.sh/uv/)                   | `make cue-times`, which transcribes locally with Parakeet through `uvx` and so needs a Mac with Apple silicon; and `make rough-cut`, which draws the lower third with Pillow (uv fetches it the first time) |
| Docker                                             | `slides/export-pdf.sh`                                                                                                                                                                                      |

Writing and viewing decks needs only Python and a browser.

## Who owns what

The template owns the pipeline. These files are replaced by `make pull-template` and never edited in a piece's repo:

- `scripts/`
- `assets/` (the bumper)
- `slides/plugin/`
- `slides/temporal.css`, `slides/fonts/`, `slides/backgrounds/`, `slides/favicon.svg`
- `slides/run.sh`, `slides/export-pdf.sh`, `slides/README.md`
- `slides/images/examples/` (example diagram components)

The piece owns everything else: its decks and images, `slides/index.html`, the `Makefile` and this README. A change a piece needs from the pipeline goes into the template first, and then every piece picks it up with `make pull-template`. When a piece deliberately differs from the template, list the changed files in `TEMPLATE_OVERRIDES` at the top of the `Makefile`, and `make pull-template` leaves them alone.

## Updating from the template

```sh
make pull-template
git diff
```

It fetches the template and checks out its copy of each template-owned path. Review the diff and commit it. Files the template has deleted aren't removed, and a new make target in the template has to be copied into the piece's `Makefile` by hand.

## Making the videos

The narration and the slides are recorded separately, and the pipeline works out the edit from the deck. Each deck is the script for one video: its speaker notes are the narration, and `[Animate]` tags in the notes mark the word where each animation happens. For each video:

1. **Write the deck** in `slides/`, and serve it with `slides/run.sh` to see it.
2. **Make the transcript.** `make transcript` writes each deck's narration to `build/transcript/`, without the slide markup, to read from the teleprompter and later to attach to the video in the LMS. Add `DECK=slides/name.md` for one deck.
3. **Record the narration** on camera, reading from the teleprompter. When editing it, put black between takes; the rough cut cuts those stretches out.
4. **Record the slides.** Open the deck with `?beep` and screen-record yourself stepping through it once, forward only, with the computer's sound. The beep marks each step. Then `make clips DECK=slides/name.md RECORDING=recording.mp4` cuts the recording into a clip per step.
5. **Find the cue times.** `make cue-times DECK=slides/name.md NARRATION=narration.mp4` transcribes the narration and finds when each step's words are spoken.
6. **Render the rough cut.** `make rough-cut DECK=slides/name.md NARRATION=narration.mp4` puts it together: the camera full frame or beside the slides depending on each slide's layout, each clip on its cue, the bumper, the music and the presenter's lower third. It takes about ten minutes for an eleven-minute video.
7. **Make the captions.** `make captions DECK=slides/name.md` times the transcript against the finished video and writes `build/captions/<deck>.srt` for YouTube. Add `VIDEO=file.mp4` if the finished video isn't the rough cut. If you edit the transcript by hand, for instance to take out a sentence cut in the edit, the captions follow it.

[slides/README.md](slides/README.md) has the details of each step, and of writing decks: the layouts, morphs, fragments and `[Animate]` tags.
