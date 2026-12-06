#!/usr/bin/env bash
set -euo pipefail
if [ "$(id -u)" -eq 0 ]; then echo 'Run as your normal Pi user, not root.'; exit 1; fi
cd "$(dirname "$(readlink -f "$0")")"
sudo apt update
sudo apt install -y python3 python3-numpy rtl-sdr ffmpeg
bash prepare-radar.sh
DEST="$HOME/signalhunter/app"
mkdir -p "$DEST/web" "$HOME/signalhunter/data"
install -m 644 server.py radar.py recognition.py updater.py live.py "$DEST/"
install -m 644 web/* "$DEST/web/"
chmod 700 "$HOME/signalhunter/data"
# Generate credentials/database before starting the service.
SIGNALHUNTER_DATA="$HOME/signalhunter/data" python3 -c "import sys;sys.path.insert(0,'$DEST');import server"
sudo tee /etc/systemd/system/signalhunter.service >/dev/null <<EOF
[Unit]
Description=SignalHunter SDR local web server
After=network-online.target
Wants=network-online.target
[Service]
Type=simple
User=$(id -un)
WorkingDirectory=$DEST
Environment=SIGNALHUNTER_DATA=$HOME/signalhunter/data
Environment=PYTHONUNBUFFERED=1
ExecStart=/usr/bin/python3 $DEST/server.py
Restart=on-failure
RestartSec=3
UMask=0077
NoNewPrivileges=true
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable signalhunter.service
sudo systemctl restart signalhunter.service
bash setup-updater.sh
sleep 2
sudo systemctl --no-pager status signalhunter.service || true
python3 - <<'PY'
import json, pathlib
c=json.loads((pathlib.Path.home()/'signalhunter/data/config.json').read_text())
print('\nWEB LOGIN (not your SSH password)\nUsername:',c['username'],'\nPassword:',c['password'])
PY
printf '\nOpen http://%s:8080 in your browser. Keep on your trusted LAN only.\n' "$(hostname -I | awk '{print $1}')"
