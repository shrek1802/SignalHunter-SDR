# Licensing and third-party notices

The original SignalHunter project-owned source is licensed under GNU GPL v3 (GPL-3.0-only). See [LICENSE](LICENSE).

The RC31 application release ZIP contains the application and installer source, included resources and notices. Its installer obtains distribution packages from the Pi's configured repositories and builds the pinned upstream readsb, rtl_ais and Project Horus radiosonde decoder sources on the user's Pi; no Raspberry Pi OS image or compiled upstream decoder binaries are included. Exact revisions and build instructions are in `standalone/build-decoders.sh` and `standalone/packages.txt` inside the ZIP. Upstream projects retain their own licences.

Data, third-party code and resources retain their separate applicable terms. See `signalhunter/data/DATA-NOTICES.txt`, `signalhunter/web/vendor/leaflet/COPYRIGHT.txt` and `signalhunter/LICENSE-SCOPE.md` in the release. The reduced dataset excludes the full private Ofcom WTR snapshot. Attribution and data coverage are documented in [data sources](docs/rc31/DATA-SOURCES.md).

Raspberry Pi is a trademark of Raspberry Pi Ltd. SignalHunter is an independent project and is not affiliated with or endorsed by Raspberry Pi, Ofcom or the decoder projects.

Historical distribution materials are not part of the current download. This notice does not grant new rights over third-party materials or the private development repository.

For recipients of a retired OS image, contact the maintainer through [GitHub Issues](https://github.com/shrek1802/SignalHunter-SDR/issues) to request the matching retained source materials. The present application ZIP is not a substitute for corresponding source of a previous OS image.
