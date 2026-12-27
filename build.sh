#!/usr/bin/env sh
set -eu
# Explicit target-host Python; no automatic installation, tests, or publication.
: "${OCCTWRAP_PYTHON:?Set OCCTWRAP_PYTHON to the captured Python executable}"
wrapper_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec "$OCCTWRAP_PYTHON" "$wrapper_root/tools/production.py" --workspace "$wrapper_root" "$@"
