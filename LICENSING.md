# Licensing and third-party components

SignalHunter's maintainer has chosen the GNU General Public License, version 3 (GPL-3.0-only), for the original SignalHunter software code that the project is authorised to license. See [LICENSE](LICENSE).

This grant applies to that project-owned code; it does not purport to relicense any third-party work. Existing third-party copyright, licence, attribution and notice requirements remain in effect. Branding (including the SignalHunter name and logo), reference datasets and other non-code assets are not covered by this grant unless separately and explicitly licensed. Nothing here implies endorsement by Raspberry Pi, Debian, Ofcom or any decoder or data provider.

## RC30 public source and image preparation

The RC30 source snapshot, installer source, OS build kit, distribution inventory and collected third-party sources have been staged as assets in the release draft for build commit `bdf46b44bce10ae7066f1397335f212fc9245906`. The existing public repository tree is not the complete RC30 tree. Private development history is not part of the source snapshot. The OS image and the staged assets are not yet publicly released.

## Attribution and firmware

Raspberry Pi is a trademark of Raspberry Pi Ltd. SignalHunter OS is an independent project based on Raspberry Pi OS Lite and Debian; no affiliation or endorsement is implied. The image retains the original Broadcom boot firmware notice at `/boot/firmware/LICENCE.broadcom`. Firmware remains subject to its own hardware-use and redistribution conditions and is not relicensed under GPL-3.0-only.

Software and data in the OS image retain their own terms. In particular:

- Debian and Raspberry Pi OS packages remain under their respective licences, including applicable corresponding-source obligations.
- The bundled readsb, rtl_ais and radiosonde_auto_rx decoder components retain their upstream licences. The private image build preserves their pinned upstream source archives.
- Firmware may have hardware-use, attribution and redistribution conditions; its terms must be assessed separately.
- Bundled map libraries and reference datasets require their own notices and permissions. Online metadata, photographs and maps are not granted a new licence by this project.

## Staged source materials

The release draft contains separate source downloads for the SignalHunter application, Linux installer and Debian installer packaging, the OS build kit, three native decoders, Debian main package sources, additional package sources, and the Vial-QMK keyboard firmware source candidate. A matching version and closely related upstream release history support the Vial-QMK revision selection; the precise binary build commit has not been independently established. All 551 package-version source sets were collected locally, of which 547 matched prior APT-index manifests and four matched descriptor payload hashes only; certain firmware archives remain held locally rather than being redistributed without review. These archives are not necessary to install the OS. The exact-image inventory and SHA-256 files document the staged build and source assets.

A complete licence and corresponding-source availability review against the exact image, as well as a reference-data provenance review, is required before public OS distribution. This page is not a declaration that the draft image has been cleared for redistribution.

See [RC30 third-party component review](docs/rc30/THIRD-PARTY-REVIEW.md) for build, firmware and online service findings.

See [RC30 reference-data sources and reuse review](docs/rc30/DATA-SOURCES.md) for the provisional dataset inventory, provider credits and outstanding checks.

See [CONTRIBUTING.md](CONTRIBUTING.md) for community participation and [SECURITY.md](SECURITY.md) for security reporting.
