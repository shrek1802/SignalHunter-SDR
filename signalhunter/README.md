# V0.3.0 — Intelligent discovery

Smart mode covers 24–1750 MHz in sequential sections of at most 40 MHz, split at FM band edges. It rechecks up to two candidates per section with narrower FFT bins, prioritising new signals and revisiting after two minutes. Checks measure RF power only, not modulation or transmitter identity. Ignore/restore suppresses future matching observations without erasing past data. History Review shows per-session aggregates and positive rechecks. Standard scans and public FM listening remain available. One receiver cannot scan and listen simultaneously; the waterfall resets between different band ranges. Short bursts may be missed. No ADS-B decoding in this release.

# SignalHunter SDR 0.2.2

First hardware-test build for Raspberry Pi OS Lite 64-bit, Pi 4 and a Nooelec RTL-SDR. Run `bash install.sh` as your normal Pi user. The installer adds ffmpeg and rtl-sdr, copies the app into `~/signalhunter/app`, creates a password, and enables a systemd service. The existing `~/signalhunter/scans` folder is untouched. Data lives in `~/signalhunter/data`. Web credentials are printed in the terminal; keep them private. The server uses HTTP Basic authentication on a trusted LAN only, not encrypted transport. Never expose port 8080 publicly.

Start with 88–108 MHz, 29.7 dB gain, 6 dB threshold, 5-second interval and 1 minute duration. Scan and listening are mutually exclusive. Stop the scan before starting FM audio; stop audio before restarting scanning. The dashboard spectrum is updated by completed sweeps, not continuous IQ. Waterfall is a browser-session visualization. Candidate detection uses a local baseline and approximate frequency/bandwidth; it is not verified identification. Session comparison is via history, not a dedicated antenna scoring screen. V0.1 does not implement automatic retune/dwell, full-range multi-band queues, HF direct sampling, audio recording, automatic scan restart or modulation classification. Only public FM audio is enabled. Signal power scans do not decode communications. Historical observation data remains on disk. Current UI lists up to 1,000 signals and 100 sessions. Use suitable storage management for indefinite scans.

Commands: `sudo systemctl status signalhunter`, `sudo journalctl -u signalhunter -n 80 --no-pager`, `sudo systemctl restart signalhunter`. Receiver errors are in `~/signalhunter/data/receiver.log`. No hardware testing is possible outside the Pi.

## V0.2.0 upgrade
On an existing V0.1.0 installation run `bash update.sh` as the Pi user. Stop any scan/audio beforehand; the service restarts. The updater makes a private dated copy of the app, credentials and SQLite database under `~/signalhunter/backups` and checks the new API version. Existing database and config stay in place. In case of installation error the previous app is restored. To manually roll back, stop the service, copy the chosen backup's `app/` contents into `~/signalhunter/app/`, and start the service. Do not restore the database unless needed (doing so discards later data).

V0.2 adds a responsive wider spectrum workspace, hover inspection, peak selection, zoom/pan, peak labels, latest-sweep candidate list, sortable signal table with first/last seen and strength bars, UK timestamps, scan presets and explicit audio stop. Double-click a peak or select Tune FM to start public FM audio; an active scan is stopped only with confirmation. Audio can require a second click if the browser blocks autoplay. Other frequencies are power-only. The spectrum shows completed sweeps, not continuous IQ. Waterfall history lasts for the current browser session. No automatic station-name matching, ignore list, auto-lock/revisit, or full-band queue yet.

## V0.2.1
Compact dashboard with quick scan presets, duration and start/stop, frequency inspector and expandable spectrum. Existing database and credentials retained. Quick scans use configured gain, bin width, interval and threshold. ADS-B and intelligent full-range scanning are not included in this layout release.

## V0.2.2
Top-left hamburger navigation drawer, with all six existing pages, current-page highlighting, keyboard focus, Escape and outside-click dismissal. Existing dashboard and scanner functionality unchanged. Future modules will be added when implemented.

## V0.4.0 — Aircraft radar

