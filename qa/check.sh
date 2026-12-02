#!/usr/bin/env bash
# Unity-less C# compile check for Assets/FarmTycoon/Scripts (target: Unity 6000.4, ugui 2.0,
# Input System 1.19, Active Input Handling = Input System only).
#
# Compiles the scripts with csc (C# 8, netstandard2.1) against REAL Unity reference assemblies
# (see qa/FarmGame.QA.props), one build per config, all configs in parallel:
#   [unity6]      PRIMARY  Unity 6 refs, ENABLE_INPUT_SYSTEM only, Input System 1.20 referenced,
#                          UnityEngine.Input NOT referenced (it throws at runtime in this mode)
#   [legacy]      default  Unity 6 refs, ENABLE_LEGACY_INPUT_MANAGER only, no Input System package
#   [bothinput]   --both-input   both input symbols + APIs (Active Input Handling = Both)
#   [compat2021]  --compat2021   Unity 2021.3.33 refs + Input System 1.14, ENABLE_INPUT_SYSTEM
#   [editor]      --editor       unity6 + UNITY_EDITOR + Editor/** scripts + UnityEditor.dll
#                                (UnityEditor.dll is 2021.1.14 -> approximate; Editor API drift possible)
# Obsolete-API diagnostics (CS0618/CS0612/CS0619) are reported as errors-to-fix.
# A diagnostic seen in every config that was built is tagged [all].
#
# Usage: qa/check.sh [options]
#   --src DIR        compile DIR/**/*.cs instead of Assets/FarmTycoon/Scripts
#   --only CFG       build only CFG (unity6|legacy|bothinput|compat2021|editor)
#   --editor | --both-input | --compat2021   add that optional config;  --all  = every config
#   --obsolete-as-warning   do not fail on CS0618/CS0612 (they are still listed)
#   -w, --warnings   list every warning (default: summary by code)
#   --raw            also dump raw MSBuild output
#   --selftest       verify the harness itself on qa/selftest/{ok,bad} (copied to temp dirs)
#
# Exit: 0 = no errors, 1 = compile errors (incl. obsolete API), 2 = harness/toolchain problem.
set -u -o pipefail

QA_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$QA_DIR/../Assets/FarmTycoon/Scripts"
CONFIGS="unity6 legacy"
SHOW_WARN=0
RAW=0
SELFTEST=0
EXTRA_PROPS=()

while [ $# -gt 0 ]; do
  case "$1" in
    --src) SRC="$2"; shift 2 ;;
    --only) CONFIGS="$2"; shift 2 ;;
    --editor) CONFIGS="$CONFIGS editor"; shift ;;
    --both-input) CONFIGS="$CONFIGS bothinput"; shift ;;
    --compat2021) CONFIGS="$CONFIGS compat2021"; shift ;;
    --all) CONFIGS="unity6 legacy bothinput compat2021 editor"; shift ;;
    --obsolete-as-warning) EXTRA_PROPS+=("-p:QaObsoleteAsWarning=true"); shift ;;
    -w|--warnings) SHOW_WARN=1; shift ;;
    --raw) RAW=1; shift ;;
    --selftest) SELFTEST=1; shift ;;
    -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
    *) echo "unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
done

proj_of() {
  case "$1" in
    unity6) echo "$QA_DIR/unity6/FarmGame.QA.Unity6.csproj" ;;
    legacy) echo "$QA_DIR/legacy/FarmGame.QA.Legacy.csproj" ;;
    bothinput) echo "$QA_DIR/bothinput/FarmGame.QA.BothInput.csproj" ;;
    compat2021) echo "$QA_DIR/compat2021/FarmGame.QA.Compat2021.csproj" ;;
    editor) echo "$QA_DIR/editor/FarmGame.QA.Editor.csproj" ;;
    *) echo "check.sh: unknown config '$1' (unity6|legacy|bothinput|compat2021|editor)" >&2; exit 2 ;;
  esac
}

# ---------- toolchain ----------
DOTNET="$(command -v dotnet || true)"
for c in /usr/lib/dotnet/dotnet /usr/share/dotnet/dotnet "$HOME/.dotnet/dotnet"; do
  [ -z "$DOTNET" ] && [ -x "$c" ] && DOTNET="$c"
done
if [ -z "$DOTNET" ]; then echo "check.sh: dotnet SDK not found (apt-get install -y dotnet-sdk-8.0)" >&2; exit 2; fi
PY="$(command -v python3 || true)"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 MSBUILDTERMINALLOGGER=off

