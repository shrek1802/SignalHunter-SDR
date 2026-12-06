#!/usr/bin/env bash
set -euo pipefail
BASE="$HOME/signalhunter"
USER_NAME="$(id -un)"
# Systemd executes only fixed systemctl commands with elevated privileges.
# All downloaded code and the worker run as the normal installation user.
sudo tee /etc/systemd/system/signalhunter-update.service >/dev/null <<EOF
[Unit]
Description=SignalHunter verified release installer
[Service]
Type=oneshot
User=$USER_NAME
WorkingDirectory=$BASE
Environment=SIGNALHUNTER_DATA=$BASE/data
UMask=0077
TimeoutStartSec=300
ExecStart=/usr/bin/python3 $BASE/app/updater.py prepare
ExecStart=+/usr/bin/systemctl stop signalhunter.service
ExecStart=/usr/bin/python3 $BASE/app/updater.py apply
ExecStart=+/usr/bin/systemctl start signalhunter.service
ExecStart=/usr/bin/python3 $BASE/app/updater.py verify
ExecStopPost=+/bin/sh -c 'if [ "\$\$SERVICE_RESULT" != success ]; then /usr/bin/systemctl stop signalhunter.service; fi'
ExecStopPost=/usr/bin/python3 $BASE/app/updater.py cleanup
ExecStopPost=+/bin/sh -c 'if [ "\$\$SERVICE_RESULT" != success ]; then /usr/bin/systemctl start signalhunter.service; fi'
EOF
# Keep the executing worker stable through an upgrade, including rollback.
mkdir -p "$BASE/update-engine"
install -m 644 "$BASE/app/updater.py" "$BASE/update-engine/updater.py"
sudo sed -i "s|$BASE/app/updater.py|$BASE/update-engine/updater.py|g" /etc/systemd/system/signalhunter-update.service
sudo tee /etc/systemd/system/signalhunter-update.path >/dev/null <<EOF
[Unit]
Description=Watch for SignalHunter release installation requests
[Path]
PathExists=$BASE/data/update-request.json
Unit=signalhunter-update.service
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now signalhunter-update.path
