#!/usr/bin/env bash
# Build a FROM-SOURCE Jellyfin image: the whole Jellyfin.Server published from a
# series branch, replacing /usr/lib/jellyfin/bin in the pinned LSIO base image.
# jellyfin-web, ffmpeg, s6 init and the volume layout stay from the base image.
#
# Why not build.sh: build.sh swaps only the DLLs a patch touches, which cannot carry
# upstream changes that add EF migrations or change several assemblies' contracts at
# once (#18258 index migration, #18072). Here every assembly comes from one build.
#
# Like build.sh it never touches the running container. Default tag is
# jellyfin-patched:<VERSION>-full-test so it cannot be mistaken for a release.
#
#   SERIES=patched/12.4-full build/build-full.sh
set -euo pipefail

REPO_DIR="${REPO_DIR:-$HOME/jellyfin-patches}"
SRC_DIR="${SRC_DIR:-$HOME/src/jellyfin}"
SERIES="${SERIES:-patched/12.4-full}"
BASE_IMAGE="${BASE_IMAGE:-$(cat "$REPO_DIR/BASE_IMAGE")}"
OUT_IMAGE="${OUT_IMAGE:-jellyfin-patched:$(cat "$REPO_DIR/VERSION")-full-test}"
DOTNET="${DOTNET:-$HOME/.dotnet/dotnet}"
STAGE=""; BASE_DIR=""

say() { printf '\n=== %s ===\n' "$*"; }

cd "$SRC_DIR"
git rev-parse --verify --quiet "$SERIES" >/dev/null || { echo "no such branch: $SERIES"; exit 1; }
REV="$(git rev-parse --short=10 "$SERIES")"
WORKTREE="$(mktemp -d -t jellyfin-full-XXXXXX)"
git worktree add --detach -q "$WORKTREE" "$SERIES"
cleanup() {
  cd "$SRC_DIR" 2>/dev/null || true
  git worktree remove --force "$WORKTREE" 2>/dev/null || true
  rm -rf "$STAGE" "$BASE_DIR" 2>/dev/null || true
}
trap cleanup EXIT

say "reading the base image's bin/ ($BASE_IMAGE)"
BASE_DIR="$(mktemp -d)"
cid="$(docker create "$BASE_IMAGE")"
docker cp -q "$cid:/usr/lib/jellyfin/bin" "$BASE_DIR/bin"
docker rm -f "$cid" >/dev/null
RUNTIME_VER="$(python3 -c '
import json,sys
fw=json.load(open(sys.argv[1]))["runtimeOptions"]["includedFrameworks"]
print({f["name"]:f["version"] for f in fw}["Microsoft.NETCore.App"])' "$BASE_DIR/bin/jellyfin.runtimeconfig.json")"
API_VER="$(python3 - "$BASE_DIR/bin/jellyfin.deps.json" <<'PY'
import json, sys
for tgt in json.load(open(sys.argv[1]))["targets"].values():
    for info in tgt.values():
        for f, m in (info.get("runtime") or {}).items():
            if f.endswith("Jellyfin.Api.dll") and (m or {}).get("assemblyVersion"):
                print(m["assemblyVersion"]); sys.exit(0)
sys.exit(1)
PY
)"
echo "  base runtime ${RUNTIME_VER}, Jellyfin.Api ${API_VER}, $(ls "$BASE_DIR/bin" | wc -l) files"

say "publishing Jellyfin.Server from ${SERIES} (${REV}), self-contained linux-x64, runtime ${RUNTIME_VER}"
# Same publish as upstream packaging, with the runtime pinned to the base image's
# (the local SDK would otherwise bundle its own, older, runtime).
STAGE="$(mktemp -d)"
cd "$WORKTREE"
"$DOTNET" publish Jellyfin.Server/Jellyfin.Server.csproj -c Release --nologo -v q \
  --self-contained --runtime linux-x64 -o "$STAGE/bin" \
  -p:DebugSymbols=false -p:DebugType=none \
  -p:RuntimeFrameworkVersion="$RUNTIME_VER" \
  -p:AssemblyVersion="$API_VER" -p:FileVersion="$API_VER"

say "gates: runtime, assembly versions, file set"
python3 - "$BASE_DIR/bin" "$STAGE/bin" <<'PY' || { echo; echo "ABORTING: published output does not match the base image's contract."; exit 1; }
import json, os, sys
base, ours = sys.argv[1], sys.argv[2]
def fw(d):
    return {f["name"]: f["version"] for f in json.load(open(f"{d}/jellyfin.runtimeconfig.json"))["runtimeOptions"]["includedFrameworks"]}
def vers(d):
    out = {}
    for tgt in json.load(open(f"{d}/jellyfin.deps.json"))["targets"].values():
        for info in tgt.values():
            for f, m in (info.get("runtime") or {}).items():
                if (m or {}).get("assemblyVersion"):
                    out.setdefault(f.split("/")[-1], m["assemblyVersion"])
    return out
bad = 0
if fw(base) != fw(ours):
    print("  runtime differs:", fw(base), "vs", fw(ours)); bad = 1
else:
    print("  runtime", fw(ours))
# Plugins (Intro Skipper) bind Jellyfin's own assemblies by version: those must match.
b, o = vers(base), vers(ours)
own = [n for n in b if n.split(".")[0] in ("Jellyfin", "MediaBrowser", "Emby")]
for n in own:
    if o.get(n) != b[n]:
        print(f"  {n}: base {b[n]} ours {o.get(n)}"); bad = 1
print(f"  {len(own)} Jellyfin assemblies, versions {'match' if not bad else 'DIFFER'}")
missing = sorted(set(os.listdir(base)) - set(os.listdir(ours)))
extra = sorted(set(os.listdir(ours)) - set(os.listdir(base)))
print(f"  files: base {len(os.listdir(base))}, ours {len(os.listdir(ours))}, missing {len(missing)}, extra {len(extra)}")
for m in missing: print("    missing", m)
for e in extra: print("    extra  ", e)
# A file the base has and we do not would silently disappear: refuse, except docs.
if [m for m in missing if not m.endswith((".xml", ".pdb", ".md", ".txt"))]:
    bad = 1
sys.exit(bad)
PY

say "building image ${OUT_IMAGE}"
cat > "$STAGE/Dockerfile" <<EOF
FROM ${BASE_IMAGE}
LABEL org.opencontainers.image.source="https://github.com/sinful1992/jellyfin-patches"
LABEL local.jellyfin.patched="true"
LABEL local.jellyfin.patch-rev="${SERIES}@${REV}"
LABEL local.jellyfin.build="full"
RUN rm -rf /usr/lib/jellyfin/bin
COPY bin/ /usr/lib/jellyfin/bin/
EOF
docker build -q -t "$OUT_IMAGE" "$STAGE"

say "smoke-testing ${OUT_IMAGE}"
"$REPO_DIR/tools/smoke-test.sh" "$OUT_IMAGE" \
  || { echo "ABORTING: the built image does not enforce the auth patch."; exit 1; }

say "done"
echo "Built ${OUT_IMAGE} from ${SERIES}@${REV} (whole Jellyfin.Server, runtime ${RUNTIME_VER})."
echo "NOT running. Test it on a config copy (task208/server/fullbuild-test.sh start ${OUT_IMAGE});"
echo "its DB migrations are one-way: back up the stopped live DB before any deploy."
