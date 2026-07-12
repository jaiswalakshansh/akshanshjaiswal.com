#!/usr/bin/env bash
# One command to (re)build the blog. Bootstraps its own venv on first run.
#   ./build.sh
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  echo "· creating build venv..."
  python3 -m venv .venv
fi
if ! .venv/bin/python -c "import markdown" 2>/dev/null; then
  echo "· installing markdown..."
  .venv/bin/pip install -q --upgrade pip >/dev/null
  .venv/bin/pip install -q markdown
fi
echo "· building..."
.venv/bin/python build.py
echo "· done."
