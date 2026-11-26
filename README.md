# IRIV IOC Security Audit

A standalone, defensive security tool for the [IRIV IOC Gateway](https://github.com/dineshpalsingh1989/IRIV-IOC-Gateway).
Scan a gateway **you own** over the LAN, probe its services for weak spots, and read a ranked report with fixes.
Python standard library only — nothing to install.

**Pages:** https://dineshpalsingh1989.github.io/iriv-ioc-security-audit/ — posture, a hardening checklist and a
report viewer.

> ⚠️ **Only run this against a device you own or are authorised to test.** Scanning other people's equipment
> without permission is likely illegal. This is a self-assessment tool for your own gateway on your own network.

## Install and run (the app)

The app gives you a dashboard in your browser: type the device IP, click **Run audit**, see the results. The scan
runs on your computer (a browser cannot open the raw network connections it needs), served only on `127.0.0.1`.

- **Windows, nothing to install:** download `iriv-ioc-security-audit.exe` from
  [Releases](https://github.com/dineshpalsingh1989/iriv-ioc-security-audit/releases) and run it. Your browser
  opens the dashboard.
- **With Python:** clone this repo and run the app (or double-click `run.cmd` on Windows, `run.sh` on macOS/Linux):

  ```sh
  git clone https://github.com/dineshpalsingh1989/iriv-ioc-security-audit
  cd iriv-ioc-security-audit
  python app.py            # opens the dashboard at http://127.0.0.1:8780/
  ```

In the dashboard: enter the gateway's IP, optionally tick **Active test** (switches DO0 and restores it), and
click **Run audit**.

## Run it from the command line

```sh
python audit.py 192.168.0.206                 # read-only: scan + probe + ranked report
python audit.py 192.168.0.206 --json out.json # also save the full report as JSON
python audit.py 192.168.0.206 --active        # also prove weaknesses that change state (see below)
```

- **Default (read-only):** scans ports, reads Modbus and the web API, checks which endpoints answer without a
  password, and reports. It changes nothing on the device.
- **`--active`:** additionally switches output **DO0** over Modbus and switches it straight back, to prove that
  an unauthenticated write really moves a physical output. Anything wired to DO0 will click. The firmware
  watchdog is not affected.

Exit code is 1 when any **high** finding is reported, so it can gate a CI check.

## What it checks

| Area | Looks for |
| --- | --- |
| Ports | Open industrial and web/remote ports (502, 80, 443, 1883, 8883, 22, 23, 102, 44818, …) |
| Modbus TCP (502) | That it answers with no authentication; that writes can switch the real outputs (with `--active`) |
| Web page (80) | Plain HTTP; endpoints that leak device/network info without a password; whether stored passwords are blanked; whether any write is accepted without a password; the open RS485 read endpoint |
| Remote access | Telnet / FTP / RDP being open at all |

Each finding has a severity (high / medium / low / info), what it means, and how to fix it. Most of what it
reports on a healthy gateway is **by design** — Modbus has no login, and the page is readable so you can view it —
so the real message is usually **keep this device on a trusted, isolated network, never on the open internet**.

## Test it without a device

```sh
python selftest.py
```

Starts a mock gateway (a fake web API and a tiny Modbus server) in the same process, runs the auditor against it
and asserts it reports the expected findings and ranks them by severity. Runs in CI; needs no hardware.

## How it decides

The checks mirror the gateway firmware's endpoints: the open ones (`/api/status`, `/api/selftest`, `/api/config`,
`/api/rs485/read`) and the password-protected ones (`POST /api/config`, `/api/update`, `/api/testoutputs`,
`/api/identify`). If the firmware's authentication changes, update the checks here.

## Licence

MIT. See [LICENSE](LICENSE).
