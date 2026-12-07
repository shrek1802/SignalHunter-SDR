## V0.6.5 — System recovery and antenna testing

- Restart SignalHunter and reboot the Pi through fixed, opt-in systemd permissions; no shutdown. One-time setup: `python3 ~/signalhunter/app/power_setup.py` on the Pi after updating.
- Software SDR reconnect and sample test; opt-in USB reappearance recovery for continuous scans/radar; optional continuous-scan/schedule resume and browser reconnection.
- Dipole kit tuning calculator, two-pass four-gain tests, relative noise-floor evidence, saved results and guided physical amplifier comparisons.
- Save running radar reception measurements for named antenna configurations.

No new dependencies. Reconnect is not a hardware USB power cycle. Physical device, permissions and browser testing still required. Results are relative and not calibrated antenna gain or noise figure.
