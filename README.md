<p align="center">
  <img src="docs/assets/signalhunter-logo.svg" alt="SignalHunter SDR" width="400">
</p>

<h1 align="center">SignalHunter SDR</h1>
<p align="center"><strong>Professional SDR Monitoring &amp; Signal Analysis</strong></p>
<p align="center">One receiver. A world of radio signals. Your own local monitoring workstation.</p>

<p align="center">
  <strong>V1.0.0 RC30 · Public Preview · Raspberry Pi 4 / ARM64 · Receive Only</strong>
</p>
<p align="center">
  <a href="#download-signalhunter-os">Downloads</a> ·
  <a href="docs/rc30/INSTALL.md">Installation</a> ·
  <a href="docs/rc30/RELEASE-NOTES.md">What's New</a> ·
  <a href="docs/rc30/SCREENSHOTS.md">Screenshots</a> ·
  <a href="SUPPORT.md">Support</a>
</p>

---

## Download SignalHunter OS

**V1.0.0 RC30 — Public Preview** · Raspberry Pi 4 / ARM64 · Receive only

| Download | Size | Verification |
| :--- | ---: | :--- |
| **[Download SignalHunter OS (IMG.XZ)](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-v1.0.0-RC30-arm64.img.xz)** | 1.12 GiB | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-v1.0.0-RC30-arm64.img.xz.sha256) |
| **[Download the Linux installer (DEB)](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-Installer-RC30-Linux.deb)** | 45.9 KiB | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-Installer-RC30-Linux.deb.sha256) |

The OS image is the file to flash. The Linux installer is an optional companion on a Debian/Ubuntu-compatible desktop for writing and configuring spare media. Download the matching checksums. The other release assets are source archives, build materials and licence inventories; they are **not required for normal installation**.

