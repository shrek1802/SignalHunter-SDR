# Contributing to SignalHunter SDR

Thank you for helping improve SignalHunter. We welcome bug reports, hardware test results, documentation, accessible UI improvements and receive-only decoder enhancements.

## Start here

- Read the [RC30 testing guide](docs/rc30/TESTING.md) and [support guidance](SUPPORT.md).
- Search existing [issues](https://github.com/shrek1802/SignalHunter-SDR/issues) before opening a new one.
- For significant changes, open an issue first to discuss scope, compatibility and test coverage.
- Follow [SECURITY.md](SECURITY.md) for vulnerabilities. Do not post secrets, private telemetry, precise receiver locations or unredacted logs.

## Code contributions

The current public code is older than RC30. Please wait for the reviewed RC30 source snapshot before developing RC30-specific patches; do not assume older code matches the new OS image.

When the relevant source is available, fork the repository, create a feature branch and open a pull request. Explain the change, include reproduction steps and tests, and report what you actually tested. Keep unrelated changes out of the same pull request.

Preserve receiver exclusion, authorisation controls, privacy safeguards and existing working modes. Use synthetic or authorised samples in tests. Do not add automatic package installation, privileged operations or new data collection without design and security review. Do not submit copyrighted artwork, databases, recordings or dependency code unless you have permission and provide its applicable licence and attribution.

Contributions to SignalHunter's own code are intended to be licensed under GPL-3.0-only. By submitting your own code under that licence, you confirm you have the right to do so. See [LICENSING.md](LICENSING.md) for the scope and third-party exceptions.

The maintainer reviews changes before merging. A passing automated check is not proof of working radio reception or hardware compatibility.
