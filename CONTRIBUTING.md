# Contributing to SignalHunter SDR

Thank you for helping improve SignalHunter. We welcome bug reports, hardware test results, documentation, accessible UI improvements and receive-only decoder enhancements.

## Start here

- Read the [RC31 release notes](docs/rc31/RELEASE-NOTES.md) and [support guidance](SUPPORT.md).
- Search existing [issues](https://github.com/shrek1802/SignalHunter-SDR/issues) before opening a new one.
- For significant changes, open an issue first to discuss scope, compatibility and test coverage.
- Follow [SECURITY.md](SECURITY.md) for vulnerabilities. Do not post secrets, private telemetry, precise receiver locations or unredacted logs.

## Code contributions

The reviewed RC31 application and installer source is in the [standalone release ZIP](https://github.com/shrek1802/SignalHunter-SDR/releases/tag/rc31-standalone-preview). The older repository tree is not the exact RC31 source. Base RC31-specific patches on the release ZIP, and refer to its version when submitting changes.

For changes to the existing repository tree, fork it, create a feature branch and open a pull request. For RC31-specific code changes, open an issue first and coordinate with the maintainer to integrate the patch against the matching source snapshot. Explain the change, include reproduction steps and tests, and report what you actually tested. Keep unrelated changes out of the same pull request.

Preserve receiver exclusion, authorisation controls, privacy safeguards and existing working modes. Use synthetic or authorised samples in tests. Do not add automatic package installation, privileged operations or new data collection without design and security review. Do not submit copyrighted artwork, databases, recordings or dependency code unless you have permission and provide its applicable licence and attribution.

Contributions to SignalHunter's own code are intended to be licensed under GPL-3.0-only. By submitting your own code under that licence, you confirm you have the right to do so. See [LICENSING.md](LICENSING.md) for the scope and third-party exceptions.

The maintainer reviews changes before merging. A passing automated check is not proof of working radio reception or hardware compatibility.
