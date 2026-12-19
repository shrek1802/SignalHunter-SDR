# Licensing and third-party components

SignalHunter's maintainer has chosen the GNU General Public License, version 3 (GPL-3.0-only), for the original SignalHunter software code that the project is authorised to license. See [LICENSE](LICENSE).

This grant applies to that project-owned code; it does not purport to relicense any third-party work. Existing third-party copyright, licence, attribution and notice requirements remain in effect. Branding (including the SignalHunter name and logo), reference datasets and other non-code assets are not covered by this grant unless separately and explicitly licensed. Nothing here implies endorsement by Raspberry Pi, Debian, Ofcom or any decoder or data provider.

## RC30 public source and image

The RC30 source snapshot, installer source, OS build kit, distribution inventory and collected third-party sources are available as assets in the public pre-release for build commit `bdf46b44bce10ae7066f1397335f212fc9245906`. The existing public repository tree is not the complete RC30 tree. Private development history is not part of the source snapshot. The OS image is available as a public preview, not a stable release.

## Attribution and firmware

Raspberry Pi is a trademark of Raspberry Pi Ltd. SignalHunter OS is an independent project based on Raspberry Pi OS Lite and Debian; no affiliation or endorsement is implied. The image retains the original Broadcom boot firmware notice at `/boot/firmware/LICENCE.broadcom`. Firmware remains subject to its own hardware-use and redistribution conditions and is not relicensed under GPL-3.0-only.

Software and data in the OS image retain their own terms. In particular:

- Debian and Raspberry Pi OS packages remain under their respective licences, including applicable corresponding-source obligations.
- The bundled readsb, rtl_ais and radiosonde_auto_rx decoder components retain their upstream licences. The private image build preserves their pinned upstream source archives.
- Firmware may have hardware-use, attribution and redistribution conditions; its terms must be assessed separately.
- Bundled map libraries and reference datasets require their own notices and permissions. Online metadata, photographs and maps are not granted a new licence by this project.

## Source downloads

The release contains separate source downloads for the SignalHunter application, Linux installer and Debian installer packaging, the OS build kit, three native decoders, Debian main package sources, additional package sources, three Raspberry Pi firmware package source sets, and the Vial-QMK keyboard firmware source candidate. A matching version and closely related upstream release history support the Vial-QMK revision selection; the precise binary build commit has not been independently established. All 551 package-version source sets were collected locally, of which 547 matched prior APT-index manifests and four matched descriptor payload hashes only; certain firmware archives remain held locally rather than being redistributed without review. These archives are not necessary to install the OS. The exact-image inventory and SHA-256 files document the staged build and source assets.

A complete licence and corresponding-source availability review against the exact image, as well as a reference-data provenance review, is required before public OS distribution. Publication is not a certification that all third-party redistribution or corresponding-source obligations have been resolved.

See [RC30 third-party component review](docs/rc30/THIRD-PARTY-REVIEW.md) for build, firmware and online service findings.

See [RC30 reference-data sources and reuse review](docs/rc30/DATA-SOURCES.md) for the provisional dataset inventory, provider credits and outstanding checks.

See [CONTRIBUTING.md](CONTRIBUTING.md) for community participation and [SECURITY.md](SECURITY.md) for security reporting.

### Download source archives

| Component | Archive | Checksums |
| :--- | :--- | :--- |
| SignalHunter application | [ZIP](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-RC30-Application-Source.zip) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-RC30-Application-Source.zip.sha256) |
| Linux installer | [ZIP](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-RC30-Linux-Installer-Source.zip) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-RC30-Linux-Installer-Source.zip.sha256) |
| Installer Debian packaging | [ZIP](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-RC30-Installer-Deb-Packaging-Source.zip) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/SignalHunter-RC30-Installer-Deb-Packaging-Source.zip.sha256) |
| OS build kit | [TAR.GZ](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-source-kit.tar.gz) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-source-kit.tar.gz.sha256) |
| Native decoders | [TAR.GZ](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Native-Decoder-Sources.tar.gz) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Native-Decoder-Sources.tar.gz.sha256) |
| Debian main sources | [Part 1](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-debian-main-01.tar) · [Part 2](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-debian-main-02.tar) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-debian-main.sha256) |
| Additional packages | [TAR](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Additional-Package-Sources.tar) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Additional-Package-Sources.tar.sha256) |
| Raspberry Pi firmware package sources | [TAR](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Raspberry-Pi-Firmware-Sources.tar) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Raspberry-Pi-Firmware-Sources.tar.sha256) |
| Vial-QMK source candidate | [TAR.GZ](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Vial-QMK-Source.tar.gz) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-Vial-QMK-Source.tar.gz.sha256) |
| Distribution inventory | [TAR.GZ](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-distribution-inventory.tar.gz) | [SHA-256](https://github.com/shrek1802/SignalHunter-SDR/releases/download/os-rc30-public-preview-bdf46b4/RC30-distribution-inventory.tar.gz.sha256) |

The full `bluez-firmware` and `firmware-nonfree` original source archives remain held locally; their wider binary redistribution terms and applicable source obligations are still under review. Contact the maintainer through [GitHub Issues](https://github.com/shrek1802/SignalHunter-SDR/issues) for related source or licence queries.
