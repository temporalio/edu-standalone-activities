# Reveal.js Deck Template (Temporal-skinned)

A ready-to-use [Reveal.js](https://revealjs.com/) slide template with a Temporal
skin, driven by the **Markdown plugin**. Copy this whole folder, replace
`slides.md`, and you have a branded deck with no build step.

Extracted from the education team's roadshow deck so others can reuse the skin.

## Quick start

1. Copy this folder somewhere of your own.
2. Serve it over HTTP (the Markdown plugin fetches the deck's Markdown, which browsers
   block on `file://`):

   ```sh
   ./run.sh          # serves at http://localhost:8000/
   ```

3. Open <http://localhost:8000/> and edit your deck. Refresh to see changes.

## What's in here

- **The decks** — one Markdown file per video, and the only files you normally
  edit. `index.html` loads each one as a chapter. The template's two sample
  decks, `01-sample-layouts.md` and `02-sample-morphs.md`, show each kind of
  slide and how chapters fit together; delete them once your own decks exist.
- **`index.html`** — the loader (Reveal.js from CDN, no build step). Touch it
  only to change the Reveal theme, plugins, or config.
- **`temporal.css`** — the skin: colors, fonts, corner logos, and the custom
  layout helpers below. This is what makes it look Temporal.
- **`backgrounds/`** — title-slide background art and the Temporal logos.
- **`fonts/`** — bundled fonts used by the skin.
- **`images/`** — put your own pictures here (`placeholder.svg` is just a stand-in).
- **`run.sh`** — serve the deck locally.
- **`export-pdf.sh`** — render to PDF (see below).
- **`favicon.svg`** — browser-tab icon.

## Writing slides

In a deck's Markdown file:

- `---` on its own line → a new **horizontal** slide.
- `----` (four dashes) → a **vertical** sub-slide of the current one.
- `Note:` at the start of a line → **speaker notes** (press `S` for speaker view).
- `[Animate]` before a word in the notes → the slide's next visual change
  happens as you say that word. It can go at the start of a line, at the start
  of a sentence, or before any word. On a slide with fragments, that's its next
  fragment click, so the slide has one tag per click, in the same order.
  Fragments that share a `data-fragment-index` appear on one click and share
  one tag. `make cue-times` stops if a slide's tags and clicks don't match.

Standard Markdown works inside a slide: headings, lists, **bold**, *italics*,
`code`, fenced code blocks, tables, and images.

## Layout helpers

Apply a layout by putting a slide comment on the slide's **first line**:

```text
<!-- .slide: class="split" -->
```

| Class            | What it does                                                                                             |
|------------------|----------------------------------------------------------------------------------------------------------|
| `bg-title1`..`6` | Full-bleed title background, left-justified text, corner logo. Use for the opening and section dividers. |
| `split`          | Two even columns: one image, one list, heading spanning the top.                                         |
| `side-by-side`   | Grid: image in the left column, heading + bullets in the right.                                          |
| `headshot`       | The presenter's whole frame in the video; the deck shows the placeholder photo at half width.            |
| `float-layout`   | Text wraps around a floated image (pair with `.float-left` / `.float-right` on the image).               |

Size an image inline with an element comment:

```text
![](images/thing.svg) <!-- .element: style="height: 360px" -->
```

## Highlighting code

Fence code the normal way for syntax highlighting. To step through lines during
a talk, add ranges after the language:

````text
```python [1|2-3|4]
````

That reveals line 1, then lines 2–3, then line 4 on successive arrow presses.

## Diagrams

The Mermaid plugin is loaded. Wrap Mermaid syntax in a `<pre class="mermaid">`
block and it renders live in the slide.

## Drawing diagrams

A diagram's style is up to its author, but its colors come from Temporal's
palette, the one `temporal.css` defines, so every piece looks like Temporal's.
Lighter and darker steps of a palette color are fine for gradients and edges.

| Role    | Quiet     | Mid       | Loud      |
|:--------|:----------|:----------|:----------|
| brand   | `#1c0db2` | `#6169ed` | `#444ce7` |
| info    | `#113264` | `#0d74ce` | `#0090ff` |
| accent  | `#402060` | `#8145b5` | `#8e4ec6` |
| success | `#193b2d` | `#218358` | `#30a46c` |
| danger  | `#641723` | `#ce2c31` | `#e5484d` |
| warning | `#663300` | `#ab6900` | `#ffa800` |
| pink    | `#6d003b` | `#c4347c` | `#ff46a2` |
| neutral | `#243349` | `#667ca1` | `#465a78` |

The ground is `#121212` and text is `#fbfbfa`. Brand loud (`#444ce7`) is
Temporal UV, the brand's primary color.

Within a piece, keep one style, so its diagrams look like they belong together.
`images/examples/` has the components from the Why Temporal videos, one style
you're welcome to borrow.

Draw each frame at the full slide size, 3840 × 2160. For frames that morph into
each other, give each layer the same name in every frame of the sequence, and
hide a layer that isn't in a frame yet by setting its opacity to 0.01 rather
than deleting it, so the morph has something to match.

## Changing the theme

`index.html` loads Reveal's `black` base theme, then `temporal.css` overrides it.
To restyle, edit `temporal.css` (the color variables live at the top under
`:root`). To drop the Temporal look entirely, swap the base theme in `index.html`
(`black.css` → `white`, `league`, `night`, `solarized`).

## Recording clips for video

To edit the slides under narration recorded separately, record the deck once
and cut it into one clip and one still per step:

1. Open the deck with `?beep` (<http://localhost:8000/?beep>). Every step
   forward plays a high tone and every step back a low one
   (`plugin/clip-audio-markers.js`).
2. Record the screen with a recorder that captures the computer's sound. Step
   through one deck from its first slide, letting each animation finish
   before moving on. Only step forward: if `make clips` finds a step back, it
   stops, and the deck needs recording again. Running on into the next deck is
   fine; those steps are left out.
3. From the repo root, run `make clips DECK=slides/03-name.md
   RECORDING=path/to/recording.mp4`, naming the deck the recording starts at. Each step
   lands in `build/clips/<deck>/` as `NNN-slide-title` (with `-fN` after a
   fragment) plus:
   - `-animation.mp4`: the step's animation, then its hold as recorded.
   - `-still.mp4`: the last frame held for half a second, to stretch to the
     narration. It's video so it matches the animation's color exactly.

`scripts/build_clips.py` has the details.

## Finding when each step is spoken

With the narration recorded separately, the edit needs to know when each step
happens in it. A step's cue is the start of its slide's notes, or for a fragment
click, the words after its `[Animate]` tag.

From the repo root, run `make cue-times DECK=slides/03-name.md
NARRATION=path/to/narration.mp4`, naming the deck the narration belongs to. It transcribes the
narration locally with Parakeet, finds each cue in it, and writes each step's
start time to `build/cue-times/<deck>.json`, keyed by each step's id: the same
`NNN-slide-title` (with `-fN` after a fragment) its clips are named with. It
prints a summary, and names any step whose cue wasn't heard, such as
a skipped or heavily reworded line.

Parakeet runs through [uv](https://docs.astral.sh/uv/)'s `uvx`, so uv has to be
installed, and it needs a Mac with Apple silicon. The first run downloads the
model.

`scripts/build_cue_times.py` has the details.

On a Mac, the camera and microphone privacy indicator (a small green or orange
dot in the top-right corner) shows up in full-screen recordings. To keep it out,
record on an external display and turn the indicator off there, following
Apple's [Hide privacy indicators on an external display](https://support.apple.com/en-ca/118449)
(macOS Sonoma 14.4 or later; it means a restart into Recovery). It still shows
on the Mac's built-in display.

## Rendering a rough cut

With the clips and cue times built, run `make rough-cut DECK=slides/03-name.md
NARRATION=path/to/narration.mp4` from the repo root. It writes
`build/rough-cut/<deck>.mp4`, in 4K at 60 fps with the narration's sound. It
checks that every clip is there and the cue times match the deck before it
starts, since the render is slow: about ten minutes for an 11-minute video.

The rough cut:

- leaves out the stretches of black between takes in the narration, so a
  retake is marked by putting black between the takes when editing it;
- shows each step's clip from just before its cue is spoken, until the next
  step;
- places the camera by the slide's layout: full frame on a `headshot` slide,
  over the left half on a `side-by-side` slide, and in a ringed circle in the
  bottom right on any other slide;
- during a headshot, switches between the wide shot and a close-up at each cut
  between takes and at each boundary between two `headshot` slides;
- shows the presenter's name and title in a lower third over the opening, if
  the title slide names them.

`scripts/build_rough_cut.py` has the details.

### Splitting long headshots

A headshot that stays on one framing for long feels static. To change the
framing partway through, split it into two or more `headshot` slides, each
with its share of the notes. The split doesn't change the words, so the
narration doesn't need recording again, but the slides after it are
renumbered, so record the deck's clips again and rerun `make cue-times`.

Aim for a change of framing every 10 to 20 seconds, split at a turn in the
argument (a new question, a "But…" or a "So…"), and keep at least two
sentences in each piece.

### Naming the presenter

Put the presenter's name and title on the title slide's comment:

```text
<!-- .slide: class="bg-title1" data-presenter-name="Wade Waldron" data-presenter-title="Manager, Developer Education, Temporal" -->
```

The rough cut slides a lower third with both in from the left over the
opening, drawn by `scripts/build_lower_third.py` in the bundled Poppins font.
Leave both attributes out for no lower third.

## Exporting to PDF

`export-pdf.sh` uses [Decktape](https://github.com/astefanutti/decktape) via
Docker (no Node needed). It steps through each slide as rendered, so the
backgrounds and corner logos come through.

```sh
./export-pdf.sh              # 4K slides, no notes  → slides.pdf
./export-pdf.sh --review     # 1080p, notes stacked below each slide → review.pdf
```

The `--review` build is the one to send around for feedback: it's smaller and it
includes the speaker notes under each slide.
