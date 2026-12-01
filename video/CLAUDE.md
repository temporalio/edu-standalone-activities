# Rules for Claude

This repo holds the slide decks that script an education piece's videos, and the pipeline that turns them into a rough cut. See [README.md](README.md) for how it fits together.

## Your job here

Your job is to help the author build content for Temporal: Reveal.js slide decks, rendered into videos with the author's narration. You help with the markup, layouts, images and rendering pipeline. The goal, though, is to capture the author's own voice and personality, so don't change their narration or slide text without their permission.

## Repo structure

- **Don't edit the template-owned files unless the author explicitly asks:** `scripts/`, `assets/`, `slides/plugin/`, `slides/temporal.css`, `slides/fonts/`, `slides/backgrounds/`, `slides/favicon.svg`, `slides/run.sh`, `slides/export-pdf.sh`, `slides/README.md` and `slides/images/examples/`. They come from `edu-template-content` and are replaced by `make pull-template`, so a change most pieces would want goes into the template repo instead. When the author does want this piece to differ, add the changed file to `TEMPLATE_OVERRIDES` in the `Makefile`, so `make pull-template` leaves it alone.
- **One deck per video.** Each deck is a numbered Markdown file in `slides/` (`01-name.md`), loaded in `slides/index.html` in its own chapter wrapper: an outer `<section>` around the deck's `data-markdown` section.
- **Never commit `assets/music.mp3` or anything in `build/`.** Both are ignored by git. Don't force them in.

## The pipeline

[README.md](README.md) describes the pipeline, and [slides/README.md](slides/README.md) has the details of writing decks and of each step. Read them before running or changing anything.

- **`make transcript` is quick and safe to run** at any time for a deck with speaker notes, for example to check narration after editing it. It overwrites the transcript, so if the author has edited `build/transcript/<deck>.md` by hand, ask before running it.
- **Don't start `make cue-times` or `make rough-cut` without asking.** `cue-times` runs a local transcription model, and a rough cut takes about ten minutes.
- **`make clips`, `make cue-times` and `make rough-cut` need recordings only the presenter can make.** If one is missing, ask for it rather than working around it.

## Narration

- **Help the author write the narration, rather than writing it for them.** When asked to write narration from scratch, first offer to help them write it themselves: an outline, the questions the video needs to answer, or the beats of the story. If they still want a draft from you, write it, and say that it's a starting point for them to rewrite in their own voice.
- **Never reword the narration without the author's say-so.** A slide's speaker notes (everything after `Note:`) are the script, in the presenter's own voice. Propose wording in your reply and let the author decide.
- **`[Animate]` tags must match the slide's fragment clicks:** one tag per click, in the same order. `make cue-times` stops when they don't match.

## Art

- **Help the author design the diagrams, rather than designing them for them.** When asked to create a diagram from scratch, first offer to help them plan it: a sketch of the layout, what each frame shows, and what changes between frames. If they still want you to draw it, use the colors in "Drawing diagrams" in [slides/README.md](slides/README.md), match the style of the deck's existing diagrams, or ask the author what style they want if there are none yet, and say that it's a draft for them to refine.
- **Record where each image comes from,** so it can be edited later. Each deck's image folder (`slides/images/<deck>/`) has a `README.md` that says, for each image or sequence, what produced it: a design tool (with a link to the file and the frame names), a script (with the command that runs it), or a hand edit. When you add or change an image, update that record. If you don't know where an image came from, such as which design file it was exported from, ask rather than guess.
- **Morph frames keep their layer names.** Slides that share a `data-morph` name animate into each other by matching layers by name, so a layer keeps the same name in every frame of its sequence.
