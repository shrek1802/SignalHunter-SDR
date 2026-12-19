# Security and privacy

SignalHunter SDR RC31 is an early receive-only preview for a trusted private network, not a hardened internet-facing service.

- The current web interface uses HTTP. Never forward port 8080 to the public internet or configure a public reverse proxy for this preview.
- Complete initial web account setup on a trusted or isolated LAN promptly. The first visitor able to reach the unconfigured welcome page can register the administrator account.
- Use unique, strong passwords; keep Linux maintenance and web accounts separate. Enable SSH only when needed, preferably with public-key authentication where supported. Never share private keys.
- Do not post credentials, hashes, API keys, Wi-Fi details, personal locations, full configuration files, raw packets or complete diagnostic archives.
- Online services (maps, aircraft metadata/photos, route lookup, postcode lookup, orbital updates, SondeHub and other reference providers) may receive requests when their features are used. Local reception history and online reference information must not be confused.
- Receive only public or otherwise authorised signals. Do not use for navigation, emergency response or safety-critical monitoring.

## Reporting security issues

Please report sensitive vulnerabilities privately using GitHub's [security advisories](https://github.com/shrek1802/SignalHunter-SDR/security/advisories) if private reporting is available. If not, use a non-sensitive issue to request a private reporting channel; do not include exploitable details in a public issue.

Use the current RC31 standalone preview. Public web-triggered installations are disabled pending recovery testing; no long-term security support commitment is made for the preview.
