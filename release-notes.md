## V0.5.6 — Aircraft radar reception monitor

- Live meter for recent aircraft RSSI and decoder mean/peak signal strength.
- Noise, gain, processed samples/blocks, dropped samples, candidate preambles and valid message counts when available.
- Reception status distinguishes decoder activity from decoded aircraft and missing/stale statistics.
- Lower manual radar gain choices for external amplifiers.
- No extra SDR capture or new dependencies; existing map lifecycle and scanner unchanged.

Physical receiver testing is still required. A missing RSSI does not prove there is no RF energy. Statistics update at the decoder cadence.
