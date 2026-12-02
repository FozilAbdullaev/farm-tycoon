#!/usr/bin/env bash
# Creates tools/art3d/.venv with Blender-as-a-module (bpy, includes Cycles + OpenImageDenoise) + Pillow/numpy.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q bpy pillow numpy
.venv/bin/python -c "import bpy; print('bpy', bpy.app.version_string)"
