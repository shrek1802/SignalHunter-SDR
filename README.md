<p align="center">
  <img src="docs/assets/signalhunter-logo.svg" alt="SignalHunter SDR" width="400">
</p>

<h1 align="center">SignalHunter SDR</h1>
<p align="center"><strong>Professional SDR Monitoring &amp; Signal Analysis</strong></p>
<p align="center">One receiver. A world of radio signals. Your own local monitoring workstation.</p>

<p align="center">
  <strong>V1.0.0 RC31 · Public Preview · Raspberry Pi 4 / ARM64 · Receive Only</strong>
</p>
<p align="center">
  <a href="#get-started--rc31-public-preview">Downloads</a> ·
  <a href="docs/rc31/INSTALL.md">Installation</a> ·
  <a href="docs/rc31/RELEASE-NOTES.md">What's New</a> ·
  <a href="docs/rc30/SCREENSHOTS.md">Screenshots</a> ·
  <a href="SUPPORT.md">Support</a>
</p>

---

SignalHunter SDR turns a Raspberry Pi and compatible software-defined radio into a browser-based radio monitoring and analysis station. Explore the spectrum, discover signals, receive compatible public or authorised telemetry, and view your observations on interactive maps — without needing a monitor connected to the Pi.

## Get started — RC31 Public Preview

**New: no custom OS image required.** Install on a fresh Raspberry Pi OS Lite 64-bit (Debian trixie) installation on a Raspberry Pi 4.

