# V0.7.0 pre-publication verification

Baseline: GitHub V0.6.5, commit `05d179cb7704c3c0848e9ea0204bbde514c6674a`. The initial clean local checkout was V0.5.2; it was fast-forwarded to V0.6.5 before implementation. Repository source, installer/update scripts, tests, web interface, version history and release workflow were inspected.

## Passing checks

- V0.6.5 baseline: 74 Python tests passed with isolated temporary data.
- V0.7.0: 93 Python tests passed, including existing tests and new AIS, aircraft database, HTTP API, UDP reception, process ownership and updater package validation tests.
- Real local UDP plus a fixture decoder process verifies AIS receipt, both frequency arguments, process exit before receiver release, saved vessel reports, scan exclusion and shared-location guards.
- All receiver-launch paths use a per-user, device-0 Linux file lease. Tests cover contention across different data directories, failed spawn recovery and a child retaining ownership after its parent's descriptor closes.
- `npm test`: actual HTML and application scripts executed with jsdom and the real Leaflet 1.9.4 library. Navigation, live vessel markers, inspector values, saved history, start/stop controls, tile disable/reload, photo type labels/credits/licence, manual refresh, aircraft inspector and existing system controls pass.
- Existing map lifecycle test passes. All four application JavaScript files pass `node --check`; installer/updater shell scripts pass `bash -n`. Python modules compile; `git diff --check` passes.
- Live public sample `40621d`: adsbdb identity and Planespotters photograph returned successfully.
- Live Wikimedia type query selected **Saudia Boeing 777-368ER**, credited to **Meshari Alawfi**, CC BY 4.0; the unmodified 38,806-byte JPEG thumbnail was successfully cached in a temporary directory with attribution metadata. It is labelled an aircraft-type example, not the sample airframe.
- Locally generated tracked-source release ZIP (162,539 bytes) passes both the unchanged V0.6.5 update engine and the V0.7.0 package validator. No runtime database, credentials, image cache or node_modules are included.
- Existing GitHub release workflow retained: tests precede tracked-source ZIP and SHA-256 packaging and publication. CI also runs the new interface tests. Version is V0.7.0 in release-version, server API, updater, update health check and interface.

GitHub verification-only run [47808646238](https://github.com/shrek1802/SignalHunter-SDR/actions/runs/47808646238) passed tests and packaging; publication was explicitly disabled.

## Failures encountered and resolved

1. The first baseline test command produced three import errors because server imports attempted to write under the sandbox-protected home directory. Rerunning with temporary `SIGNALHUNTER_DATA` passed all 74 baseline tests.
2. Early new-test runs from the repository root produced five module-import errors; a separate invocation used a nonexistent root `tests` directory. Corrected working directories and explicit new-test import paths resolved these invocation errors.
3. AIS lifecycle tests initially failed because the restricted sandbox refused local socket creation and the decoder worker immediately returned to idle. The full suite and integration tests passed with local sockets permitted.
4. The aircraft-history migration test exposed a missing SQLite commit in the new migration. Added the commit; migration and restart persistence now pass.
5. Reusing a populated test data directory caused two existing discovery/smart-scan assertions to fail (four signals rather than three, and a previously suppressed candidate). The suite now allocates fresh temporary data before server import, preventing reuse or access to installation data; both tests pass.
6. The original map lifecycle test failed once when invoked from the repository root because it opened `web/radar.js` relative to the working directory. It now resolves the script from its own file location and passes from either directory.
7. The first live Commons fallback returned no image because Wikimedia now also uses `thumb.wikimedia.org`. Added that specific trusted host and a regression fixture; live selection and download now pass.
8. Initial HTTP test error responses emitted resource-cleanup warnings; response objects are now explicitly closed.
9. Real-browser desktop inspection found the marine map assigned to a narrow column by inherited radar CSS. Corrected the marine column widths and responsive breakpoint, rechecked screenshots at desktop and phone widths, and added an interface CSS regression assertion.

No outstanding automated test failures at the final recorded run. Development dependency installation reports the upstream `whatwg-encoding` deprecation notice; it is test-only and not used by the installed Python application.

## Outstanding acceptance checks and limitations

- **Real Chrome verification completed after browser pairing.** Checked Marine Radar at desktop and phone widths, actual OpenStreetMap tiles, synthetic AIS marker/inspector/history and start/stop, Aircraft Database photo rendering/credits/licence/type label and manual refresh, existing aircraft map and system management controls. Browser QA used an isolated localhost fixture with synthetic receiver data; it did not claim hardware reception. The desktop check caught inherited grid placement that made the marine map narrow; column sizing was corrected and desktop/mobile screenshots rechecked. Added a CSS regression assertion to the interface suite.
- **No RTL-SDR or Raspberry Pi hardware is attached to this workspace.** Actual RF AIS/ADS-B decoding, simultaneous AIS channel reception, marine antenna performance, frequency correction, USB unplug/replug, physical reconnect, reboot and systemd permissions remain unverified here. Existing power/recovery logic is regression-tested, with AIS added to stop/reconnect contexts.
- The pinned rtl-ais build script follows upstream's Makefile and prerequisites, but compilation on Raspberry Pi OS and hardware reception must be validated on the Pi. Gain and integer PPM correction can be set before starting AIS.
- Existing in-app updates cannot install privileged system dependencies. Download/extract the release and run `bash signalhunter/prepare-marine.sh` once to enable AIS. Existing scanning and aircraft functions remain available without the AIS decoder. Manual install/update scripts build it before replacing the running app.
- Provider results can be incomplete, stale or wrong. Exact labels mean provider identifier matching; Commons type matches are examples. Online provider queries are automatic and disclosed in the interface. No receiver coordinates or track feeds are uploaded.
- Only explicit supported free licences enable the bounded local JPEG cache. Planespotters thumbnails are credited remote links. Cache eviction can temporarily leave an old record's image unavailable until lookup refresh; identity/history are retained.
- Marine diagnostics expose decoder liveness, supported report counts, channel counts, malformed sentences and last reception time. They do not claim RF strength or sample counts. AIS types outside 1/2/3/5/18/19/24/27 are ignored. This receiver is not navigational equipment.

The requested real-browser check is complete. Physical hardware limitations remain disclosed in release notes; this release is not hardware-verified.
