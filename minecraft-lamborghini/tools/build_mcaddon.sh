#!/usr/bin/env bash
# Package the behaviour and resource packs into a single importable .mcaddon.
#
#   ./tools/build_mcaddon.sh
#   -> dist/YellowLamborghini1998.mcaddon
#
# Double-click the result (Windows / Android / iOS) or open it with Minecraft
# to import both packs at once.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST="$ROOT/dist"
OUT="$DIST/YellowLamborghini1998.mcaddon"

python3 "$ROOT/tools/validate_addon.py"

rm -rf "$DIST"
mkdir -p "$DIST/build"
cp -r "$ROOT/addon/behavior_packs/lambo_bp" "$DIST/build/lambo_bp"
cp -r "$ROOT/addon/resource_packs/lambo_rp" "$DIST/build/lambo_rp"

( cd "$DIST/build" && zip -qr "$OUT" lambo_bp lambo_rp -x '*.DS_Store' )
rm -rf "$DIST/build"

echo "built $OUT"
unzip -l "$OUT" | tail -n 1
