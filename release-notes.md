## V0.6.0 — Intelligence reporting and reception history

- 24-hour / seven-day intelligence reports with category and frequency-band activity, strongest observations, analysis outcomes and JSON export.
- Saved antenna setup names and relative sweep-bin level comparisons by band and gain.
- Conservative waveform candidates (OOK/ASK, FM/FSK/phase modulation) and overload evidence.
- Persistent local aircraft position samples, latest-session trail view and replay, distance rings and daily statistics.
- Automatic daily and manual SQLite snapshots with integrity checks, seven retained and full database download.

Existing observations and layout retained. New event and position telemetry begins with this version. Relative power is not calibrated noise power. No new dependencies. Protocol decoding, advanced interference confirmation, full coverage heatmap, database restore/import and retention settings remain future work. Hardware and browser validation required.
