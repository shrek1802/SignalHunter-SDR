# SignalHunter SDR

Self-hosted, receive-only radio discovery and ADS-B aircraft tracking for Raspberry Pi and Linux. The current target is Raspberry Pi 4 with Raspberry Pi OS Lite (64-bit) and an RTL-SDR USB receiver.

## Install

Download the latest published ZIP from [GitHub Releases](https://github.com/shrek1802/SignalHunter-SDR/releases). Extract it on your Pi, enter the `signalhunter` directory and run `bash install.sh` as your normal user (not root). The installer requests sudo for required packages and system services. Open `http://<your-pi-ip>:8080` on your trusted local network and use the credentials printed by the installer. Keep those credentials private.

For existing installations, extract the release and run `bash update.sh` instead. From version 0.5.2 onward, use **System management → Software updates** to check for and install supported public releases. No GitHub account or token is required for users. Stop active scanning, listening or radar before upgrading. The updater verifies the SHA-256 checksum, saves a local backup and checks service health; packages requiring new system dependencies or updater service changes may still require a manual upgrade. Updates are user initiated, not forced.

## Features

- Automatic RF scanning and signal discovery
- Interactive spectrum and waterfall
- Signal history and heuristic waveform classification
- Local ADS-B aircraft radar
- Dual-channel marine AIS radar and persistent vessel history
- Automatic persistent aircraft identification and credited aircraft photographs
- Browser-based control panel

## Release publishing

Stable release tags use `vX.Y.Z` and must include `SignalHunter-SDR-vX.Y.Z.zip` and `SignalHunter-SDR-vX.Y.Z.zip.sha256`. The ZIP contains the clean `signalhunter/` source directory. The app checks this public repository, not any individual user's account.

## Privacy and safety

Never publish runtime data, receiver coordinates, credentials or database backups. Keep the HTTP interface on a trusted local network; do not expose port 8080 to the public internet. Receive communications only where authorised. This is an early development project; hardware and radio reception performance vary.

See [the application notes](signalhunter/README.md) for version history and troubleshooting.

V0.7.0 adds Marine Radar and Aircraft Database. Existing in-app upgrades need the one-time `prepare-marine.sh` setup from the extracted release to enable AIS. See application notes and [verification results](verification-v0.7.0.md) before deployment.