Use the hamburger menu → Aircraft radar. Stop the active discovery scan or FM audio first; one USB receiver cannot do both. Start radar, which will continue when the browser closes. Stop radar to release the receiver. The aircraft list includes recent contacts with and without positions. The map only plots valid positions; tracks are held for the live session (up to 120 position samples per currently visible aircraft). SQLite stores one summary per ICAO address, not complete historical routes. Optional receiver coordinates are stored locally and enable range calculations. Map tiles are requested directly from OpenStreetMap by the browser, and may be disabled. No aircraft data is fed to external services. Callsigns are broadcast identifiers; airline, registration and aircraft model are not guaranteed (no aircraft metadata database bundled).

The installer builds readsb with RTL-SDR support from upstream's dev branch (records the fetched commit in `~/signalhunter/bin/readsb.commit`), because Debian Trixie's packaged binary may lack RTL-SDR support. The build runs as your ordinary user, does not install a competing system service, and occurs before the existing service is stopped during upgrade. It requires internet access and build dependencies. Leaflet comes from Debian's `libjs-leaflet` package. The decoder binary is installed into `~/signalhunter/bin/readsb` and reused on subsequent installs. To diagnose a failed radar start: `tail -n 60 ~/signalhunter/data/radar.log`. Scan and audio support remain unchanged. Test locally with `python3 -m unittest discover -s tests -v`.

## V0.4.1 — Receiver postcode
Stop radar, enter a full UK postcode and click Find & save location. This sends the postcode to the free Postcodes.io lookup service and saves the resulting approximate coordinates and postcode locally. The map centres at zoom 8 on the receiver; use +/−, mouse wheel or Fit aircraft to explore. Manual coordinates remain available. Restart radar after changing location so readsb uses the new coordinates. No automatic lookup occurs on refresh.

## V0.4.2 — Aircraft map rendering fix
Scope opaque canvas styling to the spectrum and waterfall, use Leaflet SVG overlays, clip the map to its panel and refresh map dimensions on resize/recentering. Existing location and data are retained.

## V0.4.3 — Basemap recovery and diagnostics
Initialise the tile layer after resolving the saved receiver position, recreate it when centring, disable tile fade transitions, and show tile errors instead of a silent blank map. Use Reload map or the direct tile test link if downloads fail. Default receiver-centred zoom is now 7, matching the original working overview. No new map provider or API key is used.

## V0.4.4 — Map lifecycle fix
Keep a single Leaflet tile layer; do not clear internal event listeners before removing it. Recenter via setView and reload via redraw. The receiver marker is a small DOM icon. Non-FM selections explicitly show audio unavailable; no changes to supported audio bands.

## V0.5.0 — Signal details
Double-click a peak or saved signal, or use Details, to inspect exact-frequency observations, relative power, estimated bandwidth, detection times and targeted checks. The chart is saved observations, not a continuously sampled transmission. Audio modes include WFM on public FM and NFM/AM/USB/LSB on selected UK amateur bands for permitted reception. No general private communication decoding. Radar implementation unchanged from V0.4.4.

## V0.5.1 — waveform recognition
Manual analysis from Signal Details takes a bounded one-second RTL-SDR I/Q capture, stores derived metrics only, and releases the dongle. Optional smart scan auto-analysis runs after positive rechecks, at most once per frequency per ten minutes within the session. The signal list displays the last saved classification. Classification is heuristic, not a decoded signal identity: FM-band audio is only a candidate, bursts can be data or switched voice, and ambiguous/weak signals remain unknown. No raw I/Q retained. NumPy is installed by the updater. Existing audio and radar behavior is unchanged.

## V0.5.2 — Public release updater
Every installation uses the same public GitHub release feed at https://github.com/shrek1802/SignalHunter-SDR/releases. No GitHub account, token, fixed hostname, IP address or personal receiver data is required. On a fresh Raspberry Pi OS Lite (64-bit) install, download the release ZIP and extract it, then run `bash install.sh` from its `signalhunter` directory as your regular user. The installer requires sudo for system packages and services. For an existing installation use `bash update.sh` once to enable the updater.

