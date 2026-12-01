#!/usr/bin/env bash
#
# Serve the Reveal.js slides over HTTP at http://localhost:8000/
# Usage: ./run.sh
#
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "$DIR"
echo "Serving slides at http://localhost:8000/  (press Ctrl+C to stop)"
python3 -m http.server 8000
