## V0.6.1 — Autonomous operation

- Persistent opt-in discovery/radar schedule on a single receiver, manual stop disables schedule.
- Learned per-antenna band gain and optional bounded adaptive threshold.
- Custom overlapping frequency range categories with JSON import/removal, no change to reception permissions.
- Manual tuner-offset comparison with saved evidence, no automatic interference deletion.
- Five-minute system health history, USB device identification and uptime.
- Seven-day coarse aircraft reception coverage overlay.

No new dependencies. Hardware operation and browser layout require real-device validation. HackRF support is enumeration only; simultaneous receivers, advanced protocol decoding and automatic NAS/restore workflows remain future work.
