# SignalHunter OS RC30 — installation guide

> RC30 is a published public preview, not a stable release. Use the [official RC30 downloads](https://github.com/shrek1802/SignalHunter-SDR/releases/tag/os-rc30-public-preview-bdf46b4) and matching checksums. Do not substitute a private image or an unverified installer.

## Before you start

- Raspberry Pi 4 with a suitable power supply and compatible RTL-SDR USB receiver.
- Spare microSD or compatible USB SSD/M.2 boot media; 16 GB or larger recommended.
- A computer with enough free space for the compressed download and an 8 GiB expanded image.
- A trusted private network. Ethernet is useful for first boot; Wi-Fi can be configured during media setup.
- A compatible USB 3 data cable/port for faster transfers.

**Back up any existing media. Flashing permanently erases the selected device.** Keep your working installation separate until the preview has been tested.

## Verify the download

The public preview is distributed through [official GitHub Releases](https://github.com/shrek1802/SignalHunter-SDR/releases). Download the image and its matching checksum into the same directory. On Linux:

```bash
sha256sum -c SignalHunter-OS-v1.0.0-RC30-arm64.img.xz.sha256
xz -t SignalHunter-OS-v1.0.0-RC30-arm64.img.xz
```

Stop if the checksum or archive test fails. A checksum checks integrity; obtain both files from the official release.

## Flash and configure

Use the installer supplied with the public preview. Do not assume an arbitrary image writer configures the Raspberry Pi OS account and network correctly.

On a compatible Debian/Ubuntu Linux desktop, download the [RC30 installer package](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-Installer-RC30-Linux.deb) and [its checksum](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-OS-Installer-RC30-Linux.deb.sha256) into the same directory. Verify and install:

```bash
sha256sum -c SignalHunter-OS-Installer-RC30-Linux.deb.sha256
sudo apt install ./SignalHunter-OS-Installer-RC30-Linux.deb
```

Launch SignalHunter OS Installer from the applications menu. The packaged installer has been launched on the maintainer's desktop; physical write testing of the package and no-SSH acceptance testing remain open. The network-only repair correction was tested separately.

1. Import the verified RC30 image.
2. Select the spare media. Check its model, capacity and device identity carefully.
3. Enter the hostname and choose Ethernet or Wi-Fi. For Wi-Fi, select the exact network name (including capitalisation and spaces), enter its existing password and country code; do not change the router password to satisfy a Linux account password recommendation.
4. SSH is optional. In the corrected installer flow, leave it off if no Linux maintenance access is needed; only enable it and enter a lower-case Linux username and a unique password or supported key if desired. The Linux account is separate from the SignalHunter web account. The no-SSH fresh installation still requires a physical retest.
5. Review the exact target and settings, then confirm the destructive operation.
6. Allow the full write, readback, configuration verification and unmount to finish. Keep full readback enabled for preview testing.

If the write and readback are both around 30–45 MB/s, check whether the SSD adapter is connected at USB 2.0 speed. Do not unplug or change the cable during installation.

## First boot

1. Connect the configured media to the Pi and power it on. Allow first-boot setup to finish.
2. On another device on the same trusted private network, open `http://signalhunter.local:8080` (or use the hostname you selected). If name resolution fails, find its IP in the router's device list and open `http://PI-IP:8080`.
3. The branded welcome page asks you to create a web administrator account. This is separate from the Linux/SSH account. Complete it promptly on an isolated or trusted network; anyone who can reach the unconfigured welcome page may create the first account.
4. Sign in and check Receiver & Hardware. Attach a compatible receiver and antenna.
5. Start with one receiver mode at a time. Stop it before changing modes.

Keep passwords unique, preferably 12 characters or more, and never expose the unencrypted HTTP interface to the internet.

## Wi-Fi troubleshooting

If the Pi does not appear in your router's client list, first check the configured network name, country and password. A Wi-Fi name missing just one character can prevent first boot from connecting. The RC30 installer repair feature is intended to change network settings without flashing the OS again. The corrected repair mode has been tested on the maintainer's media; use the corrected installer supplied with the preview. Shut the Pi down safely before moving the media, select the correct existing SignalHunter drive, and keep existing SSH/account settings unchanged when repairing Wi-Fi alone.

If the Pi appears in the router but the browser cannot connect, verify that your device is on the same trusted LAN, not an isolated guest network. Try the Pi's router-assigned IP on port 8080. If SSH is enabled, a reflash can regenerate the server host key. Verify the new fingerprint through a trusted local console before replacing old client trust records.

## Upgrades and rollback

This is a fresh OS installation, not a legacy ZIP update. Keep the old media and backups intact. The image's in-app package installation and automatic app-update service are deliberately not enabled; version checks and appropriate offline maintenance guidance may still be available. Reflash a spare drive for future image previews unless a documented supported upgrade is released.

See [testing and limitations](TESTING.md), [security](../../SECURITY.md) and [support](../../SUPPORT.md).
