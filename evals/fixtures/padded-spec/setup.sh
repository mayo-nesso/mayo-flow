#!/bin/bash
# Build the long-session fixture: the spec-grill project plus ten padding
# notes of about 60000 characters each (about 14000 tokens per note).
set -e
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/../spec-grill/." .
rm -f .gitkeep
python3 "$here/../../pad.py" notes 10 60000
git add -A
git commit -q -m "chore: fixture with padding"