# ---------- self-test ----------
if [ "$SELFTEST" = 1 ]; then
  T="$(mktemp -d "${TMPDIR:-/tmp}/farmqa-selftest.XXXXXX")"; trap 'rm -rf "$T"' EXIT
  mkdir -p "$T/ok" "$T/bad"
  cp -r "$QA_DIR"/selftest/ok/. "$T/ok/"; cp -r "$QA_DIR"/selftest/bad/. "$T/bad/"
  echo "== selftest 1/2: valid sample must compile in every config"
  "$QA_DIR/check.sh" --src "$T/ok" --all; r1=$?
  echo; echo "== selftest 2/2: broken sample must fail with the expected diagnostics per config"
  out="$("$QA_DIR/check.sh" --src "$T/bad" --all)"; r2=$?; echo "$out"
  ok=1
  [ $r1 -eq 0 ] || { echo "SELFTEST FAIL: valid sample did not compile"; ok=0; }
  [ $r2 -eq 1 ] || { echo "SELFTEST FAIL: broken sample exit code $r2 (expected 1)"; ok=0; }
  for pat in '\[all\].*CS1061' '\[all\].*CS1501' '\[legacy\].*CS0234' '\[unity6.*CS0103' \
             '\[bothinput\].*CS0128' 'CS0618.*velocity' '\[editor\].*CS0117' ; do
    echo "$out" | grep -Eq "$pat" || { echo "SELFTEST FAIL: missing /$pat/"; ok=0; }
  done
  [ $ok = 1 ] && { echo; echo "SELFTEST PASSED"; exit 0; } || exit 2
fi

# ---------- inputs ----------
if [ ! -d "$SRC" ]; then echo "check.sh: source dir not found: $SRC" >&2; exit 2; fi
SRC="$(cd "$SRC" && pwd)"
n_cs=$(find "$SRC" -name '*.cs' -type f -not -path '*/Editor/*' | wc -l)
n_ed=$(find "$SRC" -name '*.cs' -type f -path '*/Editor/*' | wc -l)
case " $CONFIGS " in *" editor "*) ed_note="compiled in [editor]" ;; *) ed_note="not compiled; use --editor" ;; esac
echo "check.sh: $n_cs script(s) in $SRC (+$n_ed in Editor/, $ed_note)"
echo "          configs: $CONFIGS | C# 8, netstandard2.1, real Unity 6 / 2021.3 reference assemblies"
if [ $((n_cs + n_ed)) -eq 0 ]; then echo "nothing to compile yet -> OK"; exit 0; fi

SEL="|"
for c in $CONFIGS; do p="$(proj_of "$c")" || exit 2; SEL="$SEL$(basename "$p" .csproj)|"
  # Restore once per config (no package deps; works offline).
  if [ ! -f "$(dirname "$p")/obj/project.assets.json" ]; then
    "$DOTNET" restore "$p" -nologo -v:q >/dev/null 2>&1 \
      || { echo "check.sh: dotnet restore failed for $c:" >&2; "$DOTNET" restore "$p" -nologo 2>&1 | tail -20 >&2; exit 2; }
  fi
done

LOG="$(mktemp "${TMPDIR:-/tmp}/farmqa-build.XXXXXX")"; trap 'rm -f "$LOG"' EXIT
start=$(date +%s.%N)
# build.proj runs target Rebuild (so warnings are always re-reported) on every config in parallel.
"$DOTNET" msbuild "$QA_DIR/build.proj" -nologo -m -v:q \
  "-clp:NoSummary;ForceNoAlign;DisableConsoleColor" -tl:off \
  "-p:QaConfigs=$SEL" "-p:ScriptsDir=$SRC" "${EXTRA_PROPS[@]}" >"$LOG" 2>&1
rc=$?
secs=$(awk -v s="$start" -v e="$(date +%s.%N)" 'BEGIN{printf "%.1f", e-s}')
[ $RAW = 1 ] && { echo "----- raw msbuild output -----"; cat "$LOG"; echo "------------------------------"; }

# ---------- runtime-portability notes (non-fatal): things csc cannot see ----------
notes=$(
  for f in $(grep -rlE --include='*.cs' 'GetBuiltinResource' "$SRC" 2>/dev/null); do
    if grep -q '"Arial.ttf"' "$f" && ! grep -q 'LegacyRuntime.ttf' "$f"; then
      printf '  NOTE %s: built-in "Arial.ttf" throws on Unity 2022.2+/6 -> use "LegacyRuntime.ttf"\n' "${f#$SRC/}"
    fi
  done
)
[ -n "$notes" ] && { echo; echo "RUNTIME NOTES (non-fatal):"; echo "$notes"; }

if [ -z "$PY" ]; then
  # Minimal fallback without python: raw diagnostics.
  grep -E ': error ' "$LOG" | sort -u
  echo "warnings: $(grep -E ': warning ' "$LOG" | sort -u | wc -l)  (${secs}s)"
  if grep -qE ': error ' "$LOG"; then exit 1; fi
  [ $rc -eq 0 ] && exit 0 || { tail -20 "$LOG"; exit 2; }
fi

