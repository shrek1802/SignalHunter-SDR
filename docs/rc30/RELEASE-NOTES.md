# SignalHunter OS V1.0.0 RC30 — public preview notes

**Status:** published public preview for feedback; not the stable V1.0.0 release. Third-party distribution review limitations are documented in [LICENSING.md](../../LICENSING.md).

## Highlights

- Unified dark navy/turquoise interface with more compact header and radar layouts.
- DAB channel cards and clearer location selection.
- Decoder compatibility and availability review: no new online privileged package installer is enabled.
- Aircraft photo lookup prioritisation, credited linked images and available origin/destination route details.
- Marine Radar layout improvements.
- Satellite map filtering and selected-track highlighting, shared receiver location, V-dipole guidance, pass readiness and real decoder signal/lock indicators.
- RS41 Weather Balloon Radar with separate online SondeHub reports and local decoded telemetry, band-survey candidates and confirmed local lock.
- SSTV receiver for FM PD120 and Robot 36, local image gallery and optional ISS pass/event scheduling.
- APRS AFSK1200 reception, including Mic-E, position and weather handling, geographic station distance/bearing and relay-path indicators.
- Added image dependencies and pinned native decoder builds for reception modes; expanded application and installer regression fixtures.

## Validation completed

The published candidate (build commit `bdf46b44bce10ae7066f1397335f212fc9245906`) completed automated development checks and an ARM64 image build. The owner verified the image SHA-256 and XZ archive integrity, then booted it from spare USB media on a Raspberry Pi 4 after correcting a Wi-Fi SSID typo. Browser account creation, sign-in and RTL-SDR detection were observed. The SSH server responded; successful credential-based shell login has not yet been recorded. An earlier private RC30 image booted from M.2 SSD.

Earlier live ADS-B and APRS reception was demonstrated during development. Current fresh-image per-mode reception, reboot persistence, sustained operation and the no-SSH installer path remain to be recorded. Automated checks do not replace these tests. The installer network-only repair correction was tested separately; it does not alter the built OS image.

## Known limitations

- Trusted-LAN HTTP; no public internet exposure. Initial setup must be completed promptly on a trusted or isolated network.
- One active task per RTL-SDR receiver. Scheduled captures may be missed when the receiver is already busy.
- Satellite pass predictions are not proof of an active transmission. ISS SSTV is event-based. Weather image reception requires an appropriate antenna and real signal lock.
- RS41 online reports and detected RF peaks are not proof of local decoding. APRS distances from reported station positions are not measured direct RF range.
- Map tiles, metadata, artwork and orbital data depend on external providers when used; may be unavailable.
- Browser-driven package installs and app upgrade service are not enabled on this image.
- Pi 5, other boards, Windows/macOS installation, additional receiver families and non-ARM64 images are not validated for this release.
- In the corrected installer flow, the Linux account is requested for optional SSH, not for ordinary web-only operation. The packaged installer launches successfully on the maintainer's Linux desktop; physical write and no-SSH acceptance testing of this package remain open.
- The public-preview UK reference directory excludes the original full WTR licence-holder dataset. Personal imports remain available.
- No certified professional, navigation, emergency or safety-critical use.

## Downloads

| Download | Size | Verification |
| :--- | ---: | :--- |
| **[Download SignalHunter OS (IMG.XZ)](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-v1.0.0-RC30-arm64.img.xz)** | 1.12 GiB | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-v1.0.0-RC30-arm64.img.xz.sha256) |
| **[Download the Linux installer (DEB)](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-Installer-RC30-Linux.deb)** | 45.9 KiB | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-Installer-RC30-Linux.deb.sha256) |

The OS image is the file to flash. The Linux installer is an optional companion on a Debian/Ubuntu-compatible desktop for writing and configuring spare media. Download the matching checksums. The other release assets are source archives, build materials and licence inventories; they are **not required for normal installation**.

[Full release assets](https://github.com/shrek1802/SignalHunter-SDR/releases/tag/os-rc30-public-preview-bdf46b4) · [Installation guide](INSTALL.md) · [Source downloads and licensing](../../LICENSING.md)
