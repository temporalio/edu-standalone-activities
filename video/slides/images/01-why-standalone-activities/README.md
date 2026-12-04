# Image sources: 01-why-standalone-activities

Where each image in this folder comes from, so it can be edited later.

| Images | Source |
|:--|:--|
| `sprawl-1.svg` … `sprawl-8.svg` | Drawn by `make_diagrams.py` (`sprawl()`). One morph sequence: the simple setup of app, queue and Worker (1), then one box per frame with the question that added it, in the order the narration names them (2 to 5, set by `ADDED_ORDER`), then the pile folded into Temporal with each box keeping its label (6), then the definition of an Activity along the bottom (7), then the definition of a Standalone Activity along the top (8). The boxes come in as a cascade, each one fixing a problem the last one left. Every box is something Temporal does itself, which is why there's no dead-letter queue: Temporal doesn't have one. |
| `analogy-1.svg` … `analogy-5.svg` | Drawn by `make_diagrams.py` (`analogy()`), one frame per line of narration: the letter over the mailbox (1), the letter dropped and "Where is it?" (2), then the mailbox dims and the package comes in with its tracking number (3), its status (4), and its attempt and next try (5). The mailbox is the Task Queue mailbox from the getting-started videos ([`01-temporal-workers/mismatch-1.svg`](https://github.com/temporalio/edu-getting-started/blob/507782c29c097e27a18b1da54da7408499b60baf/typescript/video-scripts/slides/images/01-temporal-workers/mismatch-1.svg) in edu-getting-started), scaled up, with its shapes copied into the script. The tracking card's values match `ui-retrying.png`. |
| `job.svg` | Drawn by `make_diagrams.py` (`job()`): what a start call hands Temporal, with no SDK code: the Activity and its input, the ID, the Task Queue, the timeout. |
| `job-ring-1.svg` … `job-ring-4.svg` | Drawn by `make_diagrams.py` (`job_ring()`): overlays for `job.svg`, each a copy of the card with one row ringed. The deck stacks them on the card as fragments (in Reveal.js's built-in `r-stack` layout), so each row rings as the narration names it. |
| `callers-1.svg`, `callers-2.svg` | Drawn by `make_diagrams.py` (`callers()`): one Activity started as a job, then the same Activity as a Workflow step. |
| `ui-list.svg`, `ui-retrying-1.svg` … `ui-retrying-3.svg`, `ui-completed.svg` | Drawn by `make_diagrams.py` (`screenshot()`): the PNGs below with pink callouts, and zoom and pan between frames. Callout positions are in screenshot pixels, measured from the Web UI's layout. The retrying and completed frames cover the "Workflow SDK" row with a box in the page's background color (`SDK_ROW`), so the video doesn't point to one language. |
| `ui-list.png`, `ui-retrying.png`, `ui-completed.png` | Screenshots of the Temporal Web UI (UI 2.56.4, from Temporal CLI 1.10.1) in dark mode at 3840 × 2160, made with the scripts in `screenshots/`. |

Run the diagram script from the repo root after changing it:

```sh
python3 slides/images/01-why-standalone-activities/make_diagrams.py
```

The drawings were written as code, so their layer names are set in the script. A copy of every frame is in the Figma file [What Happens After “Done”? Diagrams](https://www.figma.com/design/lLkRmDqwlOWonY6oQdBqz1), in the Temporal organization, one section per morph sequence, with the same layer names. The script is still the source for the SVGs in this folder; if the Figma file becomes the source instead, export each frame as SVG with "Include id attribute" turned on and replace the files here.

## Retaking the screenshots

`screenshots/` holds what produced the Web UI data and the captures. It runs against its own dev server on ports 7299 and 8299, so it doesn't touch one on the default ports.

1. Start a dev server: `temporal server start-dev --port 7299 --ui-port 8299`
2. In `screenshots/`, with the Temporal Python SDK and `httpx` installed (for example `uv run --with temporalio --with httpx`), start `receiver.py` and `worker.py`, then run `seed.py`. It starts eight emails that send, one password reset the stand-in email provider rejects with 503 forever (`reset-email-u_1046`), one that fails after three attempts (`reset-email-u_1047`), and one with a one-hour start delay (`setup-reminder-u_1048`), so the list shows every status.
3. Wait 20 to 30 seconds after `seed.py` finishes, so `reset-email-u_1046` is on attempt 6, then capture with Playwright and the installed Chrome: `npm i playwright-core && node capture.mjs <output folder>`. After the retrying page, the script ends the stand-in provider's outage (`POST /recover` on `receiver.py`), waits for the job's next attempt to go through, and captures the same job completed.

The worker leaves stack traces out of failures (`NoStackTraceFailureConverter`), so no local file paths show in the UI. The attempt count and retry interval on the slides (attempt 6, 32 seconds) are what the capture showed; a retake will show different numbers, so update the narration on the `ui-retrying-2.svg` slide and the tracking card in `analogy()` to match.
