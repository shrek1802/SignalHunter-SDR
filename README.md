<p align="center">
  <img src="docs/assets/signalhunter-logo.svg" alt="SignalHunter SDR" width="360">
</p>

<h1 align="center">SignalHunter SDR</h1>

<p align="center"><strong>Professional SDR Monitoring &amp; Signal Analysis</strong></p>

<p align="center">
  <a href="https://github.com/shrek1802/SignalHunter-SDR/releases">Downloads</a> ·
  <a href="docs/rc30/INSTALL.md">Installation</a> ·
  <a href="docs/rc30/RELEASE-NOTES.md">What's new</a> ·
  <a href="SUPPORT.md">Help &amp; feedback</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

---

SignalHunter SDR is a self-hosted, receive-only radio monitoring workstation. Explore the radio spectrum, track aircraft and vessels, discover broadcast stations and inspect compatible public or authorised telemetry from one local web interface.

## SignalHunter OS — V1.0.0 RC30 preview

**Status: preparing for public testing.** The RC30 ARM64 image has been built, passed automated development checks, and successfully booted from an M.2 SSD on a Raspberry Pi 4. The image is not yet a public download; additional fresh-image reception checks, distribution checks and installer readiness are in progress.

The preview will be a separate OS image, not an in-place upgrade to an older installation. When available, it will appear in [GitHub Releases](https://github.com/shrek1802/SignalHunter-SDR/releases) as a pre-release with its SHA-256 checksum.

## What you can explore

| Workspace | Features in RC30 |
| --- | --- |
| Spectrum & discovery | Frequency scanning, live spectrum and waterfall, signal history, manual tuning and waveform analysis |
| Aircraft Radar | ADS-B map, aircraft details, credited photos and reference flight routes when available |
| Marine Radar | AIS vessel map, vessel details and reception history |
| Satellites & Weather | Orbital predictions, selectable tracks, weather capture scheduling, SatDump diagnostics |
| Weather Balloon Radar | RS41 reception, local band survey, online SondeHub reports and flight tracks |
| SSTV Images | FM PD120 / Robot 36 image reception, local gallery and optional ISS pass scheduling |
| APRS Radar | AFSK1200 packet decoding, Mic-E positions, weather telemetry, station distances and bearings |
| Radio & tools | DAB/DAB+ where supported, decoder availability, antenna recommendations, frequency reference and receiver diagnostics |

These are available software capabilities, not a guarantee of reception. Some features need suitable antennas, internet data providers or separately supported decoders. A single RTL-SDR receiver can serve only one active receiver task at a time.

## Hardware

| Supported test target | Status |
| --- | --- |
| Raspberry Pi 4, 64-bit Raspberry Pi OS Lite | Primary test platform |
| RTL-SDR USB receiver | Primary receiver family |
| 16 GB or larger spare boot media | Recommended; fresh install erases the selected drive |
| M.2 SSD via a compatible USB bridge | First boot confirmed on Pi 4; other combinations remain to be tested |
| Pi 5, other ARM64 boards, x86-64 and Windows | Not qualified for the RC30 OS image |

## Getting started

1. Read the [RC30 installation guide](docs/rc30/INSTALL.md).
2. When the preview is published, download the image and matching checksum from the official Releases page.
3. Verify the download and flash **spare** media using the approved setup method.
4. Complete the web account setup on a trusted local network.
5. Connect your SDR and select the appropriate receiver mode.

Read the [testing checklist](docs/rc30/TESTING.md) before reporting a result. No GitHub account or token is needed to download public releases.

## Privacy and responsible reception

SignalHunter is designed for local, receive-only operation. Use it only for public or otherwise authorised signals. Keep port 8080 on a trusted private network; the current web interface uses HTTP. Do not forward the port to the internet. Online maps, orbital data, photos, route lookups and other reference services can require internet access. Read the [security guidance](SECURITY.md) before first boot.

## Older releases

The older application ZIP releases and their existing installation/update instructions are retained. For those versions only, extract the matching official ZIP on Raspberry Pi OS Lite, enter the `signalhunter` directory and run `bash install.sh` as a normal user (not root); use `bash update.sh` only for a documented compatible upgrade. Existing legacy in-app updates remain separate from the RC30 OS image. See [legacy application notes](signalhunter/README.md) and [V0.7.0 verification](verification-v0.7.0.md). Do not install RC30 over an older version using its ZIP updater. This public repository is the download, documentation and community contribution home. A reviewed RC30 source snapshot is planned; the private development history will remain separate.

## Open source and contributions

SignalHunter's original project-owned software code is licensed under [GNU GPL v3](LICENSE) (GPL-3.0-only). See [licensing scope and third-party notices](LICENSING.md). Third-party components, branding and reference datasets retain their separate terms. The RC30 source snapshot is being prepared and is not yet available here.

We welcome bug reports, documentation, receiver test results and improvements. Read the [contributing guide](CONTRIBUTING.md) before submitting changes.

## Feedback

Found a bug or tested a new receiver? Read [support and reporting guidance](SUPPORT.md), then use [GitHub Issues](https://github.com/shrek1802/SignalHunter-SDR/issues). Please never include passwords, receiver coordinates, unredacted screenshots or private telemetry.
