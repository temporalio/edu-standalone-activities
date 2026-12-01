# Builds files derived from the sources. Output lands in build/, which is not
# committed.
#
# This Makefile belongs to the repo made from the template: set the defaults
# below for its own decks, bumper and music. Everything it runs (scripts/ and
# slides/plugin/) belongs to the template and is updated with `make pull-template`,
# never edited here.
#
#   make transcript                 write each deck's transcript into build/transcript/, for the teleprompter and
#                                   the LMS: its speaker notes, or for a deck without notes, its video transcribed
#                                   (VIDEO=file; the default is the rough cut). DECK=slides/name.md builds only that deck
#   make clips RECORDING=file.mp4   cut a ?beep recording of a deck into an animation and still per step,
#                                   in build/clips/<deck>/
#   make cue-times NARRATION=file   find when each of a deck's steps is spoken in a recording of its narration,
#                                   into build/cue-times/<deck>.json (transcribes it locally with Parakeet, through uvx)
#   make rough-cut NARRATION=file   render a rough cut of a deck's video from its narration, cue times and clips,
#                                   into build/rough-cut/<deck>.mp4, with the bumper where the deck's data-bumper
#                                   slide falls and music under the opening and closing (BUMPER and MUSIC below;
#                                   BUMPER= or MUSIC= on the command line leaves one out)
#   make captions                   captions for YouTube of a deck's finished video, worded from its transcript,
#                                   into build/captions/<deck>.srt (VIDEO=file names the video; the default is the
#                                   rough cut). Writes the transcript first if it's missing or older than the deck,
#                                   so a transcript edited by hand is kept until the deck changes
#   make pull-template              replace the template-owned files with the template's latest versions
#
# A piece has one deck per video. Commands that only read the decks build every
# deck unless DECK=slides/name.md names one. Commands that take a recording
# (clips, cue-times, rough-cut) work on the one deck that DECK names.

# --- this repo's settings -------------------------------------------------------

BUMPER ?= assets/bumpers/devrel-logo-reveal.mp4
# Music isn't kept in the repo: download a music file and save it as
# assets/music.mp3, which git ignores (see assets/README.md).
MUSIC ?= assets/music.mp3

# Template-owned files this repo deliberately changes, separated by spaces.
# make pull-template leaves them as they are.
TEMPLATE_OVERRIDES =

# --- which decks to read --------------------------------------------------------

# The one deck DECK names, or the slides folder, which means every deck.
ifdef DECK
DECKS_TO_READ = $(DECK)
else
DECKS_TO_READ = slides
endif

# The named deck's files: its finished video (VIDEO, or the rough cut) and its transcript.
DECK_NAME = $(basename $(notdir $(DECK)))
FINISHED_VIDEO = $(or $(VIDEO),build/rough-cut/$(DECK_NAME).mp4)
TRANSCRIPT = build/transcript/$(DECK_NAME).md

# --- template updates -----------------------------------------------------------

TEMPLATE_REPO ?= https://github.com/temporalio/edu-template-content.git
TEMPLATE_BRANCH ?= main
TEMPLATE_PATHS = scripts assets slides/plugin slides/temporal.css slides/fonts slides/backgrounds \
	slides/export-pdf.sh slides/run.sh slides/favicon.svg slides/README.md slides/images/examples

# --- targets --------------------------------------------------------------------

.PHONY: transcript clips cue-times rough-cut captions pull-template

transcript:
	python3 -I scripts/build_transcript.py "$(DECKS_TO_READ)" build/transcript $(if $(DECK),--video "$(FINISHED_VIDEO)")

clips:
	@if [ -z "$(DECK)" ]; then echo "Name the recording's deck with DECK=slides/name.md" >&2; exit 1; fi
	python3 -I scripts/build_clips.py "$(RECORDING)" "$(DECK)" build/clips

cue-times:
	@if [ -z "$(DECK)" ]; then echo "Name the narration's deck with DECK=slides/name.md" >&2; exit 1; fi
	python3 -I scripts/build_cue_times.py "$(NARRATION)" "$(DECK)" build/cue-times

rough-cut:
	@if [ -z "$(DECK)" ]; then echo "Name the deck to cut with DECK=slides/name.md" >&2; exit 1; fi
	@if [ -n "$(MUSIC)" ] && [ ! -f "$(MUSIC)" ]; then \
		echo "No music at $(MUSIC). Download a music file and save it as $(MUSIC) (see assets/README.md), or add MUSIC= to leave music out." >&2; \
		exit 1; \
	fi
	uv run --quiet scripts/build_rough_cut.py "$(NARRATION)" "$(DECK)" build/cue-times build/clips build/rough-cut \
		$(if $(BUMPER),--bumper "$(BUMPER)") $(if $(MUSIC),--music "$(MUSIC)")

captions:
	@if [ -z "$(DECK)" ]; then echo "Name the deck with DECK=slides/name.md" >&2; exit 1; fi
	@if [ ! -f "$(TRANSCRIPT)" ] || [ "$(DECK)" -nt "$(TRANSCRIPT)" ]; then \
		python3 -I scripts/build_transcript.py "$(DECK)" build/transcript --video "$(FINISHED_VIDEO)"; \
	fi
	python3 -I scripts/build_captions.py "$(TRANSCRIPT)" "$(FINISHED_VIDEO)" build/captions

# Checks out the template's copy of each template-owned path, then puts back this
# repo's committed copy of each override. Run it with no uncommitted changes to
# those paths. Files the template has deleted stay here until removed by hand.
# Review with `git diff` and commit.
pull-template:
	if ! git remote get-url template >/dev/null 2>&1; then \
		git remote add template "$(TEMPLATE_REPO)"; \
	fi
	git fetch template $(TEMPLATE_BRANCH)
	git checkout template/$(TEMPLATE_BRANCH) -- $(TEMPLATE_PATHS)
	if [ -n "$(strip $(TEMPLATE_OVERRIDES))" ]; then \
		git checkout HEAD -- $(TEMPLATE_OVERRIDES); \
	fi
	git status --short -- $(TEMPLATE_PATHS)
