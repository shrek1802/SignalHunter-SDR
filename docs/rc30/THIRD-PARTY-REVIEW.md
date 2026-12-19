# RC30 third-party component review

18 December 2026 — provisional review of the candidate source and release metadata, not legal sign-off or a hardware test.

## Current candidate update — 19 December 2026

The latest private build is commit `bdf46b44bce10ae7066f1397335f212fc9245906`. Its compressed RC30 ARM64 image is 1,200,996,720 bytes, with SHA-256 `53ce1129f6138eb1b0fd1e2e0322d2243be69fb5cfbe910356aef27366823332`. The maintainer verified the downloaded image, source kit and inventory checksums and the XZ archive integrity. The inventory lists 907 installed binary package entries and 551 distinct source/package-version pairs. Pi Connect Lite and the two legacy BCM2033 firmware files are omitted. The three native decoder revision records match the earlier pinned revisions. The public candidate uses OpenStreetMap rather than the earlier CARTO endpoint, and excludes the original full WTR dataset. These steps reduce the outstanding review scope; they do not certify legal clearance, complete corresponding-source delivery or hardware compatibility. The previously collected exact package sources and remaining signature/provenance checks must still be matched to this exact candidate and made available as applicable before public distribution.

## Earlier candidate identity (historical; do not publish this image)

The public preview remains a draft. GitHub reports the candidate asset `SignalHunter-OS-v1.0.0-RC30-arm64.img.xz` as 1,315,496,800 bytes, SHA-256 `d73d3e29b8e8ca55257e1173215a91fdffb653ee72dea98aa855bcf76d091ca7`. This is release metadata, not independent verification of the downloaded binary.

## Native decoders

The reviewed build recipe checks out the following exact revisions and stores source archives plus commit records in `/usr/share/signalhunter/decoder-source`.

