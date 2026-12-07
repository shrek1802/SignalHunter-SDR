"""Run once as the normal Pi installation user. Installs two fixed systemd actions."""
import os, pwd, re, subprocess
from pathlib import Path

def main():
    if os.getuid()==0:raise SystemExit('Run as the normal SignalHunter user, not root.')
    user=pwd.getpwuid(os.getuid()).pw_name
    base=Path.home()/'signalhunter'/'data'
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',user) or not re.fullmatch(r'/[a-zA-Z0-9_./-]+',str(base)):raise SystemExit('Unsupported installation path')
    if not (base/'config.json').is_file():raise SystemExit('SignalHunter installation not found.')
    for action,command in [('restart','/usr/bin/systemctl --no-block restart signalhunter.service'),('reboot','/usr/bin/systemctl --no-block reboot')]:
        unit='signalhunter-power-'+action
        marker=str(base/('power-'+action+'.request'))
        service=f"""[Unit]
Description=SignalHunter fixed {action} action
[Service]
Type=oneshot
User={user}
ExecStart=/usr/bin/rm -f -- {marker}
ExecStart=+{command}
"""
        watch=f"""[Unit]
Description=Watch SignalHunter {action} request
[Path]
PathExists={marker}
Unit={unit}.service
[Install]
WantedBy=multi-user.target
"""
        # Only fixed root-owned unit definitions; never execute app code as root.
        for suffix,content in [('service',service),('path',watch)]:
            subprocess.run(['sudo','tee','/etc/systemd/system/'+unit+'.'+suffix],input=content,text=True,stdout=subprocess.DEVNULL,check=True)
        (base/('power-'+action+'.request')).unlink(missing_ok=True)
    subprocess.run(['sudo','systemctl','daemon-reload'],check=True)
    subprocess.run(['sudo','systemctl','enable','--now','signalhunter-power-restart.path','signalhunter-power-reboot.path'],check=True)
    print('SignalHunter restart and reboot enabled. No shutdown action installed.')
if __name__=='__main__':main()