Open System management > Software updates, check for updates, read the release notes and explicitly choose to install. Stop scanning/listening/radar first. The updater downloads only stable releases with a matching ZIP and SHA256 asset, validates archive paths and version, saves a local backup, restarts the service and checks the reported version. On an installation error it attempts to restore the previous application and database. Checksums detect corruption; they do not independently authenticate a compromised GitHub account. Only install releases from the official repository. Never expose this HTTP management interface to the public internet. No automatic forced installs. The updater worker is kept stable separately from the application; releases that need new system packages or changes to the update service may require a manual upgrade.

Release assets must be named `SignalHunter-SDR-vX.Y.Z.zip` and `SignalHunter-SDR-vX.Y.Z.zip.sha256`, with tag `vX.Y.Z`. The ZIP must contain the clean `signalhunter/` source directory and must never include runtime data or credentials.

## V0.5.3

Signal type filters and markers, periodic GitHub update indicator, and antenna comparison of finished scan sessions. Classification is heuristic, and comparison uses average relative SNR of shared detected frequencies, not calibrated gain. No additional dependencies.

## V0.5.4

Manual signal analysis automatically tests 29.7, 14.4, 38.6 and 49.6 dB, selects the best unclipped capture, and saves the selected gain and trial measurements with the waveform result. Signal changes between captures and unobserved RF overload can affect estimates. Smart scans still use the configured gain.

V0.5.4: Live detail spectrum and waterfall, simultaneous in-window audio on supported bands, automatic four-step manual gain optimisation. Live view releases the receiver on close or after 12 seconds without polling. Audio uses experimental browser PCM streaming; no recordings or raw I/Q are saved.

## V0.5.5

CB UK/CEPT 80 channel presets and manual channel picker. Use narrow FM for UK channels; CEPT also supports AM/SSB. Reception is receive-only and subject to permission. The 1 kHz sweep assigns candidate peaks near known channel centres, not confirmed conversations. Manual gain analysis tests six gains starting at 0.9 dB (0 is automatic in rtl_sdr), with a lower-range external LNA option saved per browser. If all captures clip, the least clipped is selected and labelled unreliable. Live clipping is displayed and gain can be selected before starting the live receiver. Real RF and browser validation is required.

## V0.5.6

Aircraft radar reception monitor: recent aircraft RSSI, decoder mean/peak power and optional noise, candidate preambles, valid messages, processed samples or blocks, losses, reported gain and strong-message percentage. The statistics refresh at the decoder's own cadence. Missing values remain unavailable, not zero; candidate preambles are not proof of valid aircraft. Lower manual gain options are available before starting radar. No additional dependencies.

## V0.5.7

Aircraft inspector on the left, optional on-demand aircraft and callsign metadata from adsbdb and credited linked Planespotters thumbnails, local altitude/speed history, selected trail highlight and follow controls. History refreshes every five seconds while the radar page is open. Routes are reference lookups rather than live schedules. Online lookup sends only selected aircraft identifiers; no receiver coordinates, tracking feed or third-party database are uploaded. Local trails remain session-only, and saved history remains aircraft summaries. No additional dependencies.

## V0.5.8

Curated UK frequency service hints (not a complete UKFAT or licence database), expected modulation and analysis bandwidth. Persistent smart-analysis queue with bounded retries and cooldown; optional adaptive gain and LNA profile, conservative overload handling, lower gain on affected sweep bands. Saved per-frequency manual gain and permitted demodulation mode. The queue stores waveform metrics only, not audio or messages. Existing audio permissions and single-receiver ownership remain unchanged. Source reference: https://www.ofcom.org.uk/spectrum/frequencies/uk-fat .

## V0.5.9