| Component | Revision | Upstream project licence |
| --- | --- | --- |
| [readsb](https://github.com/wiedehopf/readsb/tree/5a43f40744ebbaf7f79f7ce9878f614a45609270) | `5a43f40744ebbaf7f79f7ce9878f614a45609270` | GPL-3.0-or-later; retain individual component notices |
| [rtl_ais](https://github.com/dgiardini/rtl-ais/tree/d84764bd20d93de68d3275e4914f897adfb353cc) | `d84764bd20d93de68d3275e4914f897adfb353cc` | GPL-2.0-or-later |
| [radiosonde_auto_rx](https://github.com/projecthorus/radiosonde_auto_rx/tree/b5f4434a2ba09c2892f9cdf209c46f010c5f5c09) | `b5f4434a2ba09c2892f9cdf209c46f010c5f5c09` | GPL v3; individual file terms must be retained |

The corresponding named source archives are created by the recipe. Confirm their contents and hashes in the actual image and provide the exact sources, including relevant build scripts and other required corresponding-source material, alongside binary distribution. A pinned revision alone is not proof that corresponding source is complete.

## Packaged software and firmware

- Leaflet's vendored files are accompanied by a Debian-format copyright file containing BSD-2-Clause terms and other applicable notices. The resource manifest requires this notice. Retain it and check that the packaged files match the notices.
- The image starts with a dated, SHA-256-verified Raspberry Pi OS Lite ARM64 base and installs Debian packages. Package versions are not locked by the recipe. Obtain the exact pristine image package inventory, copyright files, firmware file list and pinned decoder archives.
- Make exact applicable corresponding sources available with the release; see [Debian distribution guidance](https://www.debian.org/CD/vendors/legal). Existing package notices and firmware redistribution restrictions must be preserved. Do not assume the whole image is GPL-3.0 or that all firmware can be redistributed on arbitrary hardware.
- The installed test Pi's package inventory is useful but not definitive evidence of the unmodified image contents.

## Online maps and services

The earlier reviewed source tree used OpenStreetMap tiles and, for an ISS map, a CARTO dark tile endpoint without an API key. The current candidate replaces that endpoint. [CARTO's current basemap terms](https://carto.com/legal/basemap-terms/index.html) and [key information](https://www.carto.com/basemaps/apikey/) describe API-key requirements, quotas and attribution. Review provider-compliant configuration or replace the keyless endpoint before public distribution. Do not embed a maintainer's private key. [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/) also requires compliant attribution, request identification and caching; no bulk tile downloads. Other live providers (including aircraft photos, ADSBDB, CelesTrak, SondeHub and location lookup) need their own service terms and permitted-use review.

## Exact-image inspection (owner-supplied audit, 18 December 2026)

The locally calculated compressed-image SHA-256 in the submitted audit matches the GitHub draft asset digest above. The three native decoder commit records match the build recipe. This confirms identity and recorded revisions, not completeness of the native source archives or firmware integrity.

- 908 installed binary package entries representing 552 distinct source-package/version pairs.
- 848 captured binary-package copyright paths (including hard-linked notices); 60 binary paths were not directly captured, but all 552 source/version groups have at least one captured notice. This is evidence of notice coverage at source-group level, not complete per-file licence clearance.
- 32 source/version pairs contain a Raspberry Pi-specific `rpt` version marker; other Raspberry Pi packages also exist. Exact source availability and completeness remain unchecked.
- 721 listed regular firmware paths: 666 outside the Raspberry Pi subdirectory had candidate matches to specific file patterns in the firmware-nonfree copyright notice; 55 Raspberry Pi paths include 49 bootloader-directory and six keyboard-directory entries (including documentation). Pattern matches are not package ownership or legal determinations; verify actual package manifests, symlinks, hashes and boot-partition files.
- The actual captured boot firmware and EEPROM notices condition binary redistribution on retaining notices, no modification, appropriate Raspberry Pi use and no implied endorsement. Broadcom Wi-Fi and Cypress Bluetooth/Wi-Fi notices impose device-specific conditions; legacy BlueZ Broadcom terms refer to a BlueZ distribution arrangement and accompanying BCM-LEGAL notice. Confirm the scope and applicable downstream conditions before publishing. Realtek and other wireless firmware have their own terms.
- The reference-data filename list matches the nine expected files; the audit does not include their contents or hashes.

The correct next step is to obtain the exact package source files and build materials, rather than merely link to latest upstream repositories. See [Raspberry Pi software sources](https://www.raspberrypi.com/documentation/computers/software-sources.html) and [Debian redistribution guidance](https://www.debian.org/CD/vendors/legal). Keep the image in draft while availability, data rights, firmware conditions and outstanding acceptance checks are resolved.

## Supplemental source and firmware inspection (18 December 2026)

The owner reports 547 exact source-version downloads checked against signed APT source indexes, two Debian security source versions recovered and checked against published hashes (Samba and Shadow), and two Raspberry Pi source versions recovered from the official archive (BlueZ and NetworkManager). The latter two have matching descriptor payload checksums. BlueZ has a good cryptographic signature with unconfirmed signer identity; the NetworkManager signing key remains unavailable. This accounts for 551 of 552 exact source-version pairs. Raspberry Pi Connect Lite 2.16.0 remains the missing pair; its captured notice lists BSD-2-Clause, BSD-3-Clause, MIT and Apache-2.0 terms. Review full notices, any applicable NOTICE and embedded dependency terms before treating source delivery as unnecessary. Do not make a blanket redistribution claim for all collected archives, especially source bundles that contain additional non-free firmware not shipped in the image.

The supplemental inventory contains 1,417 paths: 721 regular firmware files and 247 firmware symlinks, 441 boot-partition files, six native decoder source/commit files and two Connect Lite documentation files. All regular firmware paths have a recorded binary package owner; three symlinks point to `/etc/alternatives` and lack direct package ownership. Boot-partition paths have no direct ownership matches in the inventory; 387 DTBO overlays, 24 DTBs, two kernel images, two initramfs files and proprietary boot components are present. Retain and verify the actual boot licence, compare boot files and firmware with exact upstream binaries/build outputs, and confirm generated-file provenance. The packaged source for Linux is `1:6.18.65-1+rpt1`.

Native source archive SHA-256 observed in the image:

| Archive | SHA-256 |
| --- | --- |
| `readsb.tar.gz` | `faab437fedbe62223bdaef0dbae47ade9875fb7a820fbf48b082a468a31f793d` |
| `rtl_ais.tar.gz` | `9188cc7e85293814eaee1bab2ed82ef62ff812ccfd29e8c77084a5464ebe3a54` |
| `radiosonde_auto_rx.tar.gz` | `ce51783cbc405df2b58ba38f7b8529538799e5c5babdea66ddc3ba8551d264cb` |

Presence and hashes do not establish archive contents or complete corresponding source. The Connect Lite copyright-file hash matches the earlier captured notice. Firmware package ownership now distinguishes `bluez-firmware` from `firmware-nonfree`: legacy `BCM2033-FW.bin` and `BCM2033-MD.hex` require review of the specific BCM-LEGAL arrangement, rather than applying generic firmware-nonfree pattern matches. Review optional legacy/unused components and whether a new image should omit them or let users obtain them independently from the original provider.

## Native decoder archive content inspection (18 December 2026)

An owner-supplied archive of the installed Pi's three source archives and three revision records was inspected. All six SHA-256 digests match the pristine RC30 image inventory. The three inner tar archives also record the exact expected Git commit in their global PAX comment. Read-only inspection, not compilation or an independent Git tree comparison:

| Archive | Regular files | Licence and build evidence |
| --- | ---: | --- |
| readsb | 138 | `LICENSE`, GPLv3 `COPYING`, Debian copyright, compatibility licence files, Makefile and C sources |
| rtl_ais | 39 | GPL-2.0-or-later notice in `LICENCE`, Debian copyright, Makefiles and C sources; supply full applicable GPL text |
| radiosonde_auto_rx | 220 | GPLv3 `LICENSE`, Makefiles for native utilities, C/Python sources and dependency list; full archive also contains vendored minified web libraries, fonts and artwork requiring component-level notices and applicable source review |

No ELF executables or tar links were detected within these three inner archives. Verification establishes byte-for-byte identity with what is shipped, not every downstream licence condition or full corresponding-source coverage. Retain exact relevant downstream build scripts, flags, modifications and dependency/source notices; confirm which native executables were built and installed. Review unrelated vendored assets in the full upstream archive before redistributing it, or use a carefully documented native-only source bundle in a new build if appropriate.

## Status

Source recipe reviewed; owner-supplied exact-image inventory inspected; 551 exact source/version pairs collected (verification qualifications above); regular firmware ownership mapped. Source archive redistribution review, boot provenance, data rights, online service policies, and hardware/security acceptance remain open. [Reference-data review](DATA-SOURCES.md). No change to application code, image assets or release publication status was made in this review.
