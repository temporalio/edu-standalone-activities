# /// script
# requires-python = ">=3.9"
# dependencies = ["pillow==11.3.0"]
# ///
"""Draw the lower third: the presenter's name and title on a black rounded card
over the bottom left of a 4K frame, as a transparent PNG the size of the frame.
The style follows the plain black name card in Temporal's produced videos: the
name in bold white, the title below it.

It runs through uv, which fetches Pillow the first time:

    uv run scripts/build_lower_third.py "Presenter Name" "Title, Team, Temporal" lower-third.png

build_rough_cut.py imports draw() and calls it with the name and title from the
deck's title slide.

The fonts are the bundled Poppins in slides/fonts/poppins/, so the card looks
the same on every machine.
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# --- The card ----------------------------------------------------------------

FRAME_WIDTH = 3840
FRAME_HEIGHT = 2160

CARD_LEFT = 380            # from the frame's left edge
CARD_BOTTOM = 190          # from the frame's bottom edge
CARD_MAX_WIDTH = 1920      # half the frame; a longer name or title is an error
CARD_RADIUS = 36
CARD_COLOR = (0, 0, 0, 255)
PADDING_TOP = 40
PADDING_SIDES = 64
PADDING_BOTTOM = 44

TEXT_COLOR = (255, 255, 255, 255)
FONTS = Path(__file__).resolve().parent.parent / "slides" / "fonts" / "poppins"
NAME_FONT = FONTS / "Poppins-SemiBold.ttf"
NAME_SIZE = 84
NAME_LINE_HEIGHT = 1.2     # as a multiple of the font size, as in CSS
TITLE_FONT = FONTS / "Poppins-Regular.ttf"
TITLE_SIZE = 48
TITLE_LINE_HEIGHT = 1.25
TITLE_GAP = 4              # between the name's line and the title's


class Line:
    """One line of text on the card, laid out the way CSS lays out a line box:
    the font's own height (ascent plus descent) centered in the line height."""

    def __init__(self, text, font_path, size, line_height):
        self.text = text
        self.font = ImageFont.truetype(str(font_path), size)
        self.height = size * line_height
        self.width = self.font.getlength(text)

    def baseline(self, top):
        """The y of the text's baseline, given the top of its line box."""
        ascent, descent = self.font.getmetrics()
        half_leading = (self.height - (ascent + descent)) / 2
        return top + half_leading + ascent


def card_width(name_line, title_line):
    """The card's width: its longer line, plus the padding on each side."""
    return PADDING_SIDES + max(name_line.width, title_line.width) + PADDING_SIDES


def check_fits(name, title):
    """Stop with an error if the card for the name and title would be wider
    than CARD_MAX_WIDTH."""
    width = card_width(Line(name, NAME_FONT, NAME_SIZE, NAME_LINE_HEIGHT),
                       Line(title, TITLE_FONT, TITLE_SIZE, TITLE_LINE_HEIGHT))
    if width > CARD_MAX_WIDTH:
        raise ValueError(f"The lower third for \"{name}\" / \"{title}\" would be {width:.0f} px wide, "
                         f"over the {CARD_MAX_WIDTH} px limit. Shorten the name or title.")


def draw(name, title, output):
    """Write the lower third for the name and title to the output PNG."""
    check_fits(name, title)
    name_line = Line(name, NAME_FONT, NAME_SIZE, NAME_LINE_HEIGHT)
    title_line = Line(title, TITLE_FONT, TITLE_SIZE, TITLE_LINE_HEIGHT)

    width = card_width(name_line, title_line)
    height = PADDING_TOP + name_line.height + TITLE_GAP + title_line.height + PADDING_BOTTOM
    left = CARD_LEFT
    bottom = FRAME_HEIGHT - CARD_BOTTOM
    top = bottom - height

    image = Image.new("RGBA", (FRAME_WIDTH, FRAME_HEIGHT), (0, 0, 0, 0))
    canvas = ImageDraw.Draw(image)
    canvas.rounded_rectangle((left, top, left + width, bottom), radius=CARD_RADIUS, fill=CARD_COLOR)

    text_left = left + PADDING_SIDES
    name_top = top + PADDING_TOP
    title_top = name_top + name_line.height + TITLE_GAP
    canvas.text((text_left, name_line.baseline(name_top)), name, font=name_line.font,
                fill=TEXT_COLOR, anchor="ls")
    canvas.text((text_left, title_line.baseline(title_top)), title, font=title_line.font,
                fill=TEXT_COLOR, anchor="ls")

    image.save(output)


# --- Entry point -------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name", help="the presenter's name")
    parser.add_argument("title", help="the presenter's title")
    parser.add_argument("output", type=Path, help="the PNG to write")
    args = parser.parse_args()
    try:
        draw(args.name, args.title, args.output)
    except ValueError as problem:
        sys.exit(str(problem))


if __name__ == "__main__":
    main()
