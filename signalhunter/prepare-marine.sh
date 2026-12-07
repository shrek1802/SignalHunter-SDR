#!/usr/bin/env bash
# Build as the installation user; never install a competing receiver service.
set -euo pipefail
if [ "$(id -u)" -eq 0 ]; then echo 'Run as your normal Pi user, not root.'; exit 1; fi
BASE="$HOME/signalhunter"
REV=d84764bd20d93de68d3275e4914f897adfb353cc
if [ -x "$BASE/bin/rtl_ais" ]; then echo 'AIS decoder already installed.'; exit 0; fi
sudo apt update
sudo apt install -y git build-essential pkg-config librtlsdr-dev libusb-1.0-0-dev
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
git clone https://github.com/dgiardini/rtl-ais.git "$build/rtl-ais"
git -C "$build/rtl-ais" checkout --detach "$REV"
make -C "$build/rtl-ais" -j2
mkdir -p "$BASE/bin"
install -m 755 "$build/rtl-ais/rtl_ais" "$BASE/bin/rtl_ais"
printf '%s\n' "$REV" > "$BASE/bin/rtl_ais.commit"
echo 'Dual-channel AIS decoder installed. Start it from Marine Radar in SignalHunter.'
