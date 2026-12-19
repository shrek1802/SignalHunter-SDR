# RC30 reference data — provenance and reuse review

Status: **provisional inventory; not release clearance** (updated 19 December 2026).

## Current public-preview candidate

The bdf46b4 candidate excludes 90,724 Ofcom WTR licence-holder rows. The application reference directory contains 1,068 UK records (794 OurAirports, 244 curated UK statutory bandplan, 27 curated aviation allocation and 3 broadcast plan records) and 1,705 satellite transmitter records. Personal CSV imports remain available; the public image must not contain the previously bundled private WTR records. The candidate includes DATA-NOTICES.txt, including the SatNOGS CC BY-SA 4.0 adaptation notice. This is a factual inventory update, not clearance of every upstream dataset. The remaining attribution and provenance checks below are retained.

## Earlier development inventory (historical, not current preview contents)
Counts below were reported from the RC30 development checkout, not independently verified against the pristine OS image.

| Source identifier | Records | Published terms / remaining check |
| --- | ---: | --- |
| Ofcom_WTR | 90,724 | Ofcom Wireless Telegraphy Register; conditional reuse under Ofcom's copyright policy, subject to any dataset-specific exceptions and privacy review. |
| OurAirports_PD | 794 | OurAirports public-domain data. |
| UK_Statutory_Bandplan | 244 | Original publication and reuse terms to be confirmed. |
| UK_Aviation_Allocation | 27 | Original publication and reuse terms to be confirmed. |
| Ofcom_Broadcast_Plan | 3 | Exact Ofcom publication and applicable terms to be confirmed. |
| SatNOGS_DB | 1,694 | Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0). |
| Curated_Active_Satellites | 11 | Underlying sources and any applicable third-party terms to be confirmed. |

UK catalogue: 91,792 records. Satellite catalogue: 1,705 records. Combined: 93,497 records.

## Provider credits and terms

- © Ofcom — [Wireless Telegraphy Register, Open data](https://www.ofcom.org.uk/about-ofcom/our-research/opendata). [Copyright and information re-use](https://www.ofcom.org.uk/about-ofcom/our-website/copyright). Reuse must be accurate, non-misleading and credited with the publication title, subject to exceptions. Confirm the actual download titles, dates, applicable terms and transformations. This is not a blanket Open Government Licence designation. Check whether licence-holder names, addresses or other personal information are included, and whether distribution is justified.
- [OurAirports open data](https://ourairports.com/data/). Public domain; credited voluntarily. Provided without accuracy or fitness guarantees.
- [SatNOGS Database](https://db.satnogs.org/about/), contributors and Libre Space Foundation. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Preserve required credits and notices, identify transformations and prior changes where supplied, provide the licence link and apply ShareAlike to adapted database material where required. Confirm original export date and transformation history. Do not substitute the application's GPL licence for the dataset's terms.

These are reference records, not proof of active transmissions, real-time aircraft positions or authorised reception. No provider endorsement is implied.

## Follow-up source-tree review (18 December 2026)

- The checked RC30 tree contains the complete satellite reference CSV, including the 11 curated entries. No per-entry source URL or provenance field is present. The UK CSV also lacks a per-entry source URL; its statutory rows carry allocation labels rather than original documents. The `uk_reference.py` code references Ofcom UK FAT, mobile allocations, radio transmitter data and RSGB band plans, but that does not establish the provenance of every CSV row.
- Both copies of the bundled Ofcom FAT JSON must retain the embedded permission/notice and disclaimer. The inspected data copy is dated 21 July 2026. Its terms permit reproduction and modification subject to notice retention, while separately reserving third-party component terms. [Ofcom UK FAT](https://www.ofcom.org.uk/spectrum/frequencies/uk-fat).
- Separate bundled VHF, MF and DAB transmitter CSVs are not counted in the table above. The importer uses an OGL v3 attribution string; the [provider's download page](https://www.ofcom.org.uk/tv-radio-and-on-demand/coverage-and-transmitters/radio-tech-parameters) identifies these datasets but the page reviewed does not explicitly display OGL terms. Confirm the original applicable licence before relying on that string. [OGL v3 text](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Scan presets also cite UK FAT, Ofcom broadcast/DTT/CB/SRD, ITU BS.1660, RSGB and AMSAT. Confirm they are independently compiled factual settings rather than copied protected tables/text.
- Accuracy: the curated ISS entry conflates SSTV with the cross-band repeater, and lists a fixed APRS downlink as active. The [ARISS current station status](https://www.ariss.org/current-status-of-iss-stations.HTML) distinguishes these services and frequencies, which can change. Review the curated records and label status as reference rather than confirmed current activity before a new image build.

No data files have been altered or published as part of this documentation update.

## Before publishing

- Match the bundled CSV, database and auxiliary data files to the exact RC30 image and record checksums, upstream versions, source URLs and import/normalisation steps.
- Resolve the four source labels with incomplete provenance and any Ofcom exceptions or privacy questions.
- Provide the applicable notices with the actual distributed data, including the applicable SatNOGS database licence and modification statement. Assess database rights in any combined or derived catalogue rather than treating every row as project-owned code.
- Audit other bundled datasets, firmware and software independently; online map/photo/metadata providers are a separate review.

The [project licensing policy](../../LICENSING.md) governs original project software only. This document does not grant new rights over third-party data or certify the draft OS image for public distribution.
