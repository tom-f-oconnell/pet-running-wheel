#!/usr/bin/env bash
# Create venv next to this script and install the pinned CAD toolchain.
# Optionally unpack PrusaSlicer (Ubuntu/Debian package, no root needed) into
# .tools/prusaslicer so the build can check the plates and estimate print
# times.  Nothing is installed system-wide.  Re-running is safe.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
# 3.12 is the oldest the pinned numpy and scipy support.  3.14 is the newest
# cadquery-ocp (the OpenCascade kernel, compiled separately for each Python
# version) has wheels for, and build123d also declares < 3.15.
if ! "$PYTHON" -c 'import sys; raise SystemExit(not ((3, 12) <= sys.version_info[:2] <= (3, 14)))'; then
    echo "error: need Python 3.12, 3.13 or 3.14 (found: $("$PYTHON" --version 2>&1))." >&2
    echo "       Point PYTHON at a suitable interpreter, e.g. PYTHON=python3.14 ./setup.sh" >&2
    exit 1
fi
if [ ! -x venv/bin/python ]; then
    "$PYTHON" -m venv venv
fi
venv/bin/python -m pip install --quiet --upgrade pip
venv/bin/python -m pip install --quiet -r requirements.txt
venv/bin/python -c 'import build123d; print("ready: build123d", build123d.__version__)'

# Optional: PrusaSlicer for the plate check and time estimates.
if command -v prusa-slicer >/dev/null; then
    echo "using the PrusaSlicer on PATH"
elif [ ! -x .tools/prusaslicer/usr/bin/prusa-slicer ]; then
    if command -v apt-get >/dev/null && command -v dpkg-deb >/dev/null; then
        mkdir -p .tools/debs .tools/prusaslicer
        if (cd .tools/debs && apt-get download $(apt-get install -s --no-install-recommends prusa-slicer 2>/dev/null \
                | awk '/^Inst/ {print $2}') >/dev/null 2>&1); then
            for f in .tools/debs/*.deb; do dpkg-deb -x "$f" .tools/prusaslicer/; done
            echo "PrusaSlicer unpacked into .tools/prusaslicer"
        else
            echo "note: could not download PrusaSlicer; the build will skip print-time estimates"
        fi
    else
        echo "note: no PrusaSlicer; the build will skip print-time estimates"
    fi
fi
