# SignalHunter SDR V1.0.0 RC31 — Public Preview

A standalone receive-only radio monitoring workstation for Raspberry Pi 4.

## Changes

- Install on your own Raspberry Pi OS Lite ARM64 (trixie) rather than flashing a custom image.
- Refresh common RTL-SDR USB permission rules during installation.
- Consistent receiver controls based on Aircraft Radar, with APRS, SSTV and weather balloon controls moved to the shared toolbar position.
- Separate Lock and Sign out, with password-based unlock and ongoing server-side reception while locked.
- Confirmed host power actions through fixed service handlers.
- Application update progress, backup and recovery groundwork; public web-triggered install remains disabled.
- Existing RC30 signal analysis, maps, recording, weather, APRS, SSTV and antenna tools retained.

## Testing status

The maintainer tested installation on Pi 4 from Raspberry Pi OS Lite, repaired USB permissions, checked receiver pages start/stop, approved the control layout, rebooted in the web UI, locked an active scan and unlocked without stopping it, and completed a private RC31-to-RC32 local update with visible progress and subsequent login. The final consolidated ZIP is a preview, not a production-certified release. Public update download and power-loss recovery are unverified; no promise of reception for every signal, decoder or antenna.

## Downloads

Normal users need **only** the standalone source/installer ZIP and its SHA-256 file. Follow [the installation guide](INSTALL.md). No operating system, compiled upstream decoder, private RF history, or full private WTR snapshot is supplied.

GitHub's automatically generated source-code archives are repository snapshots, not the RC31 standalone installer. The standalone ZIP contains the corresponding SignalHunter application and installer source for this release.