| Download | Purpose |
| :--- | :--- |
| [SignalHunter SDR RC31 — standalone installer & source ZIP](https://github.com/shrek1802/SignalHunter-SDR/releases/download/rc31-standalone-preview/SignalHunter-SDR-v1.0.0-RC31-Standalone.zip) | The application and installer; start here |
| [SHA-256 checksum](https://github.com/shrek1802/SignalHunter-SDR/releases/download/rc31-standalone-preview/SignalHunter-SDR-v1.0.0-RC31-Standalone.zip.sha256) | Verify your download |

[**Read the step-by-step installation guide**](docs/rc31/INSTALL.md) before running the installer. Use spare media, a compatible RTL-SDR dongle, appropriate antennas and a trusted LAN. Your Linux account is configured in Raspberry Pi Imager; SignalHunter asks for its own web account on first access.

### Quick install via SSH (curl)

Before installing, set up a **fresh Raspberry Pi OS Lite (64-bit, Debian trixie)** on a Raspberry Pi 4 using Raspberry Pi Imager. Enable SSH if you plan to connect remotely. Boot the Pi, connect over SSH or use its local terminal, and run the following commands as your own Linux user.

**1. Download, verify and extract**

```bash
sudo apt-get update &&
sudo apt-get install -y curl unzip &&
mkdir "$HOME/signalhunter-rc31" &&
cd "$HOME/signalhunter-rc31" &&
curl -fL --retry 3 -O https://github.com/shrek1802/SignalHunter-SDR/releases/download/rc31-standalone-preview/SignalHunter-SDR-v1.0.0-RC31-Standalone.zip &&
curl -fL --retry 3 -O https://github.com/shrek1802/SignalHunter-SDR/releases/download/rc31-standalone-preview/SignalHunter-SDR-v1.0.0-RC31-Standalone.zip.sha256 &&
sha256sum -c SignalHunter-SDR-v1.0.0-RC31-Standalone.zip.sha256 &&
unzip -q SignalHunter-SDR-v1.0.0-RC31-Standalone.zip -d source
```

The download must report `OK` before you continue. The folder must not already exist; use a fresh folder if you have previously downloaded the files. SHA-256 checks download integrity, not an independent publisher signature.

**2. Review and install**

```bash
cd "$HOME/signalhunter-rc31/source" &&
bash install.sh --plan
```

Review the source and installation plan. When ready, run:

```bash
cd "$HOME/signalhunter-rc31/source" &&
sudo bash install.sh --install-test
```

The `--install-test` flag is intentional for this public preview. The installer downloads dependencies and builds pinned upstream decoders; no custom OS image or disk flashing is needed. Allow time for the build. It refuses an existing SignalHunter installation; do not rerun over a partial installation without diagnosis.

**3. Open the dashboard**

Visit `http://<your-pi-hostname>.local:8080` or `http://<your-pi-ip>:8080` in a browser on the same trusted LAN. Use the address printed by the installer. Create your separate SignalHunter web account immediately. SSH uses your Raspberry Pi OS account; the web dashboard does not use that password. If the SDR is busy after installing, reboot once and retry.

### New in RC31

- Standalone installation with fixed common RTL-SDR permissions.
- Uniform start/stop controls across receiver workspaces.
- Lock and sign out are separate; server-side tasks can continue while locked.
- Confirmed host power controls and new update progress interface.

**Preview limitations:** public web-triggered installation is deliberately disabled while recovery and real GitHub update delivery are being validated. The maintainer tested the earlier standalone install, the receiver controls, reboot, lock during an active scan, and a private local updater rehearsal on a Pi 4. This is not a fully validated production release.

![Aircraft Radar showing locally received ADS-B aircraft, selectable map contacts and decoder activity](docs/assets/rc30/aircraft-radar.png)

*Genuine RC30 development capture: local ADS-B reception. The aircraft positions and activity shown are historical, not a live feed.*

## Explore the workspaces

SignalHunter brings together the spectrum tools and monitoring workspaces in a consistent dark interface, with much more than a conventional frequency scanner.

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

## What SignalHunter does not do

- Receive only: no RF transmission, APRS beaconing or automatic telemetry uploads.
- One receiver, one active receive task at a time.
- No guaranteed reception or decoder support for every protocol, device or signal.
- Online map reports and orbital predictions are separate from local RF reception.
- No validated Pi 5, other ARM64 boards, x86 or Windows installation.
- No in-place upgrade from an older SignalHunter installation or browser-driven APT upgrade.

## Reference data and online services

The public-preview candidate includes a reduced UK reference directory (1,068 records) and 1,705 satellite transmitter reference entries. The earlier full Ofcom WTR licence-holder dataset (90,724 records) is excluded; personal CSV import remains available. References are not confirmed frequencies or live signals.

Some optional services — maps, orbital data, online balloon reports, aircraft photos and routes, and location lookup — need internet connectivity. Local reception and saved observations are separate. See [data sources](docs/rc30/DATA-SOURCES.md) and [third-party review](docs/rc30/THIRD-PARTY-REVIEW.md).

## Documentation

| Guide | Description |
| :--- | :--- |
| [Installation](docs/rc31/INSTALL.md) | Prepare Raspberry Pi OS Lite, verify and install |
| [Release notes](docs/rc31/RELEASE-NOTES.md) | RC31 highlights, changes and known limitations |
| [RC30 historical testing](docs/rc30/TESTING.md) | Feature checks, hardware evidence and diagnostics |
| [Security](SECURITY.md) | Use on a trusted LAN; do not expose the HTTP interface to the internet |
| [Licensing](LICENSING.md) | Project code licence and separate third-party terms |
| [Contributing](CONTRIBUTING.md) | Community improvements and feedback |
| [Support](SUPPORT.md) | Reporting issues without sharing private data |

The existing RC30 screenshots show genuine earlier development captures. Current RC31 controls may differ slightly. The RC31 release ZIP is the reviewed standalone source snapshot; the older repository tree and automatic GitHub source archives are not the current installer.

## Open source & community

SignalHunter's original project-owned software is licensed under [GNU GPL v3](LICENSE) (GPL-3.0-only). The RC31 standalone ZIP contains the current application and installer source. Third-party resources keep their own licences and terms. The private development history remains separate. No custom OS image or compiled upstream decoder is distributed in this release.

Contributions are welcome — hardware test reports, bug fixes, documentation, new decoder suggestions and improvements.

Use [GitHub Issues](https://github.com/shrek1802/SignalHunter-SDR/issues) to report bugs and share ideas. Include your version, board, receiver and a description of what happened. Please redact network details, credentials, receiver locations and private telemetry.

Raspberry Pi is a trademark of Raspberry Pi Ltd. SignalHunter is independent of and not endorsed by Raspberry Pi Ltd.

**Always receive responsibly.** Use SignalHunter only for signals you are authorised to receive. Keep the web interface on a trusted private network and do not expose port 8080 to the internet.

---

<p align="center"><strong>SignalHunter SDR</strong> · Built for radio enthusiasts, by radio enthusiasts.</p>
