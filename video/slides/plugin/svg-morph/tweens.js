// What changes between two versions of a layer, as tweens: each one sets the
// new version's attributes for a moment t between 0 and 1, and puts them back
// exactly when it finishes. Everything blends in the SVG's own coordinates.
//
// What blends: any attribute whose two values are colors, or numbers in the
// same arrangement (a single number, a list, or a path with the same
// structure). Transforms blend as moves, turns and stretches. Anything else
// takes its new value straight away. An attribute missing from one version
// counts as its SVG default, since SVG files often leave out values at their
// default (an opacity of 1, say).
//
// When both versions of a layer refer to a definition (a shadow, mask, clip
// path or gradient), the two definitions blend along with the layer, so a
// shadow or a trimmed stroke moves with it.

import { LAYER_NAME_ATTRIBUTE } from "./matching.js";
import { compose, decompose, matrixOf, parseColor, parseNumber, referenceOf, shortestTurn, splitNumbers } from "./values.js";

// SVG's value for an attribute that isn't written. Attributes without a
// usable default (width, height, the radii) aren't listed, so a version
// missing one of those doesn't animate it.
const DEFAULTS = {
  "x": 0, "y": 0, "cx": 0, "cy": 0, "x1": 0, "y1": 0, "x2": 0, "y2": 0, "dx": 0, "dy": 0,
  "opacity": 1, "fill-opacity": 1, "stroke-opacity": 1, "stroke-width": 1,
};

// Attributes that never blend: identity, the transform (blended on its own),
// and inline styles.
const UNBLENDED = new Set(["id", LAYER_NAME_ATTRIBUTE, "class", "style", "transform"]);

// Attributes that point at a definition, as url(#id).
const REFERENCES = ["filter", "mask", "clip-path", "fill", "stroke"];

const blend = (from, to, t) => from + (to - from) * t;

// Everything that differs between an element's old and new versions.
export function between(source, target) {
  return [
    ...attributeTweens(source, target),
    ...transformTweens(source, target),
    ...definitionTweens(source, target),
  ];
}

// Each attribute either version has that can blend: two colors, or two
// number arrangements with the same structure.
function attributeTweens(source, target) {
  const names = new Set([...source.getAttributeNames(), ...target.getAttributeNames()]);
  const tweens = [];

  for (const name of names) {
    if (UNBLENDED.has(name)) continue;

    const fallback = name in DEFAULTS ? String(DEFAULTS[name]) : null;
    const fromValue = source.getAttribute(name) ?? fallback;
    const toValue = target.getAttribute(name) ?? fallback;
    if (fromValue === null || toValue === null || fromValue === toValue) continue;

    const fromColor = parseColor(fromValue);
    const toColor = parseColor(toValue);
    if (fromColor && toColor) {
      tweens.push(attributeTween(target, name, t => {
        const [red, green, blue, alpha] = fromColor.map((part, i) => blend(part, toColor[i], t));
        return `rgba(${Math.round(red)}, ${Math.round(green)}, ${Math.round(blue)}, ${alpha})`;
      }));
      continue;
    }

    const from = splitNumbers(fromValue);
    const to = splitNumbers(toValue);
    if (!from || !to || from.skeleton !== to.skeleton) continue;

    tweens.push(attributeTween(target, name, t => {
      let index = 0;
      return to.skeleton.replace(/#/g, () => String(blend(from.numbers[index], to.numbers[index++], t)));
    }));
  }

  return tweens;
}

function transformTweens(source, target) {
  const fromMatrix = matrixOf(source);
  const toMatrix = matrixOf(target);
  if (fromMatrix.every((part, i) => part === toMatrix[i])) return [];

  const from = decompose(fromMatrix);
  const to = decompose(toMatrix);
  const turn = shortestTurn(from.rotation, to.rotation);

  return [attributeTween(target, "transform", t => {
    const matrix = compose({
      translateX: blend(from.translateX, to.translateX, t),
      translateY: blend(from.translateY, to.translateY, t),
      rotation: from.rotation + turn * t,
      skew: blend(from.skew, to.skew, t),
      scaleX: blend(from.scaleX, to.scaleX, t),
      scaleY: blend(from.scaleY, to.scaleY, t),
    });
    return `matrix(${matrix.join(" ")})`;
  })];
}

// A definition the element refers to (its shadow, mask, clip path or
// gradient) blends from the old version's to the new one's, along with
// everything inside it, paired in order. A frame's shadow regions and mask
// shapes sit around where its layers are in that frame, so without this a
// moving layer would be cut off until it arrived.
function definitionTweens(source, target) {
  const tweens = [];

  for (const attribute of REFERENCES) {
    const fromDefinition = referenceOf(source, attribute);
    const toDefinition = referenceOf(target, attribute);
    if (fromDefinition && toDefinition) tweens.push(...pairedTweens(fromDefinition, toDefinition));
  }

  return tweens;
}

function pairedTweens(source, target) {
  const tweens = between(source, target);

  [...target.children].forEach((child, i) => {
    const oldChild = source.children[i];
    if (oldChild && oldChild.tagName === child.tagName) tweens.push(...pairedTweens(oldChild, child));
  });

  return tweens;
}

// Sets one attribute along the way, and puts the original value back exactly
// when the tween ends.
function attributeTween(element, name, valueAt) {
  const original = element.getAttribute(name);
  return {
    apply: t => element.setAttribute(name, valueAt(t)),
    finish: () => (original === null ? element.removeAttribute(name) : element.setAttribute(name, original)),
  };
}

// An element's own opacity, which a fade ends at (or starts from) rather than
// full strength, so a layer that's meant to be faint or invisible stays that
// way.
const ownOpacity = element => parseNumber(element.getAttribute("opacity")) ?? 1;

export function fadeIn(element) {
  const original = element.style.opacity;
  const opacity = ownOpacity(element);
  return {
    apply: t => { element.style.opacity = String(opacity * t); },
    finish: () => { element.style.opacity = original; },
  };
}

// An element that only the old frame has fades out as a copy placed in the
// new frame, inside the same parent when the new frame has it. The copy is
// unnamed, so it's never taken for one of the new frame's layers.
export function fadeOut(source, toSvg, targetOf) {
  const copy = source.cloneNode(true);
  for (const element of [copy, ...copy.querySelectorAll("*")]) {
    element.removeAttribute("id");
    element.removeAttribute(LAYER_NAME_ATTRIBUTE);
  }

  (targetOf(source.parentElement) || toSvg).appendChild(copy);

  const opacity = ownOpacity(copy);
  return {
    apply: t => { copy.style.opacity = String(opacity * (1 - t)); },
    finish: () => copy.remove(),
  };
}
