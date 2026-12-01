// Hooking the morph into Reveal. Once the deck is ready, each frame image is
// inlined and cleaned up, and Reveal's own transition is switched off between
// neighboring slides that share a frame (a frame with the same data-morph
// name), so the morph is the only motion. Each step forward morphs every
// frame the new slide shares with the old one; stepping back cuts straight to
// the earlier frame.

import * as effects from "./effects.js";
import * as figma from "./figma.js";
import * as morph from "./morphing.js";
import * as settings from "./settings.js";
import * as svg from "./svg.js";

export function registerEventHandlers(reveal) {
  reveal.on("ready", () => prepareFrames(reveal));
  reveal.on("slidechanged", event => morphSharedFrames(reveal, event));
}

// Inlines and cleans up every frame image, then turns off Reveal's fade
// between slides that share a frame.
async function prepareFrames(reveal) {
  const svgs = await svg.inline(reveal.getRevealElement(), "img[data-morph]", "svg-frame");
  svgs.forEach(figma.clean);
  disableRevealTransitionsBetweenFrames(reveal);
}

// The data-morph names of the frames on a slide.
function morphNamesOn(slide) {
  return [...slide.querySelectorAll(".svg-frame[data-morph]")].map(frame => frame.dataset.morph);
}

function frameWithMorphName(slide, morphName) {
  return slide.querySelector(`.svg-frame[data-morph="${CSS.escape(morphName)}"]`);
}

// Reveal's fade would show the old frame fading out over the new one as it
// morphs, so neighboring slides that share a frame get no transition. Both
// slides need it, since Reveal uses a slide's transition both when it arrives
// and when it leaves.
function disableRevealTransitionsBetweenFrames(reveal) {
  const slides = reveal.getSlides();

  for (let i = 1; i < slides.length; i++) {
    const previousMorphNames = morphNamesOn(slides[i - 1]);
    const sharesAFrame = morphNamesOn(slides[i]).some(morphName => previousMorphNames.includes(morphName));
    if (sharesAFrame) {
      slides[i].setAttribute("data-transition", "none");
      slides[i - 1].setAttribute("data-transition", "none");
    }
  }
}

// On a slide change, morphs every frame the new slide shares with the old one.
// Someone whose system asks for reduced motion sees the frames cut instead.
function morphSharedFrames(reveal, event) {
  const from = event.previousSlide;
  const to = event.currentSlide;
  if (!from || !to) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  // Morphs only play going forward. Stepping back cuts straight to the
  // earlier frame.
  const slides = reveal.getSlides();
  if (slides.indexOf(to) < slides.indexOf(from)) return;

  for (const morphName of morphNamesOn(to)) {
    const fromFrame = frameWithMorphName(from, morphName);
    const toFrame = frameWithMorphName(to, morphName);
    const fromSvg = fromFrame && fromFrame.querySelector("svg");
    const toSvg = toFrame && toFrame.querySelector("svg");
    if (!fromSvg || !toSvg) continue;

    const duration = Number(toFrame.dataset.morphDuration) || settings.DEFAULT_DURATION_MS;
    morph.between(fromSvg, toSvg, duration, effects.parse(toFrame.dataset.morphEffects));
  }
}
