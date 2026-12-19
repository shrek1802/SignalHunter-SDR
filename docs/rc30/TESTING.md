# Public preview testing

Test on spare media and keep a working system available. Mark each item as pass, fail, not tested, or no signal available. A blank map is not necessarily a decoder fault.

| Area | What to check |
| --- | --- |
| Installation | Official checksum, correct target, write, full readback, configuration verification and safe unmount |
| Fresh boot | Network connection, welcome page, account creation, sign-in, reboot persistence |
| Optional SSH | Test fresh boot with SSH off and on separately; verify shell login if enabled; network-only repair preserves existing account/SSH choices |
| RTL-SDR | USB detection, scan and stop, live spectrum and waterfall, gain and receiver release |
| Aircraft Radar | ADS-B frames, valid positions and details; online metadata separately |
| Marine Radar | AIS frames and positions if in coverage |
| DAB/DAB+ | Scan and select ensemble/service, audio if receivable |
| APRS | Valid AFSK1200 frames, positions/Mic-E, weather fields and direct/relayed labels |
| Satellites | Location, pass predictions, correct selection/filter, schedule and cancel; real decoder lock and valid image if available |
| Weather balloon | Online lookup separately from local RS41 decoding; confirm actual frame lock rather than RF peak |
| SSTV/ISS | Image header detection, completed image saved, scheduling without interrupting another receiver mode |
| Persistence | Reboot; verify settings and local history |
| Resource behaviour | CPU, RAM, free disk, temperature and long-run stability |

## Helpful diagnostics

If SSH or a local maintenance console is enabled, these read-only checks can help:

```bash
uname -m
cat /etc/os-release | grep -E '^(PRETTY_NAME|VERSION_ID)='
systemctl is-active signalhunter.service
systemctl is-active signalhunter-welcome.service
df -h /
free -h
lsusb
```

The welcome service should no longer serve account setup once registration finishes. An inactive welcome service after successful setup can be normal.

Logs may contain receiver location, record identifiers, private network details or other sensitive content. Review and redact them before sharing. Do not post configuration files, credentials, hashes, SSH keys or raw captured traffic.

Report results using [support guidance](../../SUPPORT.md).
