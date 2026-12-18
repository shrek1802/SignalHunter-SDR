# RC30 third-party component review

18 December 2026 — provisional review of the candidate source and release metadata, not legal sign-off or a hardware test.

## Candidate identity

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

The source tree uses OpenStreetMap tiles and, for an ISS map, a CARTO dark tile endpoint without an API key. [CARTO's current basemap terms](https://carto.com/legal/basemap-terms/index.html) and [key information](https://www.carto.com/basemaps/apikey/) describe API-key requirements, quotas and attribution. Review provider-compliant configuration or replace the keyless endpoint before public distribution. Do not embed a maintainer's private key. [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/) also requires compliant attribution, request identification and caching; no bulk tile downloads. Other live providers (including aircraft photos, ADSBDB, CelesTrak, SondeHub and location lookup) need their own service terms and permitted-use review.

## Exact-image inspection (owner-supplied audit, 18 December 2026)

The locally calculated compressed-image SHA-256 in the submitted audit matches the GitHub draft asset digest above. The three native decoder commit records match the build recipe. This confirms identity and recorded revisions, not completeness of the native source archives or firmware integrity.

- 908 installed binary package entries representing 552 distinct source-package/version pairs.
- 848 captured binary-package copyright paths (including hard-linked notices); 60 binary paths were not directly captured, but all 552 source/version groups have at least one captured notice. This is evidence of notice coverage at source-group level, not complete per-file licence clearance.
- 32 source/version pairs contain a Raspberry Pi-specific `rpt` version marker; other Raspberry Pi packages also exist. Exact source availability and completeness remain unchecked.
- 721 listed regular firmware paths: 666 outside the Raspberry Pi subdirectory had candidate matches to specific file patterns in the firmware-nonfree copyright notice; 55 Raspberry Pi paths include 49 bootloader-directory and six keyboard-directory entries (including documentation). Pattern matches are not package ownership or legal determinations; verify actual package manifests, symlinks, hashes and boot-partition files.
- The actual captured boot firmware and EEPROM notices condition binary redistribution on retaining notices, no modification, appropriate Raspberry Pi use and no implied endorsement. Broadcom Wi-Fi and Cypress Bluetooth/Wi-Fi notices impose device-specific conditions; legacy BlueZ Broadcom terms refer to a BlueZ distribution arrangement and accompanying BCM-LEGAL notice. Confirm the scope and applicable downstream conditions before publishing. Realtek and other wireless firmware have their own terms.
- The reference-data filename list matches the nine expected files; the audit does not include their contents or hashes.

The correct next step is to obtain the exact package source files and build materials, rather than merely link to latest upstream repositories. See [Raspberry Pi software sources](https://www.raspberrypi.com/documentation/computers/software-sources.html) and [Debian redistribution guidance](https://www.debian.org/CD/vendors/legal). Keep the image in draft while availability, data rights, firmware conditions and outstanding acceptance checks are resolved.

## Status

Source recipe reviewed; owner-supplied exact-image inventory inspected; complete source availability, firmware mapping, data provenance, service policy, and hardware/security acceptance remain open. [Reference-data review](DATA-SOURCES.md). No change to application code, image assets or release publication status was made in this review.
