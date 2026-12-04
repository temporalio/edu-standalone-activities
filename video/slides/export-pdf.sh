#!/usr/bin/env bash
#
# Render the Reveal.js deck to a PDF using Decktape (via Docker, no Node needed).
# Decktape steps through each slide and captures it as rendered, so the
# :has(.present) backgrounds and fixed-position logos all come through.
#
# Two builds:
#   default    4K, no notes, uncompressed — pristine, for embedding in video.
#   --review   Slide with speaker notes stacked below it, at 1080p and
#              compressed — a light file for distributing drafts for review.
#
# Usage:
#   ./export-pdf.sh [output.pdf]            # 4K slides        (default: slides.pdf)
#   ./export-pdf.sh --review [output.pdf]   # review draft     (default: review.pdf)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

PORT=8000
OUT=""
REVIEW=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --review) REVIEW=1; shift ;;
    -*) echo "Unknown option: $1" >&2; exit 1 ;;
    *)  OUT="$1"; shift ;;
  esac
done

# Per-build settings.
if [[ "$REVIEW" -eq 1 ]]; then
  OUT="${OUT:-review.pdf}"
  # 1080p slide with notes stacked below. The slide keeps a full 16:9 area in the
  # top 70% of the page, so the page is taller: height / 0.70 = height * 10/7.
  SIZE="1920x$(( 1080 * 10 / 7 ))"    # 1920x1542
  URL="http://host.docker.internal:$PORT/?showNotes=true&stacked=true"
else
  OUT="${OUT:-slides.pdf}"
  SIZE="3840x2160"                    # 4K
  URL="http://host.docker.internal:$PORT/"
fi

# Reveal needs HTTP (it fetches slides.md), so serve the folder locally.
python3 -m http.server "$PORT" >/dev/null 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT

# Wait for the server to respond.
until curl -s -o /dev/null "http://localhost:$PORT/"; do sleep 0.3; done

if [[ "$REVIEW" -eq 1 ]]; then
  # Render to a temp file, then compress into the final output (lower resolution
  # only shrinks the file once Ghostscript downsamples the embedded images).
  RAW="${OUT%.pdf}.raw.pdf"
  docker run --rm -t -v "$DIR:/slides" astefanutti/decktape \
    reveal "$URL" "/slides/$RAW" --size "$SIZE"
  echo "Compressing ..."
  docker run --rm -v "$DIR:/data" --entrypoint gs minidocks/ghostscript \
    -sDEVICE=pdfwrite -dPDFSETTINGS=/screen \
    -dNOPAUSE -dBATCH -dQUIET -sOutputFile="/data/$OUT" "/data/$RAW"
  rm -f "$DIR/$RAW"
  echo "Wrote $DIR/$OUT  (review draft: $SIZE, compressed)"
else
  docker run --rm -t -v "$DIR:/slides" astefanutti/decktape \
    reveal "$URL" "/slides/$OUT" --size "$SIZE"
  echo "Wrote $DIR/$OUT  (4K slides)"
fi
