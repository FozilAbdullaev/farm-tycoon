#!/usr/bin/env bash
# Downloads the Unity reference assemblies used by qa/check.sh into qa/lib (gitignored).
# All of them are real Unity metadata-only DLLs published on nuget.org (see qa/FarmGame.QA.props).
#
#   qa/lib/unity6/modules      UnityEngine.dll + UnityEngine.*Module.dll   Sulfur.GameLibs.Steam 1.0.7-ngd.0
#   qa/lib/unity6/packages     UnityEngine.UI, Unity.InputSystem(.ForUI)   (same package)
#   qa/lib/unity2021/modules   UnityEngine.Modules 2021.3.33 (netstandard2.0)
#   qa/lib/unity2021/packages  LethalCompany.GameLibs.Steam 81.0.5-ngd.0 (uGUI 2022.3 + Input System 1.14)
#   qa/lib/editor2021          UnityEditor.dll from Unity3D.SDK 2021.1.14.1
#
# Usage: qa/fetch_libs.sh [--force]     (needs curl + unzip; idempotent)
set -euo pipefail

QA_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$QA_DIR/lib"
FEED="https://api.nuget.org/v3-flatcontainer"

if [ "${1:-}" != "--force" ] && [ -f "$LIB/.complete" ]; then
  echo "fetch_libs: $LIB already populated (use --force to re-download)"; exit 0
fi
command -v curl >/dev/null || { echo "fetch_libs: curl missing" >&2; exit 2; }
command -v unzip >/dev/null || { echo "fetch_libs: unzip missing (apt-get install -y unzip)" >&2; exit 2; }

TMP="$(mktemp -d "${TMPDIR:-/tmp}/farmqa-libs.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT

# fetch <id> <version> -> extracts into $TMP/<id>
fetch() {
  local id="$1" ver="$2" lid; lid="$(echo "$1" | tr 'A-Z' 'a-z')"
  echo "fetch_libs: $id $ver"
  curl -sSfL --retry 4 -o "$TMP/$lid.nupkg" "$FEED/$lid/$ver/$lid.$ver.nupkg"
  mkdir -p "$TMP/$lid"
  unzip -q -o "$TMP/$lid.nupkg" '*.dll' -d "$TMP/$lid"
}

# copy <srcdir> <dstdir> <glob>...
copy() {
  local src="$1" dst="$2"; shift 2; mkdir -p "$dst"
  for g in "$@"; do
    local n=0
    for f in "$src"/$g; do [ -f "$f" ] && cp "$f" "$dst/" && n=$((n+1)); done
    [ $n -gt 0 ] || { echo "fetch_libs: nothing matched $src/$g" >&2; exit 2; }
  done
}

fetch Sulfur.GameLibs.Steam 1.0.7-ngd.0
fetch UnityEngine.Modules 2021.3.33
fetch LethalCompany.GameLibs.Steam 81.0.5-ngd.0
fetch Unity3D.SDK 2021.1.14.1

rm -rf "$LIB"; mkdir -p "$LIB"
S="$TMP/sulfur.gamelibs.steam/ref/netstandard2.0"
copy "$S" "$LIB/unity6/modules" 'UnityEngine.dll' 'UnityEngine.*Module.dll'
copy "$S" "$LIB/unity6/packages" 'UnityEngine.UI.dll' 'Unity.InputSystem.dll' 'Unity.InputSystem.ForUI.dll'
copy "$TMP/unityengine.modules/lib/netstandard2.0" "$LIB/unity2021/modules" 'UnityEngine.dll' 'UnityEngine.*Module.dll'
L="$TMP/lethalcompany.gamelibs.steam/ref/netstandard2.1"
copy "$L" "$LIB/unity2021/packages" 'UnityEngine.UI.dll' 'Unity.InputSystem.dll' 'Unity.InputSystem.ForUI.dll'
copy "$TMP/unity3d.sdk/lib" "$LIB/editor2021" 'UnityEditor.dll'

touch "$LIB/.complete"
echo "fetch_libs: done -> $(find "$LIB" -name '*.dll' | wc -l) DLLs in $LIB"
