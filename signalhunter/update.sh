#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
BASE="$HOME/signalhunter"; DEST="$BASE/app"
if [ "$(id -u)" -eq 0 ]; then echo 'Run as your normal Pi user.'; exit 1; fi
if [ ! -f "$DEST/server.py" ] || [ ! -f "$BASE/data/config.json" ]; then echo 'Existing installation not found. Use bash install.sh for a new installation.'; exit 1; fi
sudo apt install -y python3-numpy
python3 -m py_compile server.py radar.py recognition.py updater.py live.py
if [ ! -x "$BASE/bin/readsb" ] || [ ! -f /usr/share/javascript/leaflet/leaflet.js ]; then bash prepare-radar.sh; fi
BACKUP="$BASE/backups/pre-v0.6.2-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"; chmod 700 "$BACKUP"
sudo systemctl stop signalhunter.service
rollback(){ echo 'Update failed; restoring previous application.'; sudo systemctl stop signalhunter.service || true; if [ -d "$BACKUP/app" ]; then cp -a "$BACKUP/app/." "$DEST/"; fi; sudo systemctl start signalhunter.service || true; }
trap rollback ERR
cp -a "$DEST" "$BACKUP/app"
python3 - "$BASE/data" "$BACKUP" <<'PY'
import sqlite3,sys,shutil,pathlib
src,dst=map(pathlib.Path,sys.argv[1:]); shutil.copy2(src/'config.json',dst/'config.json')
if (src/'radar-location.json').exists(): shutil.copy2(src/'radar-location.json',dst/'radar-location.json')
with sqlite3.connect(src/'signals.db') as a, sqlite3.connect(dst/'signals.db') as b: a.backup(b)
PY
install -m 644 server.py radar.py recognition.py updater.py live.py "$DEST/"
install -m 644 web/* "$DEST/web/"
sudo systemctl start signalhunter.service
sleep 2
sudo systemctl is-active --quiet signalhunter.service
python3 - "$BASE/data/config.json" <<'PY'
import json,base64,urllib.request,sys
c=json.load(open(sys.argv[1])); auth=base64.b64encode((c['username']+':'+c['password']).encode()).decode(); req=urllib.request.Request('http://127.0.0.1:8080/api/status',headers={'Authorization':'Basic '+auth}); s=json.load(urllib.request.urlopen(req,timeout=5)); assert s['version']=='0.6.2',s['version']; print('SignalHunter version:',s['version'],'| Saved frequencies:',s['total']); r=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8080/api/radar',headers={'Authorization':'Basic '+auth}),timeout=5)); assert r['available'], 'Decoder missing'; print('Aircraft radar decoder installed')
PY
trap - ERR
bash setup-updater.sh
printf '\nUpdate complete. Backup: %s\nExisting credentials and database retained. Refresh your browser.\n' "$BACKUP"
