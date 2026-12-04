// Everything specific to Figma. Its SVG export has quirks that would otherwise
// stop a frame from animating cleanly, so each frame is adapted to the rules
// the rest of the plugin works by; a frame from another tool might need
// different fixes. Four are corrected:
//
// - A layer at 1% opacity or less becomes invisible. Figma leaves a 0% layer
//   out of its export, so 1% is how a frame keeps a layer it doesn't show.
// - A <use> becomes a copy of the shape it points at, so a layer with an
//   inside or outside stroke moves in one piece.
// - The group Figma wraps a frame's layers in loses its id. The id is the
//   frame's name, which differs from frame to frame, and without it the two
//   frames' groups match each other.
// - Each layer's name moves from its id to a data-layer-name attribute,
//   without the number Figma adds to repeats ("Text_2" becomes "Text").

import { LAYER_NAME_ATTRIBUTE } from "./matching.js";
import { INVISIBLE_OPACITY } from "./settings.js";
import { isDefinition } from "./svg.js";
import { parseNumber } from "./values.js";

// The namespace of older SVG's xlink:href, the form of href some exports use.
const XLINK = "http://www.w3.org/1999/xlink";

export function clean(svg) {
  hideInvisibleLayers(svg);
  replaceUsesWithCopies(svg);
  removeFrameName(svg);
  moveLayerNamesOutOfIds(svg);
}

// Takes the id off the group Figma wraps a frame's layers in: the SVG's only
// child apart from its definitions.
function removeFrameName(svg) {
  const children = [...svg.children].filter(child => child.tagName.toLowerCase() !== "defs");
  if (children.length !== 1) return;

  const frameGroup = children[0];
  if (frameGroup.tagName.toLowerCase() === "g") frameGroup.removeAttribute("id");
}

// Figma exports a layer's name as its id, and since ids have to be unique, it
// numbers repeated names across the whole file ("Text", "Text_2", "Text_3").
// The number depends on every same-named layer earlier in the file, so it
// changes from frame to frame when one appears or disappears, and says
// nothing about which layer it is. Each layer's name moves to its own
// attribute without the number, and the id goes, so the same names can
// repeat without breaking ids being unique. Definitions keep their ids, since
// references point at them.
function moveLayerNamesOutOfIds(svg) {
  for (const element of svg.querySelectorAll("[id]")) {
    if (isDefinition(element)) continue;

    element.setAttribute(LAYER_NAME_ATTRIBUTE, element.id.replace(/_\d+$/, ""));
    element.removeAttribute("id");
  }
}

// Sets every layer at or below INVISIBLE_OPACITY to fully transparent.
function hideInvisibleLayers(svg) {
  for (const element of svg.querySelectorAll("[opacity]")) {
    const opacity = parseNumber(element.getAttribute("opacity"));
    if (opacity !== null && opacity <= INVISIBLE_OPACITY) element.setAttribute("opacity", "0");
  }
}

// SVG only draws a stroke centered on a shape's edge, so Figma fakes an
// inside or outside stroke: it draws a centered stroke at twice the width and
// trims it with a mask, keeping the inside or outside half. That needs the
// shape twice, once for the layer's fill and once as the mask's stencil, so
// the export defines the shape once, as geometry only, and draws it in both
// places with a <use>:
//
//   <use href="#shape" fill="#1C0DB2"/>                    the fill
//   <mask id="trim"><use href="#shape"/></mask>            the stencil
//   <path d="…" stroke-width="40" mask="url(#trim)"/>      the stroke
//
// A <use> draws its shape where the definition puts it, so when the layer
// moves between frames, the fill and the stencil would stay behind while the
// stroke moves. Each <use> becomes a copy of its shape instead, carrying the
// <use>'s own attributes (Figma puts the fill there), and the copy moves like
// any other element.
function replaceUsesWithCopies(svg) {
  for (const use of svg.querySelectorAll("use")) {
    const targetHref = use.getAttribute("href") || use.getAttributeNS(XLINK, "href") || "";
    if (!targetHref.startsWith("#")) continue;

    // A <use> offset with x or y would need the offset turned into a
    // transform on the copy. Figma's export doesn't write one, so it's left
    // as it is, and said so, since that layer won't animate.
    if (use.hasAttribute("x") || use.hasAttribute("y")) {
      console.warn(`Figma cleanup: left the <use> of ${targetHref} as it is, because it has an x or y offset, so it won't animate`);
      continue;
    }

    const shape = svg.querySelector(`#${CSS.escape(targetHref.slice(1))}`);
    if (!shape) continue;

    const copy = shape.cloneNode(true);
    copy.removeAttribute("id");
    for (const { name, value } of use.attributes) {
      if (name !== "href" && name !== "xlink:href") copy.setAttribute(name, value);
    }
    use.replaceWith(copy);
  }
}
