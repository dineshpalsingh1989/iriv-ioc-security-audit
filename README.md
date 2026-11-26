# IRIV IOC Security Audit

**Check your own IRIV IOC gateway the way an attacker would, then lock it down.** Install one app, type the
gateway's IP, and watch it scan the device and test each service live. You get a ranked report of every weak spot
with how to fix it.

![How it works: 1 run the app, 2 type the gateway's IP, 3 it checks the gateway over your network, 4 read the ranked report and lock the gateway down. Warning: test a bench unit, not running equipment; the active test switches output DO0.](docs/images/how-it-works.svg)

**[⬇ Download the app](https://github.com/dineshpalsingh1989/iriv-ioc-security-audit/releases/latest)** · **[Open the dashboard online](https://dineshpalsingh1989.github.io/iriv-ioc-security-audit/)** · For the [IRIV IOC Gateway](https://github.com/dineshpalsingh1989/IRIV-IOC-Gateway)

## ⚠️ Read this before you test

Testing a device on a live network can affect it. Take these seriously:

| | |
| --- | --- |
| 🧪 **Use a bench unit** | Test a spare gateway on your desk, or during planned downtime. **Do not test a gateway that is controlling a running machine or process.** |
| ⚡ **Active test moves an output** | With **Active test** ticked, the app switches output **DO0** on and back off. A motor, valve, pump, alarm or anything else wired to DO0 **will move**. Disconnect it first, or leave Active test off. |
| 📶 **The scan adds network traffic** | It opens many connections quickly. The IRIV IOC Gateway handles this, but some older industrial devices slow down, drop connections or restart when scanned. Watch the device and be ready to stop. |
| 🔌 **It reads the RS485 bus once** | Even read-only, it sends one Modbus read (slave 1, register 0) onto the gateway's RS485 bus. It is only a read, but it is real traffic on your field bus. |
| 🔑 **Only your own devices** | Only test equipment you own or have written permission to test. Scanning other people's equipment is likely illegal. |
| 📄 **No warranty** | MIT licence: you use it at your own risk. |

The read-only audit (the default) changes no settings, firmware or outputs on the gateway.

## Install and run (the app)

The app is a dashboard in your browser: type the device IP, click **Run audit**, and **watch every step live** as
it scans the ports and probes each service, then read the ranked report or download it as JSON. The scan runs on
your computer (a browser cannot open the raw network connections it needs) and the app listens on `127.0.0.1`
only, so nothing else on the network can use it.

**1. Download** one file for your computer — nothing else to install:

| Windows | macOS (Apple silicon) | Linux |
| --- | --- | --- |
| [iriv-ioc-security-audit-windows.exe](https://github.com/dineshpalsingh1989/iriv-ioc-security-audit/releases/latest/download/iriv-ioc-security-audit-windows.exe) | [iriv-ioc-security-audit-macos](https://github.com/dineshpalsingh1989/iriv-ioc-security-audit/releases/latest/download/iriv-ioc-security-audit-macos) | [iriv-ioc-security-audit-linux](https://github.com/dineshpalsingh1989/iriv-ioc-security-audit/releases/latest/download/iriv-ioc-security-audit-linux) |

**2. Run it.** A small window shows it is running and your browser opens the dashboard. Keep the window open while
you use it; close it to stop. Running it again just reopens the dashboard.

**3. Type your gateway's IP** and click **Run audit**. Tick **Active test** only if nothing is wired to DO0.

First run of the unsigned app:
- **Windows** may say "unknown publisher": click *More info → Run anyway*.
- **macOS:** in Terminal, `chmod +x iriv-ioc-security-audit-macos` and
  `xattr -d com.apple.quarantine iriv-ioc-security-audit-macos`, then `./iriv-ioc-security-audit-macos`.
- **Linux:** `chmod +x iriv-ioc-security-audit-linux`, then `./iriv-ioc-security-audit-linux`.

**Bookmark a device:** `http://127.0.0.1:8780/?ip=192.168.0.206&run=1` fills the IP and starts the audit.

**With Python instead** (any OS): `git clone` this repo and run `python app.py` (or double-click `run.cmd` on
Windows, `run.sh` on macOS/Linux).

## Run it from the command line

```sh
python audit.py 192.168.0.206                 # read-only: scan + probe + ranked report
python audit.py 192.168.0.206 --json out.json # also save the full report as JSON
python audit.py 192.168.0.206 --active        # also prove weaknesses that change state (see below)
```

- **Default (read-only):** scans ports, reads Modbus and the web API, checks which endpoints answer without a
  password, and reports. It changes no settings, firmware or outputs (it does send one Modbus read onto the RS485
  bus, see the warning above).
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

## What's in here

| File | What it is |
| --- | --- |
| [`docs/index.html`](docs/index.html) | **The dashboard.** The app shows it in your browser, and GitHub Pages publishes the same file as the website. It is named `index.html` because a website's front page must be. |
| [`app.py`](app.py) | **The app.** A small local server (127.0.0.1 only) that shows the dashboard and runs the audit, streaming each step live. The downloads are this file packaged with Python. |
| [`audit.py`](audit.py) | **The scanner.** Port scan, Modbus and web checks, ranking. Also works on its own from the command line. |
| [`selftest.py`](selftest.py) | Checks the scanner against a fake gateway; runs in CI. |
| [`run.cmd`](run.cmd), [`run.sh`](run.sh) | Start the app with Python (Windows / macOS and Linux). |
| [`docs/images/`](docs/images/) | The diagram above. |
| [`.github/workflows/`](.github/workflows/) | CI (`ci.yml`) and the release build of the three downloads (`release.yml`). |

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
