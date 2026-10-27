#!/bin/sh
# Packs dist/termcraft-<target>.tar.gz (or .zip for Windows) for av: the
# termcraft binary at the top, with the licence, README.md,
# RELEASE_NOTES.md, PATCHES.md and the player guides from docs/, the same
# set upstream's own archives carry (scripts/package_release.py).
#
#   asciiverse/package.sh x86_64-unknown-linux-musl target/release
#   EXE=.exe asciiverse/package.sh x86_64-pc-windows-msvc target/x86_64-pc-windows-msvc/release
set -eu
cd "$(dirname "$0")/.."
target="$1"
bindir="$2"
EXE="${EXE:-}"
rm -rf stage
mkdir -p stage/docs/assets stage/hosting dist
cp "$bindir/termcraft$EXE" stage/
cp LICENSE README.md RELEASE_NOTES.md PATCHES.md stage/
for f in index installation gameplay multiplayer distribution hosting supported-content world-format media-credits; do
  cp "docs/$f.md" stage/docs/
done
cp docs/assets/termcraft.png stage/docs/assets/
cp hosting/server.py hosting/Containerfile stage/hosting/
if [ -n "$EXE" ]; then
  # Git Bash on Windows runners has 7-Zip rather than zip
  if command -v zip >/dev/null; then
    (cd stage && zip -qr "../dist/termcraft-$target.zip" .)
  else
    (cd stage && 7z a -tzip -bso0 "../dist/termcraft-$target.zip" .)
  fi
else
  tar -czf "dist/termcraft-$target.tar.gz" -C stage .
fi
ls dist
