// Short flourishes on top of a morph, named on a frame with
// data-morph-effects. Each one ends where it started, so the frames alone
// decide what's on screen once the morph is over. The only effect is pulse:
// whatever changes in the named layer swells and settles back, so the change
// is easier to spot.

import { layerName } from "./matching.js";
import { PULSE } from "./settings.js";
import { isDefinition } from "./svg.js";

const EFFECTS = {
  pulse: element => pulseTween(element, PULSE),
};

// A frame's data-morph-effects, such as "pulse: Tests Ordered, Patient", as
// a list of { effect, names }. Unknown effects are skipped with a warning.
export function parse(value) {
  if (!value) return [];

  return value.split(";").map(part => part.trim()).filter(Boolean).flatMap(part => {
    const [effect, list = ""] = part.split(/:(.*)/s).map(piece => piece.trim());
    if (!(effect in EFFECTS)) {
      console.warn(`svg-morph: unknown effect "${effect}"`);
      return [];
    }
    return [{ effect, names: list.split(",").map(name => name.trim()).filter(Boolean) }];
  });
}

// Each effect plays on the layers it names. Within a named layer, it plays on
// the outermost elements that change, so a box whose background changes color
// pulses its background and not its unchanged label. A named layer that's
// fading in plays the effect itself; one that's unchanged doesn't.
export function tweens(effects, toSvg, changedElements, oldVersionOf) {
  const effectTweens = [];

  for (const { effect, names } of effects) {
    for (const name of names) {
      const layers = [...toSvg.querySelectorAll("*")]
        .filter(element => layerName(element) === name && !isDefinition(element));
      if (layers.length === 0) console.warn(`svg-morph: no layer named "${name}" for ${effect}`);

      for (const layer of layers) {
        const changedInside = [layer, ...layer.querySelectorAll("*")].filter(element => changedElements.has(element));
        const outermost = changedInside.filter(element => !changedInside.some(other => other !== element && other.contains(element)));
        const isFadingIn = !oldVersionOf(layer);

        let playOn;
        if (outermost.length > 0) {
          playOn = outermost;
        } else if (isFadingIn) {
          playOn = [layer];
        } else {
          playOn = [];
        }
        for (const element of playOn) effectTweens.push(EFFECTS[effect](element));
      }
    }
  }

  return effectTweens;
}

// Scales the element around its own center, up by the pulse at the middle of
// the morph and back to its size at the end. It's a CSS scale, which adds to
// the element's own transform.
function pulseTween(element, pulse) {
  const original = {
    scale: element.style.scale,
    transformBox: element.style.transformBox,
    transformOrigin: element.style.transformOrigin,
  };
  element.style.transformBox = "fill-box";
  element.style.transformOrigin = "center";

  return {
    apply: t => { element.style.scale = String(1 + pulse * Math.sin(Math.PI * t)); },
    finish: () => Object.assign(element.style, original),
  };
}
