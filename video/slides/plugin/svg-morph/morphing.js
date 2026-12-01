// Running one morph from one frame to the next. The new slide's frame is the
// one that animates: it starts looking like the old frame and moves to its own
// final state, while the old frame is never touched. Layers in both frames
// blend from their old version to their new one, a layer only in the new
// frame fades in, and a layer only in the old frame fades out as a copy.

import * as effects from "./effects.js";
import * as matching from "./matching.js";
import * as tweens from "./tweens.js";

// The morph animating each frame's SVG, so a new morph can finish the old one
// first.
const morphsInProgress = new Map();

const easeInOut = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

export function between(fromSvg, toSvg, durationMs, effectsToPlay) {
  if (morphsInProgress.has(toSvg)) morphsInProgress.get(toSvg).finish();

  const oldLayers = matching.elementsByKey(fromSvg);
  const newLayers = matching.elementsByKey(toSvg);

  // Each element's version in the other frame: the element with the same key.
  // The two frames' outermost groups share the empty key, so they always match.
  const oldVersionOf = newElement => oldLayers.elements.get(newLayers.keys.get(newElement)) || null;
  const newVersionOf = oldElement => newLayers.elements.get(oldLayers.keys.get(oldElement)) || null;

  const tweensToPlay = [];
  const changedElements = new Set();

  // Elements in both frames move from their old state to their new one. A new
  // element fades in, but only the outermost one: its children fade with it.
  for (const newElement of newLayers.keys.keys()) {
    const oldElement = oldVersionOf(newElement);
    if (oldElement) {
      const elementTweens = tweens.between(oldElement, newElement);
      tweensToPlay.push(...elementTweens);
      if (elementTweens.length > 0 && newLayers.keys.get(newElement) !== "") changedElements.add(newElement);
    } else if (oldVersionOf(newElement.parentElement)) {
      tweensToPlay.push(tweens.fadeIn(newElement));
    }
  }

  // Likewise, only the outermost element that's gone fades out; its copy
  // carries its children.
  for (const oldElement of oldLayers.keys.keys()) {
    const isGone = !newVersionOf(oldElement);
    const parentStayed = newVersionOf(oldElement.parentElement);
    if (isGone && parentStayed) {
      tweensToPlay.push(tweens.fadeOut(oldElement, toSvg, newVersionOf));
    }
  }

  tweensToPlay.push(...effects.tweens(effectsToPlay, toSvg, changedElements, oldVersionOf));

  if (tweensToPlay.length > 0) play(tweensToPlay, toSvg, durationMs);
}

// Runs the tweens over the duration, eased at both ends.
function play(tweensToPlay, toSvg, durationMs) {
  // The first state is set before the browser paints the new slide, so the
  // new frame never shows its final state early.
  tweensToPlay.forEach(tween => tween.apply(0));

  let frameRequest = null;
  const morphInProgress = {
    finish: () => {
      cancelAnimationFrame(frameRequest);
      tweensToPlay.forEach(tween => tween.finish());
      morphsInProgress.delete(toSvg);
    },
  };
  morphsInProgress.set(toSvg, morphInProgress);

  const startTime = performance.now();
  const animateNextFrame = now => {
    const progress = Math.min((now - startTime) / durationMs, 1);
    if (progress >= 1) {
      morphInProgress.finish();
      return;
    }

    const eased = easeInOut(progress);
    tweensToPlay.forEach(tween => tween.apply(eased));
    frameRequest = requestAnimationFrame(animateNextFrame);
  };
  frameRequest = requestAnimationFrame(animateNextFrame);
}
