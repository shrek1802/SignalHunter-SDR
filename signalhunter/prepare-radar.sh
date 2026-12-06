#!/usr/bin/env bash
set -euo pipefail
BASE="$HOME/signalhunter"; mkdir -p "$BASE/bin"
sudo apt update
sudo apt install -y libjs-leaflet git build-essential pkg-config libusb-1.0-0-dev librtlsdr-dev libncurses-dev zlib1g-dev libzstd-dev
if [ ! -x "$BASE/bin/readsb" ]; then
  build=$(mktemp -d); trap 'rm -rf "$build"' EXIT
  git clone --depth 1 --branch dev https://github.com/wiedehopf/readsb.git "$build/readsb"
  make -C "$build/readsb" -j2 RTLSDR=yes AIRCRAFT_HASH_BITS=11
  "$build/readsb/readsb" --help > "$build/help" 2>&1 || true
  grep -qi 'rtlsdr' "$build/help"
  install -m 755 "$build/readsb/readsb" "$BASE/bin/readsb"
  git -C "$build/readsb" rev-parse HEAD > "$BASE/bin/readsb.commit"
fi
