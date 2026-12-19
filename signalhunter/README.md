<p align="center">
  <img src="../docs/assets/signalhunter-logo.svg" alt="SignalHunter SDR" width="350">
</p>

<h1 align="center">SignalHunter SDR</h1>
<p align="center"><strong>V1.0.0 RC31 — Standalone Public Preview</strong></p>
<p align="center">
  <a href="../README.md">Project overview</a> ·
  <a href="https://github.com/shrek1802/SignalHunter-SDR/releases/tag/rc31-standalone-preview">Download RC31</a> ·
  <a href="../docs/rc31/INSTALL.md">Installation guide</a> ·
  <a href="../docs/rc30/SCREENSHOTS.md">Screenshots</a>
</p>

> **Important:** This directory contains historical application source, not the current RC31 standalone installer. Do not run the older `install.sh`, `update.sh` or decoder preparation scripts from this directory to install RC31. The official standalone release ZIP contains the matching RC31 application and installer source.

## Install SignalHunter RC31

SignalHunter is now installed as an application on **Raspberry Pi OS Lite 64-bit (Debian trixie)** on a Raspberry Pi 4. No custom OS image or SignalHunter drive-flashing utility is required.

Use fresh spare boot media, configure your network and Linux account in Raspberry Pi Imager, and enable SSH if you want to install remotely. Boot the Pi and connect to its terminal.

Run these commands **on the Pi**, as your own Linux user:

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

```bash
cd "$HOME/signalhunter-rc31/source" &&
bash install.sh --plan
```

Review the source and installation plan. When ready, run:

```bash
cd "$HOME/signalhunter-rc31/source" &&
sudo bash install.sh --install-test
```

The `--install-test` flag is intentional for the public preview. The installer fetches distribution dependencies, builds pinned receiver decoders and refuses an existing installation. It does not flash or replace your operating system. Do not repeat the installation over partially configured systems without diagnosing the error.

Open the address printed by the installer (for example `http://signalhunter.local:8080` when the Pi has that hostname). Create a separate SignalHunter web account immediately on your trusted local network.

## Explore the current application

- Frequency scanner, live spectrum, waterfall and signal analysis.
- Aircraft ADS-B and marine AIS radar.
- Satellite pass predictions and supported weather image reception.
- Weather balloon radar, SSTV and APRS.
- Antenna guidance, wireless sensor monitoring and locally saved observations.

[See the full feature list and screenshots in the project README.](../README.md)

One RTL-SDR supports one active receive task at a time. Reception is dependent on hardware, antenna, available decoders and signals. Public web-triggered updates are disabled during the initial preview while recovery testing continues.

## Documentation and support

- [Current installation guide](../docs/rc31/INSTALL.md)
- [RC31 release notes](../docs/rc31/RELEASE-NOTES.md)
- [Licensing and third-party notices](../LICENSING.md)
- [Security and privacy](../SECURITY.md)
- [Support](../SUPPORT.md)
- [Contributing](../CONTRIBUTING.md)

Original SignalHunter project-owned code is available under [GNU GPL v3](../LICENSE), with separate terms for third-party components and data.

Older version-specific notes are retained in [this README's Git history](https://github.com/shrek1802/SignalHunter-SDR/commits/main/signalhunter/README.md), not in the current installation instructions.

Keep the HTTP dashboard on a trusted private network; do not expose port 8080 publicly. Receive only public or authorised signals.
