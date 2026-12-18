# Licensing and third-party components

SignalHunter's maintainer has chosen the GNU General Public License, version 3 (GPL-3.0-only), for the original SignalHunter software code that the project is authorised to license. See [LICENSE](LICENSE).

This grant applies to that project-owned code; it does not purport to relicense any third-party work. Existing third-party copyright, licence, attribution and notice requirements remain in effect. Branding (including the SignalHunter name and logo), reference datasets and other non-code assets are not covered by this grant unless separately and explicitly licensed. Nothing here implies endorsement by Raspberry Pi, Debian, Ofcom or any decoder or data provider.

## RC30 public source and image preparation

The RC30 source snapshot is not yet published. It will be exported from the reviewed build commit, with private history, credentials, personal data and unrelated working files excluded. The existing public source is not the complete RC30 tree. The RC30 OS image remains a draft pending distribution and release validation.

Software and data in the OS image retain their own terms. In particular:

- Debian and Raspberry Pi OS packages remain under their respective licences, including applicable corresponding-source obligations.
- The bundled readsb, rtl_ais and radiosonde_auto_rx decoder components retain their upstream licences. The private image build preserves their pinned upstream source archives.
- Firmware may have hardware-use, attribution and redistribution conditions; its terms must be assessed separately.
- Bundled map libraries and reference datasets require their own notices and permissions. Online metadata, photographs and maps are not granted a new licence by this project.

A complete licence and corresponding-source availability review against the exact image, as well as a reference-data provenance review, is required before public OS distribution. This page is not a declaration that the draft image has been cleared for redistribution.

See [RC30 third-party component review](docs/rc30/THIRD-PARTY-REVIEW.md) for build, firmware and online service findings.

See [RC30 reference-data sources and reuse review](docs/rc30/DATA-SOURCES.md) for the provisional dataset inventory, provider credits and outstanding checks.

See [CONTRIBUTING.md](CONTRIBUTING.md) for community participation and [SECURITY.md](SECURITY.md) for security reporting.
