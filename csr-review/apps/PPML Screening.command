#!/bin/bash
# PPML Screening: the screening by title and abstract. The first start creates a Python environment beside this file and installs PySide6 and PyMuPDF.
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install --quiet PySide6 PyMuPDF; } || { echo "Python 3.12 or later is required."; exit 1; }
exec .venv/bin/python ../tools/screening_app_v2.py --set all "$@"
