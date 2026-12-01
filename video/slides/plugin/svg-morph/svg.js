// An SVG shown through an <img> is a single picture; inlined, each of its
// layers is an element on the page that can be changed. Every inlined SVG
// shares one page, and exports reuse the ids of their definitions (filters,
// masks, gradients and the like), so each SVG's ids are made unique as it's
// inlined. Otherwise one frame could pick up another's shadow or mask.

// Elements that aren't drawn themselves but are used by others: a shadow is
// a <filter> a shape points at, a fade can be a <mask>, a fill a gradient.
const DEFINITIONS = "defs, mask, clipPath, filter, linearGradient, radialGradient, pattern, marker, symbol";

let svgsInlined = 0;  // numbers each SVG, to make its definition ids unique

// Whether the element is a definition, or inside one.
export function isDefinition(element) {
  return element.closest(DEFINITIONS) !== null;
}

// Replaces each image under `root` that matches `selector` with a container
// of the given class holding the image's SVG, and returns those SVGs once
// they're all in place. The container takes the image's style and data-
// attributes. An image whose SVG can't be fetched stays as it is.
export async function inline(root, selector, containerClass) {
  const images = [...root.querySelectorAll(selector)];

  const svgs = await Promise.all(images.map(async image => {
    const source = image.getAttribute("src");
    const response = await fetch(source);
    if (!response.ok) {
      console.warn(`Could not inline the SVG at ${source} (${response.status})`);
      return null;
    }

    const container = document.createElement("div");
    container.className = containerClass;
    Object.assign(container.dataset, image.dataset);
    if (image.getAttribute("style")) container.setAttribute("style", image.getAttribute("style"));
    container.innerHTML = await response.text();
    image.replaceWith(container);

    const svg = container.querySelector("svg");
    fitToContainer(svg);
    makeDefinitionIdsUnique(svg, `inline-svg-${svgsInlined++}-`);
    return svg;
  }));

  return svgs.filter(svg => svg !== null);
}

// The container decides the size; the SVG scales to fill it.
function fitToContainer(svg) {
  svg.removeAttribute("width");
  svg.removeAttribute("height");
  svg.style.display = "block";
  svg.style.width = "100%";
  svg.style.height = "auto";
}

// A reference to a definition inside an attribute's value, such as
// filter="url(#filter0_d)". The id is the part in the brackets after the #.
const URL_REFERENCE = /url\(#([^)]+)\)/g;

// Puts the prefix on every definition's id, then on every reference to one,
// so each SVG's references lead to its own definitions.
function makeDefinitionIdsUnique(svg, prefix) {
  const renamedIds = prefixDefinitionIds(svg, prefix);
  prefixReferencesTo(renamedIds, svg, prefix);
}

// Puts the prefix on the id of every definition, and returns the ids as they
// were before.
function prefixDefinitionIds(svg, prefix) {
  const renamedIds = new Set();

  for (const element of svg.querySelectorAll("[id]")) {
    if (isDefinition(element)) {
      renamedIds.add(element.id);
      element.id = prefix + element.id;
    }
  }

  return renamedIds;
}

// Points every reference to a renamed id at its new name, in every attribute
// of every element.
function prefixReferencesTo(renamedIds, svg, prefix) {
  for (const element of svg.querySelectorAll("*")) {
    for (const { name, value } of [...element.attributes]) {
      const updated = withReferencesPrefixed(name, value, renamedIds, prefix);
      if (updated !== value) {
        element.setAttribute(name, updated);
      }
    }
  }
}

// An attribute's value with each reference to a renamed id prefixed. A
// reference is either an href of "#id", the way a <use> points at a shape, or
// url(#id), the way filter, mask, fill and the like point at a definition. A
// value can hold more than one url(#id).
function withReferencesPrefixed(name, value, renamedIds, prefix) {
  const prefixed = id => (renamedIds.has(id) ? prefix + id : id);

  const isHref = name === "href" || name === "xlink:href";
  if (isHref && value.startsWith("#")) {
    return "#" + prefixed(value.slice(1));
  }

  return value.replace(URL_REFERENCE, (_, id) => `url(#${prefixed(id)})`);
}
