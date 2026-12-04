"""Reading a Reveal.js Markdown deck: its slides, their notes, and its steps.

A deck is a Markdown file in slides/, with slides separated by a line of `---`
or `----`. A slide's speaker notes are everything after a line starting with
`Note:`. A step is a slide, or a click of its fragments: the scripts that cut
and edit video work one step at a time, so they all count steps the same way,
here.

    deck = Deck.read("slides/02-reliability.md")
    deck.name                       02-reliability
    deck.slides[73].title           Who handles what
    deck.slides[73].layout          default
    deck.slides[73].notes.lines     the notes' lines as written
    deck.steps[0].id                001-building-applications-to-survive
    step.cue                        the words the step happens on
    deck.presenter                  the presenter's name and title, from the title slide

A step's id names its clips and its entry in the cue file, so it's what ties a
step together across the files the scripts write.
"""

import re
from pathlib import Path
from typing import NamedTuple

SLIDE_SEPARATORS = {"---", "----"}
NOTES_START = "Note:"
FRAGMENT = 'class="fragment"'
SLIDE_COMMENT = re.compile(r"<!--\s*\.slide:([^>]*)-->")
SLIDE_CLASSES = re.compile(r'<!--\s*\.slide:[^>]*class="([^"]+)"')
CAMERA_LAYOUTS = {"headshot", "side-by-side"}   # the slide classes that place the camera
MORPH_NAME = re.compile(r'data-morph="([^"]+)"')
ANIMATE_TAG = "[Animate]"   # goes right before the word a fragment click happens on


class Notes:
    """A slide's speaker notes. An [Animate] tag can sit anywhere in them: at
    the start of a line, of a sentence, or before any word. The slide's next
    fragment click happens on the word after it."""

    def __init__(self, lines):
        self.lines = lines

    @property
    def spoken_lines(self):
        """The non-blank lines with every [Animate] tag removed: the words as
        they're spoken."""
        spoken = [without_animate_tags(line) for line in self.lines]
        return [line for line in spoken if line]

    @property
    def spoken_text(self):
        """The spoken lines joined into one string."""
        return " ".join(self.spoken_lines)

    @property
    def animation_cues(self):
        """For each [Animate] tag, in order, the spoken words from the tag to the
        end of the notes: the first is the cue for the slide's first fragment
        click, and so on. A cue runs on past the end of its line, so a tag on a
        line's last word still has words to be found by."""
        text = " ".join(self.lines)
        return [without_animate_tags(text[tag.end():]) for tag in re.finditer(re.escape(ANIMATE_TAG), text)]


class Slide:
    """One slide of a deck. Its number counts from 1."""

    def __init__(self, number, lines):
        self.number = number
        self.lines = lines

    @property
    def title(self):
        """The slide's first heading, or None if it has no heading."""
        for line in self.lines:
            if line.startswith("#"):
                return line.lstrip("#").strip()
        return None

    @property
    def notes(self):
        """The speaker notes: the non-blank lines after the `Note:` marker,
        which are empty for a slide without notes."""
        for i, line in enumerate(self.lines):
            if line.startswith(NOTES_START):
                lines = [line[len(NOTES_START):]] + self.lines[i + 1:]
                return Notes([line.strip() for line in lines if line.strip()])
        return Notes([])

    @property
    def morph(self):
        """The slide's `data-morph` name, or None if it isn't part of a morph."""
        for line in self.lines:
            match = MORPH_NAME.search(line)
            if match:
                return match.group(1)
        return None

    @property
    def layout(self):
        """Where the camera goes when the slide is in the video: "headshot" or
        "side-by-side" for a slide with that class, and "default" for any other
        slide. Other classes, such as split, only arrange the slide itself."""
        for line in self.lines:
            match = SLIDE_CLASSES.search(line)
            if match is None:
                continue
            for name in match.group(1).split():
                if name in CAMERA_LAYOUTS:
                    return name
        return "default"

    def data(self, name):
        """The value of the slide's data-<name> attribute, set in its `.slide:`
        comment, or None if it has none."""
        value = None
        for line in self.lines:
            comment = SLIDE_COMMENT.search(line)
            if comment:
                attribute = re.search(rf'data-{re.escape(name)}="([^"]*)"', comment.group(1))
                if attribute:
                    value = attribute.group(1)
        return value

    @property
    def fragment_clicks(self):
        """How many clicks the slide's fragments take. Fragments that share a
        data-fragment-index appear together, on one click."""
        unindexed = 0
        indexes = set()
        for line in self.lines:
            for fragment in re.findall(r"<!--\s*\.element:[^>]*-->", line):
                if FRAGMENT not in fragment:
                    continue
                index = re.search(r'data-fragment-index="(\d+)"', fragment)
                if index:
                    indexes.add(index.group(1))
                else:
                    unindexed += 1
        return unindexed + len(indexes)

    @property
    def id(self):
        """The slide's number and title, with the title in lowercase words joined
        by hyphens: slide 63, "What we'd have to build", is
        063-what-wed-have-to-build. A slide without a title is untitled."""
        if self.title is None:
            title = "untitled"
        else:
            title = re.sub(r"['’]", "", self.title.lower())
            title = re.sub(r"[^a-z0-9]+", "-", title).strip("-")
        return f"{self.number:03d}-{title}"