Categorised database with server-side group counts and 500-row pages, favourites, overload view, lifecycle, 7-day UTC observation heatmap, and classification change history. Smart strategies (automatic, discovery, investigation, monitor), optional continuous scan restart recovery, two bounded sweep retries, non-destructive SQLite optimisation and bounded receiver log rotation. Live relative signal estimate, selectable squelch and mobile focus view. Optional redsea RDS support requires a separately installed `redsea` executable (see https://github.com/windytan/redsea). It uses bounded public FM captures; station names require repeated matching PS/PI. No automatic installation of third-party software. Category ranges are hints and do not establish identity or permission. No raw IQ or audio retained.

## V0.6.0

Intelligence reports for 24 hours or seven days; category/band counts, strongest observations, logged analysis outcomes and sweep errors. Antenna setup names are stored in new session metadata, and relative median sweep-bin levels are collected per band and gain. Local aircraft positions sampled during reception are saved in SQLite, with latest-session trail view, accelerated replay, distance rings and daily position statistics. Daily and manual integrity-checked SQLite snapshots (seven retained) can be downloaded. Waveform candidate descriptions are heuristic and do not decode message content. Historical data collected before this version has no new telemetry or saved position samples. No schema deletion or new dependencies.

## V0.6.1

Opt-in persistent autonomous scheduler alternates continuous smart discovery and radar on one receiver, with configurable windows and a saved scan profile. Explicit Stop disables the scheduler. Disable before manual operation or software update. Learned gain/threshold values are scoped to antenna name, LNA, starting gain, threshold and bin settings; adaptive threshold never goes below the user's minimum. Custom JSON frequency ranges are overlapping user labels and do not change supported audio modes. Manual tuner-offset comparison retains RF metrics only; inconclusive captures are not removed. Five-minute health samples, passive USB ID detection and coarse seven-day aircraft coverage grid. HackRF enumeration is informational only. Existing reports remain available. No new system dependencies.

## V0.6.2

Averaged windowed spectrum and noise-relative evidence, estimated 99% occupied energy span within the analysis channel (withheld when edge-limited, clipped or weak), energy centroid and variability, coarse envelope activity, and bounded repeat analysis using alternate tuner offsets at the selected gain. No decoding or raw IQ retention. Optional automatic confirmation adds at most one extra capture per band for uncertain but measurable candidates. Manual deep analysis adds up to two captures. Last 30 compact analysis results per signal retained; prior observations are untouched. Measurements are not calibrated RF power and agreement is not proof of transmitter or protocol identity. Existing saved analysis remains readable.

## V0.6.3

Mystery Signal Hunter: manual 10/30/60-second coarse RF power investigations, 10 Hz energy pattern and periodicity estimates, saved interest scores, notebook and bookmarks, synthesised energy-tone playback, and optional smart-scan mystery investigations. No IQ files or recovered audio are stored for this feature. Fast pulses and brief bursts can be missed. Manual spectrum inspection across the supported tuner range, adjustable mode-specific audio bandwidth in the live inspector, exact-frequency public/authorised profiles and return to last saved scan configuration. Gain is selected before starting live capture. Existing single-receiver and authorisation safeguards remain.

## V0.6.4

Curated UK reference sources checked 2026-12-07: Ofcom UKFAT (3 July 2026), mobile and wireless broadband technical information, RSGB band plans and selected calling frequencies. Additional broad categories apply immediately to existing records. Reference page supports text/frequency lookup. Public broadcast transmitter source is linked, not imported. Sweep geometry diagnostics search plotted peaks for runs of at least five regularly spaced maxima and compare spacing with the actual rtl_power row pitch. Nearby candidate clusters are displayed but never merged. Last 500 pattern events are stored, latest 100 shown. This is a heuristic: regular spacing alone is not proof of interference. No new hardware dependencies or audio permissions.

## V0.6.5

System management adds fixed application restart and Pi reboot actions (no shutdown), plus an unprivileged software receiver reconnect/sample test. Run `python3 ~/signalhunter/app/power_setup.py` as the normal Pi user once after installing; this installs root-owned systemd path units that execute only the two fixed actions. No blanket sudo access. The browser polls for the new process instance. Power actions stop active receiver work and abort if it fails to become idle. Optional resume applies to continuous scans and saved schedules, and reconnect can resume a previously running continuous scan or radar. Opt-in USB reappearance recovery covers observed disconnects during continuous scans or radar, not arbitrary USB faults. Antenna dipole calculator supports 5–13 cm and 23–100 cm rods; four gains tested twice against a stable signal, stored relative SNR/clipping/guard-bin levels; guided physical LNA bypass; saved matching-frequency test ranking and manual running radar snapshots. Results depend on signal conditions; no calibrated antenna gain or noise figure. No new dependencies.

## V0.7.0 — Marine radar and aircraft database

Marine Radar (AIS) receives 161.975 MHz and 162.025 MHz simultaneously using one `rtl_ais` process. Start/stop it from the navigation drawer. Use **Stop current receiver task**, wait for idle, then start marine radar, aircraft radar or scanning. A shared Linux process lease prevents overlapping SignalHunter SDR children, including after a server crash; the RTL-SDR driver also enforces exclusive hardware access. Do not run unrelated receiver services against the same dongle. Reboot/reconnect safely stop AIS too, and optional USB reappearance recovery can reopen it. The autonomous scheduler continues alternating scanning and aircraft radar as before; disable it for manual AIS reception.

Fresh installs and manual `update.sh` build rtl-ais revision `d84764bd20d93de68d3275e4914f897adfb353cc` into `~/signalhunter/bin/rtl_ais` using [upstream's build instructions](https://github.com/dgiardini/rtl-ais). No extra system service is enabled. After an in-app update, extract the release and run `bash signalhunter/prepare-marine.sh` once. This requests sudo only for build packages, compiles as your normal user, and records the revision. No change to the stable updater engine is required. Override the decoder path with `SIGNALHUNTER_RTL_AIS` if necessary. AIS startup failures appear in `~/signalhunter/data/marine.log`.

Vessel inspector fields are decoded when broadcast. MMSI is retained even without a name or position. Supported message types are 1/2/3/5/18/19/24/27; checksums and multipart sequencing are validated. Set integer PPM correction before starting if the dongle needs frequency calibration. Receiver range uses the shared location configured on Aircraft radar, in statute miles. Position age above three minutes hides the live marker; contacts expire after ten minutes. Saved vessel reports and received position samples remain in `signals.db`; history displays the latest 500 vessel summaries. No external vessel feed or predicted positions are used. Local UDP is bound only to loopback on an ephemeral port. Decoder liveness alone does not prove samples are flowing; no RF power/sample counts are fabricated. Reception depends on antenna, dongle calibration, range and traffic. Not for navigation.

Aircraft Database automatically queues detected ICAO addresses for adsbdb identity and Planespotters photos. New records and existing aircraft summaries are stored in `signals.db`, with a searchable 100-row paginated view. Online details on the aircraft radar now display the saved database results. Refresh lookup requests a new background attempt; incomplete/failed lookups retry automatically with a one-minute to one-day backoff. Successful exact identity/photo lookups refresh weekly. Callsign routes are withheld when the cached callsign differs; changed callsigns queue a new check. Provider failures preserve previous known identity and photos.

Planespotters lookups prefer large thumbnails, then try registration when a hex lookup has no credited photo. Thumbnails remain remote and link to the photographer's page; no local copying permission is assumed. [Commons image metadata](https://commons.wikimedia.org/wiki/Commons:API/MediaWiki) supplies an alternative, matching registration in file titles before trying the aircraft type. Labels explicitly distinguish provider-identified airframes from example aircraft-type photos. Photo credits, source links, attribution and licence terms stay visible. Only explicit CC BY, CC BY-SA, CC0 or public-domain-mark licence URLs permit caching, and only bounded unmodified JPEG thumbnails are stored. The cache is bounded to 500 images, each at most 3 MiB, under `data/aircraft-photos` with credit/licence JSON sidecars. Other photos are linked without local caching. Cached images may be evicted; use Refresh lookup if an image no longer loads. Normal SQLite backups include aircraft/vessel records; cached image files can be downloaded again and are not included in SQLite snapshots.

Automatic lookups send aircraft address/callsign to adsbdb and Planespotters, and registration/type to Wikimedia Commons; receiver coordinates and tracks stay local. Internet services can be unavailable, incomplete or rate-limited; metadata and exact-photo labels reflect provider identifier matches rather than independent airframe verification. No API key required.

Tests: from `signalhunter/`, run `SIGNALHUNTER_DATA=$(mktemp -d) python3 -m unittest discover -s tests -v`; from the repository root run `npm ci --ignore-scripts` then `npm test`. Node test dependencies are development-only. Physical RF, Raspberry Pi reboot/USB recovery and a real browser visual check are separate acceptance checks.