"$PY" -I - "$LOG" "$SRC" "$rc" "$secs" "$SHOW_WARN" "$CONFIGS" <<'PYEOF'
import re, sys, collections
log, src, rc, secs, show_warn, configs = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5] == "1", sys.argv[6].split()
ORDER = ["unity6", "legacy", "bothinput", "compat2021", "editor"]
PROJ = {"Unity6": "unity6", "Legacy": "legacy", "BothInput": "bothinput", "Compat2021": "compat2021", "Editor": "editor"}
OBSOLETE = {"CS0618", "CS0612", "CS0619"}
pat = re.compile(r'^\s*(?P<file>.*?)(?:\((?P<line>\d+),(?P<col>\d+)(?:,\d+,\d+)?\))?\s*:\s*(?P<kind>error|warning)\s+(?P<code>[A-Z]+\d+)\s*:\s*(?P<msg>.*?)(?:\s+\[(?P<proj>[^\]]+)\])?\s*$')
diags = collections.OrderedDict()
other = []
for raw in open(log, encoding="utf-8", errors="replace"):
    raw = raw.rstrip("\n")
    m = pat.match(raw)
    if not m:
        if raw.strip(): other.append(raw)
        continue
    pm = re.search(r'FarmGame\.QA\.(\w+)\.csproj', m.group("proj") or "")
    cfg = PROJ.get(pm.group(1), "?") if pm else "?"
    f = m.group("file")
    if f.startswith(src + "/"): f = f[len(src) + 1:]
    elif not f or "/qa/" in f or f.endswith((".csproj", ".proj", ".props")): f = "<harness:" + f.rsplit("/", 1)[-1] + ">"
    kind = m.group("kind")
    if m.group("code") in OBSOLETE: kind = "obsolete-" + kind
    elif not m.group("code").startswith("CS"): kind = "harness-" + kind   # MSBxxxx / NUxxxx / NETSDKxxxx
    key = (kind, f, int(m.group("line") or 0), int(m.group("col") or 0), m.group("code"), m.group("msg"))
    diags.setdefault(key, set()).add(cfg)

def tag(cfgs):
    c = cfgs - {"?"}
    if len(configs) > 1 and c >= set(configs): return "all"
    return "+".join(x for x in ORDER if x in c) or "?"
def loc(k): return f"{k[1]}({k[2]},{k[3]})" if k[2] else k[1]
def srt(ks): return sorted(ks, key=lambda k: (k[1], k[2], k[3], k[4]))

errs  = srt([k for k in diags if k[0] == "error"])
obs   = srt([k for k in diags if k[0].startswith("obsolete-")])
warns = [k for k in diags if k[0] == "warning"]
obs_fail = [k for k in obs if k[0] == "obsolete-error"]
harness = [k for k in diags if k[0] == "harness-error"]

if errs:
    files = collections.Counter(k[1] for k in errs)
    print(f"\nERRORS: {len(errs)} in {len(files)} file(s)")
    for k in errs[:300]:
        print(f"  [{tag(diags[k])}] {loc(k)}: {k[4]}: {k[5]}")
    if len(errs) > 300: print(f"  ... {len(errs) - 300} more (use --raw)")
    missing = collections.Counter()
    for k in errs:
        if k[4] in ("CS0246", "CS0103"):
            mm = re.search(r"name '([^']+)'", k[5])
            if mm: missing[mm.group(1)] += 1
    if missing:
        print("  unresolved names (not written yet / typo / missing using?): " +
              ", ".join(f"{n} x{c}" for n, c in missing.most_common(25)))
if obs:
    print(f"\nOBSOLETE UNITY API (errors-to-fix): {len(obs)}")
    for k in obs[:200]:
        print(f"  [{tag(diags[k])}] {loc(k)}: {k[4]}: {k[5]}")
if warns:
    byc = collections.OrderedDict()
    for k in warns: byc.setdefault(k[4], []).append(k)
    print(f"\nWARNINGS: {len(warns)}  " + ", ".join(f"{c} x{len(v)}" for c, v in sorted(byc.items(), key=lambda kv: -len(kv[1]))))
    for c, v in sorted(byc.items(), key=lambda kv: -len(kv[1])):
        for k in (v if show_warn else v[:1]):
            more = "" if show_warn or len(v) == 1 else f"   (+{len(v)-1} more, -w to list)"
            print(f"  [{tag(diags[k])}] {loc(k)}: {c}: {k[5]}{more}")

nerr = len(errs) + len(obs_fail)
if nerr:
    print(f"\nRESULT: FAIL ({len(errs)} error(s), {len(obs)} obsolete-API, {len(warns)} warning(s); configs: {' '.join(configs)}; {secs}s)")
    sys.exit(1)
if harness:
    print("\nRESULT: HARNESS PROBLEM:")
    for k in harness: print(f"  [{tag(diags[k])}] {loc(k)}: {k[4]}: {k[5]}")
    sys.exit(2)
if rc != 0:
    print("\nRESULT: HARNESS PROBLEM - msbuild failed without C# diagnostics:")
    print("\n".join(other[-25:]))
    sys.exit(2)
print(f"\nRESULT: OK (0 errors, {len(obs)} obsolete-API, {len(warns)} warning(s); configs: {' '.join(configs)}; {secs}s)")
sys.exit(0)
PYEOF
