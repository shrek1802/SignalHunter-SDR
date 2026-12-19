# Install SignalHunter SDR 1.0.0 RC31

**Public preview — Raspberry Pi 4, Raspberry Pi OS Lite 64-bit (Debian trixie).**
This is an application installer, not an OS image or an upgrade to previous SignalHunter installations.

## 1. Prepare the Pi

Use spare media and Raspberry Pi Imager to install Raspberry Pi OS Lite (64-bit), based on Debian trixie. Do not overwrite an existing installation containing observations you want to keep. In Imager, configure your own Linux username, strong password, network and SSH if using remote installation. Boot and connect to that Pi using SSH or a local terminal. The SignalHunter web account is created separately after installation.

## 2. Download, verify and install using curl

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

The last command installs SignalHunter, distribution packages, and builds pinned upstream receiver decoders. The historic flag `--install-test` is intentional for this preview. Allow time for downloads and builds. A failed step stops installation; do not rerun over a partial install without diagnosis. It does not flash disks, replace Raspberry Pi OS, change SSH/Wi-Fi, or perform a full OS upgrade. It refuses an existing SignalHunter service/account.

## 3. Open the dashboard

Use the address printed by the installer, typically `http://signalhunter.local:8080` if your hostname is signalhunter; otherwise use your Pi's hostname or LAN IP, followed by port 8080. Create the first web account immediately on a trusted private LAN. Do not expose this HTTP service to the internet. If a DVB driver has claimed the SDR, reboot the Pi once and retry.

Choose Aircraft Radar or APRS as a first reception test, with an appropriate antenna and authorised reception. A connected receiver is not proof that signals are present.

## 4. Lock, power and updates

Lock protects the web workspace while server-side tasks continue. Unlock with the web account password. Sign out is separate. Scheduled reception is subject to receiver availability; reboot or shutdown interrupts reception. The updater page is present, but web-triggered installation is intentionally disabled in this public preview. Do not enable the private test channel on a production installation.

## Troubleshooting

- No dashboard: check your Pi's IP in the router; use the IP with port 8080.
- Receiver unavailable: check `lsusb` and `sudo journalctl -u signalhunter.service -n 80 --no-pager`.
- Installation error: retain the relevant terminal output, redact personal details and open an issue.
- Do not use the older RC30 image installer or legacy update scripts inside the application source for this preview.
