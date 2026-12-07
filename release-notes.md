## V0.7.0 — Marine radar and aircraft database

- Marine Radar (AIS) in the main navigation: simultaneous 161.975 / 162.025 MHz reception, live vessel map, MMSI/name/type/speed/heading/course/destination/range inspector, persistent SQLite vessel summaries and position samples, per-channel report counts and reception diagnostics.
- Aircraft Database in the main navigation: automatic identification of locally received aircraft, persistent searchable records, manual refresh, scheduled retries and migration of existing aircraft history.
- Improved Planespotters large-thumbnail and registration fallback. Wikimedia Commons exact-registration then aircraft-type fallback. Photographs clearly label airframe versus type matches and retain photographer, source and licence. Only explicitly supported freely licensed Commons JPEG thumbnails are cached locally; Planespotters images remain credited, linked remote thumbnails.
- Explicit receiver stop before switching, shared process lease across scanning, audio, analysis, aircraft radar, AIS and reconnect. Decoder children retain the lease if the server exits. Existing reboot, reconnect, schedules and checksum-verified update workflow remain available.

### Installation and limitations

Fresh/manual installs build the pinned rtl-ais decoder as the normal installation user. Existing in-app updates preserve all current dependencies and data. To enable AIS after an in-app update, download/extract the V0.7.0 release and run `bash signalhunter/prepare-marine.sh` on the Pi once. The updater deliberately does not execute privileged dependency installation. Receiver position is shared with Aircraft radar. A suitable VHF marine antenna and nearby AIS traffic are required.

Supported vessel report types: 1/2/3, 5, 18/19, 24 and 27. Unsupported messages are not counted as vessel reports. Positions expire from the live map after three minutes and contacts after ten minutes. Saved history is limited to the latest 500 summaries in the UI; SQLite retains summaries and sampled positions. This is a hobby receiver, not navigational equipment. Decoder liveness and message counters do not prove continuous samples or RF performance.

Online identity and photo providers require internet and may lack an aircraft or fail/rate-limit requests. Identifiers, callsigns and registration/type queries are sent automatically, without receiver coordinates or tracks. Reference identity and provider photo matches can be wrong; aircraft-type images are explicitly examples. Retries back off from one minute up to one day. Successful exact-photo lookups refresh weekly. Cache retains up to 500 JPEGs (3 MiB each maximum); credits/licence sidecars accompany them. Arbitrary licences are not assumed to permit caching.

### Verification before publication

93 Python tests, automated DOM/Leaflet interface tests, real Chrome desktop/mobile checks and live public photo-provider/cache checks passed. Browser checks used synthetic receiver data. All encountered failures were corrected; see `verification-v0.7.0.md`. Actual RTL-SDR reception, Raspberry Pi decoder compilation, reboot and USB recovery require physical hardware validation. This release is not hardware-verified.
