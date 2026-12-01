// Pairing the layers of two frames. A layer's name is its data-layer-name
// attribute, or its id when it has none, and the rules work for any SVG that
// names its layers the same way in every frame:
//
// - A layer is known by its path of names, so "Tests Ordered" > "Text"
//   matches itself in both frames, however the layers are ordered.
// - Layers with the same path (two "Text" layers in one box) are paired in
//   order.
// - An element without an id is matched by its tag and its position among
//   unnamed siblings, such as the second unnamed <path> in a layer.
// - The two <svg> elements always match.
// - Definitions (filters, masks and the like) aren't layers, since tools
//   give them generated ids, so they're never matched here.

import { isDefinition } from "./svg.js";

// Where a layer's name goes when its id can't hold it, since ids have to be
// unique and names can repeat.
export const LAYER_NAME_ATTRIBUTE = "data-layer-name";

export function layerName(element) {
  return element.getAttribute(LAYER_NAME_ATTRIBUTE) || element.id;
}

// Every drawn element in the frame, keyed by its path: the names of the
// layers above it and its own, from the <svg> down. An unnamed element is keyed by
// its tag and its position among unnamed siblings with that tag. Repeats of
// the same path are told apart by order.
export function elementsByKey(svg) {
  const keys = new Map([[svg, ""]]);
  const elements = new Map([["", svg]]);

  for (const element of svg.querySelectorAll("*")) {
    if (isDefinition(element)) continue;

    const parent = element.parentElement;
    let segment;
    if (layerName(element)) {
      segment = layerName(element);
    } else {
      const tag = element.tagName.toLowerCase();
      const unnamed = [...parent.children].filter(sibling => !layerName(sibling) && sibling.tagName.toLowerCase() === tag);
      segment = `<${tag} ${unnamed.indexOf(element)}>`;
    }

    const path = `${keys.get(parent)}/${segment}`;
    let key = path;
    let repeat = 2;
    while (elements.has(key)) {
      key = `${path} ${repeat}`;
      repeat++;
    }

    keys.set(element, key);
    elements.set(key, element);
  }

  return { keys, elements };
}
