/*
 * Clip audio markers: a Reveal.js plugin that plays a short tone on every
 * step, so a screen recording of the deck can be cut into one clip per step
 * afterward (scripts/build_clips.py). It has no dependencies.
 *
 * It's off unless the deck is opened with ?beep in its address:
 *
 *   http://localhost:8000/?beep
 *
 * Every step forward (a new slide or a new fragment) plays a high tone, and
 * every step back a low one, so the script can tell a retake from a new step.
 * The recorder has to capture the computer's own sound for the tones to land in
 * the recording.
 *
 * Browsers only play sound after the page has been interacted with. The first
 * key press or click counts, and the tones come from Reveal's handling of it,
 * so in practice every step beeps.
 */
const ClipAudioMarkers = (() => {
  // --- configuration ---------------------------------------------------------

  // build_clips.py listens for these exact pitches, so change them together.
  const FORWARD_HZ = 1000;
  const BACK_HZ = 500;
  const TONE_MS = 60;
  const RAMP_MS = 5;      // fade in and out, so the tone starts and stops without a click
  const VOLUME = 0.5;

  // --- telling forward from back ---------------------------------------------

  // Reveal reports the slide we left and the one we arrived at, so the
  // direction is which of the two comes later in the deck.
  function slideChangeTone(reveal, event) {
    const slides = reveal.getSlides();
    if (slides.indexOf(event.currentSlide) > slides.indexOf(event.previousSlide)) {
      return FORWARD_HZ;
    }
    return BACK_HZ;
  }

  // --- playing a tone --------------------------------------------------------

  function beep(audio, hertz) {
    if (audio.state === "suspended") audio.resume();

    const start = audio.currentTime;
    const end = start + TONE_MS / 1000;
    const oscillator = audio.createOscillator();
    const gain = audio.createGain();

    oscillator.frequency.value = hertz;
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(VOLUME, start + RAMP_MS / 1000);
    gain.gain.setValueAtTime(VOLUME, end - RAMP_MS / 1000);
    gain.gain.linearRampToValueAtTime(0, end);

    oscillator.connect(gain).connect(audio.destination);
    oscillator.start(start);
    oscillator.stop(end);
  }

  // --- entry point -----------------------------------------------------------

  return {
    id: "clipaudiomarkers",
    init: reveal => {
      if (!new URLSearchParams(location.search).has("beep")) return;

      const audio = new AudioContext();

      reveal.on("slidechanged", event => beep(audio, slideChangeTone(reveal, event)));
      reveal.on("fragmentshown", () => beep(audio, FORWARD_HZ));
      reveal.on("fragmenthidden", () => beep(audio, BACK_HZ));
    },
  };
})();
