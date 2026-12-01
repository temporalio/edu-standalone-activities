# SVG morph

A Reveal.js plugin that animates from one SVG frame to the next. Draw each step of a scene as a frame in Figma, export the frames as SVG, and the plugin animates whatever changes between them: things move, resize, change color, change shape, appear and disappear. It has no dependencies.

The plugin Reveal loads is [`svg-morph.js`](svg-morph.js), and its header comment is the detailed reference. The code itself is in [`svg-morph/`](svg-morph/), one file per job; `svg-morph.js` loads them when Reveal starts the plugin, so the deck must be served over HTTP. The test deck is [`test.html`](test.html).

## Using it

Load the script and register the plugin in the deck's `index.html`:

```html
<script src="plugin/svg-morph.js"></script>
```

```js
Reveal.initialize({
  plugins: [RevealMarkdown, /* … */ SvgMorph],
});
```

Then put one frame on each slide, giving every frame in a scene the same `data-morph` name:

```markdown
![](images/shift-1.svg) <!-- .element: data-morph="shift" -->

---

![](images/shift-2.svg) <!-- .element: data-morph="shift" -->
```

Frames with the same name on neighboring slides morph into each other. Stepping forward plays the morph; stepping back cuts straight to the earlier frame. Without the plugin, each frame still shows as a still image.

Two optional attributes, on the frame being morphed into:

- `data-morph-duration="3000"` sets how long the morph takes, in milliseconds. The default is 1000.
- `data-morph-effects="pulse: Layer Name"` adds a short effect to a named layer. `pulse` makes whatever changes in that layer swell and settle back. List several as `"pulse: Box, Clock"`.

## Building frames in Figma

The plugin matches layers between frames by their names, so most of what makes a scene animate well happens in Figma.

- **Export with "Include id attribute" turned on.** That's what puts the layer names into the SVG.
- **Name the layers that change.** A layer is matched by its path of names ("Clipboard" > "Tests Ordered"), so a layer keeps its identity between frames as long as its name and place in the tree stay the same. Unnamed shapes are matched by their position under their named parent.
- **Keep repeated names in the same order.** Figma exports repeats as "Dot", "Dot_2", "Dot_3", and the plugin ignores the numbers, pairing repeats by their order in the layer list. Reordering them in one frame swaps which one goes where. Distinct names avoid this.
- **A layer in both frames moves; a layer in one frame fades.** Anything that should travel, such as a clipboard sliding over or a cover wiping off a line of text, has to exist in both frames. A layer that only exists in the new frame fades in where it ends up, and one that only exists in the old frame fades out where it was.
- **Use 1% opacity for "there but invisible."** Figma drops a layer at 0% from its export. A layer at 1% or less is treated as fully invisible, so it can be present in a frame (to fade in while it moves, say) without being seen.
- **A frame can't be empty.** Figma won't export a frame with nothing visible in it. Keep at least one layer in the frame, at 1% if it shouldn't be seen.
- **Reveal text with a cover.** To make a line appear left to right, put a rectangle the color of the background over it, and shrink the rectangle from the left in the next frame.

Strokes, drop shadows, masks and clip paths all animate with their layer, so Figma's defaults (an inside stroke, a drop shadow) need no special handling.

## What it handles

| Changes between frames                                          | How it animates                                                                    |
|:----------------------------------------------------------------|:-----------------------------------------------------------------------------------|
| Position, size, radius, line ends                               | Blended                                                                            |
| Transforms (move, rotate, scale)                                | Blended                                                                            |
| Fill and stroke colors                                          | Blended                                                                            |
| Opacity                                                         | Blended; 1% or less counts as zero                                                 |
| Path shapes                                                     | Blended when both shapes have the same structure, otherwise switched straight away |
| A layer that appears or disappears                              | Faded, to or from the layer's own opacity                                          |
| A drop shadow or glow                                           | Blended, including the area the shadow covers                                      |
| A mask or clip path, such as Figma's inside and outside strokes | Moves with its layer                                                               |
| A gradient                                                      | Blended                                                                            |

The rule underneath: any attribute whose two values are colors, or numbers in the same arrangement, blends; anything else takes its new value straight away. Each frame's definition ids are made unique when it loads, so frames on the same page never pick up each other's shadows, masks or gradients.

## Testing

[`test.html`](test.html) is a deck with one case per behavior: the basics, a moving shadow, an inside stroke, the 1% rule, fades that respect a layer's opacity, repeated names, a cover wipe, the pulse effect and a slower morph. Each frame's speaker notes (press S) say what you should see. The frames in [`test/`](test/) are written the way Figma exports them.

To run it, serve the slides folder with `../run.sh` and open <http://localhost:8000/plugin/test.html>. When the plugin changes, step through every case; when a new kind of bug turns up, add a case for it here first, watch it fail, then fix it.
