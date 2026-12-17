# SignalHunter OS V1.0.0 RC30 — public preview notes

**Status:** release preparation. Planned as an image-only pre-release for feedback, not the stable V1.0.0 release.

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

The release candidate passed 522 Python regression tests in the development environment, 31 RC JavaScript scripts, UI/map/preset and installer simulations, and the private GitHub development checks. The ARM64 build completed with compressed-image integrity and SHA-256 verification. A fresh M.2 installation and initial browser setup succeeded on the maintainer's Pi 4.

Earlier live APRS reception was demonstrated during development. End-to-end reception and sustained operation on the fresh image remain to be recorded for each supported mode.

## Known limitations

- Trusted-LAN HTTP; no public internet exposure. Initial setup must be completed promptly on a trusted or isolated network.
- One active task per RTL-SDR receiver. Scheduled captures may be missed when the receiver is already busy.
- Satellite pass predictions are not proof of an active transmission. ISS SSTV is event-based. Weather image reception requires an appropriate antenna and real signal lock.
- RS41 online reports and detected RF peaks are not proof of local decoding. APRS distances from reported station positions are not measured direct RF range.
- Map tiles, metadata, artwork and orbital data depend on external providers when used; may be unavailable.
- Browser-driven package installs and app upgrade service are not enabled on this image.
- Pi 5, other boards, Windows/macOS installation, additional receiver families and non-ARM64 images are not validated for this release.
- Current installer requires a lowercase Linux account name. Clearer username guidance, optional maintenance-account flow and USB link-speed warnings remain installer work.
- No certified professional, navigation, emergency or safety-critical use.

## Planned assets

- SignalHunter-OS-v1.0.0-RC30-arm64.img.xz
- SignalHunter-OS-v1.0.0-RC30-arm64.img.xz.sha256
- Installation guidance and applicable third-party notices/source availability information

Only download once the preview is officially published. Existing older ZIP releases remain separate.
