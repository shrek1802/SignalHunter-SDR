# RC31 public preview testing

The RC31 release targets Raspberry Pi 4 with Raspberry Pi OS Lite 64-bit (Debian trixie) and a compatible RTL-SDR. The current installation method uses the source and installation script in the [RC31 release ZIP](https://github.com/shrek1802/SignalHunter-SDR/releases/tag/rc31-standalone-preview). Follow the [installation guide](INSTALL.md).

## Maintainer test evidence

- A fresh Raspberry Pi OS Lite installation was tested during RC31 development on a Pi 4. USB permission issues were diagnosed and repaired; the installer now refreshes common RTL-SDR udev rules.
- Receiver workspaces were checked for start/stop and consistent controls.
- Web reboot and locking during an active scan were exercised on the Pi.
- A private local application update completed with progress and a fresh login.
- The consolidated release archive passed resource validation, syntax checks and 23 updater/locking tests in the development environment.

These checks do not establish a complete fresh-install, RF, power-loss, shutdown or recovery qualification for the final public package. Public web-triggered installation remains disabled pending real GitHub delivery and rollback validation.

## Community test checklist

1. Verify the release checksum and install on fresh spare Raspberry Pi OS Lite ARM64 media.
2. Open the dashboard, create the separate web account, and check receiver detection.
3. Test start and stop with a suitable antenna and authorised signals. Verify that a single dongle is released before another mode starts.
4. Check map controls, local history, and Lock while a server-side scan is running.
5. If safe for your setup, test a confirmed reboot when no reception or scheduled capture is needed.
6. Report the version, Pi model, receiver, browser, workspace and steps to reproduce any issue.

No particular signal, station, satellite or decoder result is guaranteed. Never deliberately interrupt a live software update or use this preview for safety-critical monitoring.

[Report a bug or suggest an improvement](https://github.com/shrek1802/SignalHunter-SDR/issues). Redact credentials, Wi-Fi details, receiver locations and private data. See [support](../../SUPPORT.md) and [security](../../SECURITY.md).
