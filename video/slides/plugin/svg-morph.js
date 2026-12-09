/*
 * SVG morph: a Reveal.js plugin that animates from one SVG frame to the next,
 * such as frames exported from Figma. It has no dependencies.
 *
 * A frame is an image of an SVG file with a data-morph name, in Markdown or HTML:
 *
 *   ![](frames/shift-1.svg) <!-- .element: data-morph="shift" -->
 *   <img src="frames/shift-1.svg" data-morph="shift">
 *
 * Frames with the same data-morph name on neighboring slides morph into each
 * other: layers are matched by their Figma layer names (exported with "Include
 * id attribute"), whatever differs between the two versions of a layer
 * animates, a layer only in the new frame fades in, and one only in the old
 * frame fades out. Morphs play going forward; stepping back cuts straight to
 * the earlier frame. Without the plugin, each frame shows as a still image.
 *
 * In Figma, set a layer that has to be in a frame but not seen (one that fades
 * in while it moves, say) to 1% opacity: Figma leaves 0% layers out of its
 * export, and the plugin treats 1% as invisible.
 *
 * Optional: data-morph-duration="1500" on a frame sets how long the morph into
 * it takes, in milliseconds. data-morph-effects adds short effects to named
 * layers during the morph into it, as "effect: Layer, Layer; effect: Layer":
 *
 *   data-morph-effects="pulse: Medication Administered"
 *
 * Effects end where they start, so they never change what a frame shows. The
 * only effect is pulse: whatever changes in the layer swells and settles back,
 * so the change is easier to spot. A style on the frame (a width, for example)
 * sizes the inline SVG.
 *
 * The code lives in svg-morph/, one file per job, each importing what it
 * uses from the others, and each file's opening comment explains how its part
 * works. In the order they come into play:
 *
 *   plugin.js     hooks into Reveal: sets up the frames, morphs on each step forward
 *   svg.js        working with SVG on the page: inlining image files, spotting definitions
 *   figma.js      everything specific to Figma: adapts its export to the plugin's rules
 *   morphing.js   runs one morph
 *   matching.js   pairs the layers of two frames
 *   tweens.js     works out what changes between two versions of a layer
 *   values.js     reads numbers, colors and transforms
 *   effects.js    the pulse
 *   settings.js   the values to adjust when tuning
 *
 * This file is the plugin Reveal sees, loaded with an ordinary script tag
 * like the other plugins. When Reveal starts it, it loads the parts, and
 * Reveal waits for them before the deck is ready. The page has to be served
 * over HTTP for that, as it already is for the Markdown plugin.
 */
const SvgMorph = (() => {
  // Where this file was loaded from, so the parts load from beside it on any
  // page that uses the plugin. It's only known while the file first runs.
  const partsFolder = new URL("svg-morph/", document.currentScript.src);

  return {
    id: "svgmorph",
    init: async reveal => {
      const { registerEventHandlers } = await import(new URL("plugin.js", partsFolder));
      registerEventHandlers(reveal);
    },
  };
})();