class Step:
    """One step of a deck: a slide (fragments is 0), or one click of its
    fragments (fragments is how many clicks are showing)."""

    def __init__(self, slide, fragments):
        self.slide = slide
        self.fragments = fragments

    @property
    def id(self):
        """The slide's id, then -f1, -f2 and so on for a click of its
        fragments, such as 074-who-handles-what-f2."""
        if self.fragments == 0:
            return self.slide.id
        return f"{self.slide.id}-f{self.fragments}"

    @property
    def cue(self):
        """The spoken words from where this step happens to the end of the
        notes: for a slide, all of its notes, and for a fragment click, the
        words after its [Animate] tag. Whoever finds the step in a recording
        needs only the first few. None if there are no words to find it by."""
        notes = self.slide.notes
        if self.fragments == 0:
            return notes.spoken_text or None

        if self.fragments > len(notes.animation_cues):
            return None
        return notes.animation_cues[self.fragments - 1] or None


class Presenter(NamedTuple):
    """Who presents a deck: their name, and their title, such as their role and
    company."""
    name: str
    title: str


class Deck:
    """A deck's slides and steps, in order. Its name is the file's name without
    the extension, such as 02-reliability."""

    def __init__(self, name, text):
        self.name = name
        self.slides = [Slide(number, lines) for number, lines in enumerate(split_slides(text), start=1)]
        self.steps = [
            Step(slide, fragments)
            for slide in self.slides
            for fragments in range(slide.fragment_clicks + 1)
        ]

    @classmethod
    def read(cls, path):
        """The deck in the Markdown file at path."""
        path = Path(path)
        return cls(path.stem, path.read_text())

    @property
    def presenter(self):
        """The deck's Presenter, from the data-presenter-name and
        data-presenter-title attributes on its title slide, the first. None if
        the title slide names no presenter."""
        title_slide = self.slides[0]
        name = title_slide.data("presenter-name")
        title = title_slide.data("presenter-title")
        if (name is None) != (title is None):
            raise ValueError(f"{title_slide.id} needs both data-presenter-name and data-presenter-title, or neither")

        if name is None:
            presenter = None
        else:
            presenter = Presenter(name, title)
        return presenter

    def validate_animation_cues(self):
        """Raise a ValueError naming every slide whose [Animate] tags don't match
        its fragment clicks one for one. Reading a deck doesn't check this, so
        a deck that's still being drafted can be read; a script that pairs each
        click with its tag runs this first."""
        mismatches = [
            f"{slide.id} has {len(slide.notes.animation_cues)} [Animate] tags "
            f"but {slide.fragment_clicks} fragment clicks"
            for slide in self.slides
            if len(slide.notes.animation_cues) != slide.fragment_clicks
        ]
        if mismatches:
            raise ValueError("Each fragment click needs its own [Animate] tag:\n  "
                             + "\n  ".join(mismatches))


def split_slides(text):
    """Split a deck's text into slides, each a list of its lines."""
    slides = []
    lines = []
    for line in text.splitlines():
        if line.rstrip() in SLIDE_SEPARATORS:
            slides.append(lines)
            lines = []
        else:
            lines.append(line)
    slides.append(lines)
    return slides


def without_animate_tags(text):
    """The text with every [Animate] tag, and the space after it, removed."""
    return re.sub(re.escape(ANIMATE_TAG) + r"[ \t]*", "", text).strip()