[Installation guide](docs/rc30/INSTALL.md) · [Release notes](https://github.com/shrek1802/SignalHunter-SDR/releases/tag/os-rc30-public-preview-bdf46b4) · [Source downloads and licensing](LICENSING.md)

> **Public preview:** tested on Raspberry Pi 4; fresh-image long-run, per-mode reception and packaged-installer physical write testing remain open. Back up your existing setup and flash spare media only.

SignalHunter SDR turns a Raspberry Pi and compatible software-defined radio into a browser-based radio monitoring and analysis station. Explore the spectrum, discover signals, receive compatible public or authorised telemetry, and view your observations on interactive maps — without needing a monitor connected to the Pi.

![Aircraft Radar showing locally received ADS-B aircraft, selectable map contacts and decoder activity](docs/assets/rc30/aircraft-radar.png)

*Genuine RC30 development capture: local ADS-B reception. The aircraft positions and activity shown are historical, not a live feed.*

## What's new in RC30?

RC30 brings together the spectrum tools and monitoring workspaces in a consistent dark interface, with much more than a conventional frequency scanner.

| Workspace | What you can do |
| :--- | :--- |
| **Frequency Scanner & Discovered Signals** | Explore frequency ranges, use scan presets, inspect discoveries, save favourites and review scan sessions. |
| **Manual Tune & Spectrum Analyzer** | See live spectrum and waterfall, tune signals, adjust gain and bandwidth, listen to supported demodulated audio and inspect measured activity. |
| **Digital Signal Lab & IQ Recordings** | Inspect signal characteristics and capture compatible IQ recordings for later analysis. |
| **Aircraft Radar (ADS-B)** | Follow locally received aircraft, altitude, heading and activity; optional online route and photo lookups. |
| **Marine Radar (AIS)** | Map received vessel positions and inspect vessel details and reception history. |
| **Satellites & Weather** | Predict orbital passes, filter and highlight tracks, calculate antenna setup, schedule supported weather captures and inspect SatDump decoder status. |
| **Weather Balloon Radar** | Survey the radiosonde band, decode supported RS41 frames and separately display online SondeHub reports, distances and flight tracks. |
| **SSTV Images** | Receive FM PD120 and Robot 36 images, save a local gallery and schedule capture for announced ISS SSTV events. |
| **APRS Radar** | Decode AFSK1200 packets, Mic-E and other supported positions, weather reports, relay paths, distances and bearings. |
| **Wireless Sensors** | Inspect compatible public or authorised sensor telemetry using available RTL_433 support. |
| **Digital Radio (DAB/DAB+)** | Discover ensembles and services and listen where compatible decoder support and reception are available. |
| **Antenna Guide & Scan Compare** | Get starting antenna dimensions and orientation guidance, compare reception with different antenna setups. |
| **Library & Receiver Tools** | Review local reception history, frequency references, personal CSV imports, diagnostics and decoder availability. |

These are software capabilities, not a promise that every signal will be available in your area or with every receiver. The Decoder & Extension Centre identifies dependencies; not every listed protocol is installed or integrated.

## A closer look

| Manual Tune | Antenna Guide & Scan Compare |
| :---: | :---: |
| [![Manual Tune workspace](docs/assets/rc30/manual-tune.png)](docs/assets/rc30/manual-tune.png) | [![Antenna calculator and comparison workspace](docs/assets/rc30/antenna-guide.png)](docs/assets/rc30/antenna-guide.png) |

| APRS Radar | SSTV Images |
| :---: | :---: |
| [![APRS Radar ready for reception](docs/assets/rc30/aprs-radar.png)](docs/assets/rc30/aprs-radar.png) | [![SSTV receiver and empty image gallery](docs/assets/rc30/sstv-images.png)](docs/assets/rc30/sstv-images.png) |

*Actual RC30 interface on the maintainer's fresh installation. These particular workspaces were captured in standby, before local reception.*

[View the full-size screenshot gallery](docs/rc30/SCREENSHOTS.md), including satellite orbital tracks.

## Get started

| What you need | Recommendation |
| :--- | :--- |
| Computer | Raspberry Pi 4 — the primary tested platform |
| OS | SignalHunter OS ARM64, based on Raspberry Pi OS Lite |
| Receiver | Compatible RTL-SDR USB dongle |
| Antenna | Suitable for the frequency and service you want to receive |
| Storage | Spare 16 GB or larger microSD or compatible USB SSD; actual candidate boot tested from USB flash media |
| Network | Trusted local Ethernet or Wi-Fi; a second device with a web browser |

1. Download the RC30 public preview image and matching checksum using the links above.
2. Verify the checksum and follow the [installation guide](docs/rc30/INSTALL.md).
3. Flash **spare** boot media. The selected drive will be erased.
4. Set up your network; SSH is optional. Create your separate SignalHunter web account at first boot.
5. Open `http://signalhunter.local:8080` on the same private network, connect the receiver and choose a workspace.

> **Preview status:** the current ARM64 candidate has built successfully, passed automated development checks and booted on the maintainer's Raspberry Pi 4 from USB after correcting a Wi-Fi network-name typo. First web login succeeded and the receiver is detected. Fresh-image long-run and per-mode reception testing remains open. The preview is available from the download links above; it is not a stable release.

## What RC30 does not do

- **Receive only:** no RF transmission, APRS beaconing, packet forwarding or automatic telemetry uploads.
- A single RTL-SDR can handle only one active receiving task at a time. Simultaneous receiver modes are not promised.
- No guaranteed reception of any particular aircraft, vessel, satellite, radiosonde or broadcast. Orbital tracks, online reports and reference data are not local RF detections.
- No claim of decoding every digital protocol, private or encrypted communications, or acting as a certified professional or safety-critical system.
- No validated Pi 5, other ARM64 boards, x86/Windows OS images or universal receiver support. Experimental LoRa extensions are not bundled.
- No browser-driven privileged package installation or automatic application upgrades on this image. RC30 is a fresh installation, **not** an update over older application ZIPs.

## Reference data and online services

The public-preview candidate includes a reduced UK reference directory (1,068 records) and 1,705 satellite transmitter reference entries. The earlier full Ofcom WTR licence-holder dataset (90,724 records) is excluded; personal CSV import remains available. References are not confirmed frequencies or live signals.

Some optional services — maps, orbital data, online balloon reports, aircraft photos and routes, and location lookup — need internet connectivity. Local reception and saved observations are separate. See [data sources](docs/rc30/DATA-SOURCES.md) and [third-party review](docs/rc30/THIRD-PARTY-REVIEW.md).

## Documentation

| Guide | Description |
| :--- | :--- |
| [Installation](docs/rc30/INSTALL.md) | Media preparation, optional SSH, first boot and Wi-Fi troubleshooting |
| [Release notes](docs/rc30/RELEASE-NOTES.md) | RC30 highlights, changes and known limitations |
| [Preview testing](docs/rc30/TESTING.md) | Feature checks, hardware evidence and diagnostics |
| [Security](SECURITY.md) | Use on a trusted LAN; do not expose the HTTP interface to the internet |
| [Licensing](LICENSING.md) | Project code licence and separate third-party terms |
| [Contributing](CONTRIBUTING.md) | Community improvements and feedback |
| [Support](SUPPORT.md) | Reporting issues without sharing private data |

Older ZIP releases have been retired from the public releases list. Historical documentation is retained in the [legacy application README](signalhunter/README.md). Do not use the legacy updater to install RC30.

## Open source & community

SignalHunter's original project-owned software is licensed under [GNU GPL v3](LICENSE) (GPL-3.0-only). The RC30 application, installer, OS build kit and collected third-party source archives are available as separate release assets. See [licensing and source availability](LICENSING.md); the private development history is separate. Software, firmware, datasets and branding have their own applicable terms; the entire OS image is not covered by a single GPL licence.

Contributions are welcome — hardware test reports, bug fixes, documentation, new decoder suggestions and improvements.

Use [GitHub Issues](https://github.com/shrek1802/SignalHunter-SDR/issues) to report bugs and share ideas. Include your version, board, receiver and a description of what happened. Please redact network details, credentials, receiver locations and private telemetry.

Raspberry Pi is a trademark of Raspberry Pi Ltd. SignalHunter is independent of and not endorsed by Raspberry Pi Ltd.

**Always receive responsibly.** Use SignalHunter only for signals you are authorised to receive. Keep the web interface on a trusted private network and do not expose port 8080 to the internet.

---

<p align="center"><strong>SignalHunter SDR</strong> · Built for radio enthusiasts, by radio enthusiasts.</p>
