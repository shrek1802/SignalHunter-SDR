# Licensing and third-party notices

The original SignalHunter project-owned source is licensed under GNU GPL v3 (GPL-3.0-only). See [LICENSE](LICENSE).

The RC31 standalone release ZIP contains the application and installer source, included resources and notices. Its installer obtains distribution packages from the Pi's configured repositories and builds the pinned upstream readsb, rtl_ais and Project Horus radiosonde decoder sources on the user's Pi; no Raspberry Pi OS image or compiled upstream decoder binaries are included. Exact revisions and build instructions are in `standalone/build-decoders.sh` and `standalone/packages.txt` inside the ZIP. Upstream projects retain their own licences.

Data, third-party code and resources retain their separate applicable terms. See `signalhunter/data/DATA-NOTICES.txt`, `signalhunter/web/vendor/leaflet/COPYRIGHT.txt` and `signalhunter/LICENSE-SCOPE.md` in the release. The reduced dataset excludes the full private Ofcom WTR snapshot. Attribution and data coverage are documented in [data sources](docs/rc30/DATA-SOURCES.md).

Raspberry Pi is a trademark of Raspberry Pi Ltd. SignalHunter is an independent project and is not affiliated with or endorsed by Raspberry Pi, Ofcom or the decoder projects.

Older RC30 image preparation is historical, not the current download. No claim of redistribution clearance for the old OS image, private development repository or all third-party materials is made by this notice.

For recipients of the older RC30 OS image, contact the maintainer through [GitHub Issues](https://github.com/shrek1802/SignalHunter-SDR/issues) to request the matching retained source materials. Do not use the RC31 ZIP as a substitute for the RC30 image's corresponding source.
