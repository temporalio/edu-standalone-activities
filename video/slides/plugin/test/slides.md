## The basics

![](test/basics-1.svg) <!-- .element: data-morph="basics" style="width: 62%; margin: 0 auto;" -->

Advance: each shape does one thing it's labeled with, the amber pill fades out, and a purple pill fades in.

Note:

Each case in this deck is two or three frames written the way Figma exports
them; step forward to see the morph (stepping back cuts, by design). "Moves"
slides down, "Grows" gets bigger, "Recolors" turns from red to green,
"Reshapes" turns into a different triangle.

---

## The basics

![](test/basics-2.svg) <!-- .element: data-morph="basics" style="width: 62%; margin: 0 auto;" -->

Advance: each shape does one thing it's labeled with, the amber pill fades out, and a purple pill fades in.

---

## Moving shadow

![](test/shadow-1.svg) <!-- .element: data-morph="shadow" style="width: 62%; margin: 0 auto;" -->

Advance: the card slides right with its full background and shadow, never cut off.

Note:

Figma writes a drop shadow's filter region in page coordinates around the
layer's final position, so without the fix the card only shows once it reaches
the right side.

---

## Moving shadow

![](test/shadow-2.svg) <!-- .element: data-morph="shadow" style="width: 62%; margin: 0 auto;" -->

Advance: the card slides right with its full background and shadow, never cut off.

---

## Inside stroke

![](test/inside-stroke-1.svg) <!-- .element: data-morph="inside-stroke" style="width: 62%; margin: 0 auto;" -->

Advance: the box slides right in one piece, fill and outline together.

Note:

Figma exports an inside stroke as a fill drawn by a `<use>`, plus a stroke
trimmed by a mask that also uses `<use>`. Without the fix, the box appears at
the right straight away and the outline slides into it.

---

## Inside stroke

![](test/inside-stroke-2.svg) <!-- .element: data-morph="inside-stroke" style="width: 62%; margin: 0 auto;" -->

Advance: the box slides right in one piece, fill and outline together.

---

## Invisible at 1%

![](test/invisible-1.svg) <!-- .element: data-morph="invisible" style="width: 62%; margin: 0 auto;" -->

Only the purple bar shows. Advance: a green circle fades in while moving right.

Note:

The circle is in this frame at 1% opacity, which the plugin treats as zero, so
there should be no trace of it here.

---

## Invisible at 1%

![](test/invisible-2.svg) <!-- .element: data-morph="invisible" style="width: 62%; margin: 0 auto;" -->

Only the purple bar shows. Advance: a green circle fades in while moving right.

---

## Fades keep a layer's opacity

![](test/own-opacity-1.svg) <!-- .element: data-morph="own-opacity" style="width: 62%; margin: 0 auto;" -->

Advance: a red box fades in to half strength and stays there, and a second box, at 1%, never shows. Advance again: the red box fades out from half, not from full.

Note:

Without the fix, the half-strength box flashes to full strength and drops back
at the end, and the 1% box appears and vanishes.

---

## Fades keep a layer's opacity

![](test/own-opacity-2.svg) <!-- .element: data-morph="own-opacity" style="width: 62%; margin: 0 auto;" -->

Advance: a red box fades in to half strength and stays there, and a second box, at 1%, never shows. Advance again: the red box fades out from half, not from full.

---

## Fades keep a layer's opacity

![](test/own-opacity-3.svg) <!-- .element: data-morph="own-opacity" style="width: 62%; margin: 0 auto;" -->

Advance: a red box fades in to half strength and stays there, and a second box, at 1%, never shows. Advance again: the red box fades out from half, not from full.

---

## Repeated layer names

![](test/duplicates-1.svg) <!-- .element: data-morph="duplicates" style="width: 62%; margin: 0 auto;" -->

Advance: red goes up, amber goes down, green goes up, each staying in its own column.

Note:

All three layers are named "Dot". Figma exports them as Dot, Dot_2 and Dot_3,
and the plugin ignores the numbers, pairing repeats by their order.

---

## Repeated layer names

![](test/duplicates-2.svg) <!-- .element: data-morph="duplicates" style="width: 62%; margin: 0 auto;" -->

Advance: red goes up, amber goes down, green goes up, each staying in its own column.

---

## Cover wipe

![](test/cover-1.svg) <!-- .element: data-morph="cover" style="width: 62%; margin: 0 auto;" -->

Advance: the line appears left to right.

Note:

A cover the color of the paper hides the line and shrinks from the left, the
way the chart's handwriting is revealed.

---

## Cover wipe

![](test/cover-2.svg) <!-- .element: data-morph="cover" style="width: 62%; margin: 0 auto;" -->

Advance: the line appears left to right.

---

## Pulse effect

![](test/pulse-1.svg) <!-- .element: data-morph="pulse" style="width: 62%; margin: 0 auto;" -->

Advance: the box turns green and swells slightly before settling back.

---

## Pulse effect

![](test/pulse-2.svg) <!-- .element: data-morph="pulse" data-morph-effects="pulse: Box" style="width: 62%; margin: 0 auto;" -->

Advance: the box turns green and swells slightly before settling back.

---

## Slower morph

![](test/duration-1.svg) <!-- .element: data-morph="duration" style="width: 62%; margin: 0 auto;" -->

Advance: the box crosses in three seconds instead of one.

---

## Slower morph

![](test/duration-2.svg) <!-- .element: data-morph="duration" data-morph-duration="3000" style="width: 62%; margin: 0 auto;" -->

Advance: the box crosses in three seconds instead of one.
