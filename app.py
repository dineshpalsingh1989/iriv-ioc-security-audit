#!/usr/bin/env python3
"""Local security-audit app with a browser dashboard.

Run it (double-click the downloaded app, or `python app.py`). Your browser opens the dashboard; type the IP of a
gateway you own, click Run, and watch each step live while the audit runs on this computer. The scan needs raw
network access a browser cannot do, so it runs here and the page shows it.

Serves on 127.0.0.1 only: it is not reachable from the network.
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.parse
import urllib.request
import webbrowser

import audit

HOST = "127.0.0.1"
PORT = int(os.environ.get("AUDIT_PORT", "8780"))
TITLE = b"IRIV IOC Security Audit"
HOSTNAME = re.compile(r"^[A-Za-z0-9_.\-]{1,255}$")  # IPv4 or a simple hostname
IMAGE = re.compile(r"^/images/([A-Za-z0-9_.\-]+\.(svg|png))$")  # the dashboard's pictures, nothing else


def asset_dir():
    # When frozen by PyInstaller the files live under sys._MEIPASS.
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def load_page():
    with open(os.path.join(asset_dir(), "docs", "index.html"), "rb") as f:
        return f.read()


def target(query):
    q = urllib.parse.parse_qs(query)
    ip = (q.get("ip") or [""])[0].strip()
    return (ip if HOSTNAME.match(ip) else None), (q.get("active") or ["0"])[0] == "1"


class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html; charset=utf-8")
        elif IMAGE.match(u.path):
            name, ext = IMAGE.match(u.path).groups()
            try:
                with open(os.path.join(asset_dir(), "docs", "images", name), "rb") as f:
                    self._send(200, f.read(), "image/svg+xml" if ext == "svg" else "image/png")
            except OSError:
                self._send(404, b"not found", "text/plain")
        elif u.path == "/api/stream":
            self.stream(*target(u.query))
        elif u.path == "/api/run":  # the whole report in one answer (scripts, older pages)
            ip, active = target(u.query)
            if not ip:
                self._send(400, b'{"error":"Enter the IP address of a device you own."}', "application/json")
                return
            self._send(200, json.dumps(run(ip, active)).encode(), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def stream(self, ip, active):
        """Server-sent events: one `step` per audit step as it happens, then `done` with the report."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        def send(kind, data):
            self.wfile.write(f"event: {kind}\ndata: {json.dumps(data)}\n\n".encode())
            self.wfile.flush()

        try:
            if not ip:
                send("done", {"error": "Enter the IP address of a device you own."})
                return
            send("done", run(ip, active, log=lambda text: send("step", text)))
        except OSError:
            pass  # the browser closed the page mid-scan

    def log_message(self, *a):
        pass


def run(ip, active, log=None):
    try:
        return audit.audit(ip, audit.DEFAULT_PORTS, 1.5, active, log)
    except Exception as e:  # never let one target crash the app
        return {"target": ip, "error": f"The audit could not run: {e}"}


def already_running(port):
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/", timeout=1) as r:
            return TITLE in r.read(4096)
    except OSError:
        return False


PAGE = b""


def main():
    global PAGE
    PAGE = load_page()
    if already_running(PORT):  # second double-click: just bring the dashboard back
        webbrowser.open(f"http://{HOST}:{PORT}/")
        return
    socketserver.ThreadingTCPServer.allow_reuse_address = False
    socketserver.ThreadingTCPServer.daemon_threads = True
    for port in [PORT, *range(PORT + 1, PORT + 20), 0]:  # 0 = any free port
        try:
            httpd = socketserver.ThreadingTCPServer((HOST, port), Handler)
            break
        except OSError:
            continue
    url = f"http://{HOST}:{httpd.server_address[1]}/"
    print("IRIV IOC Security Audit is running.")
    print(f"Dashboard: {url}  (opening your browser now)")
    print("Keep this window open while you use it. Close it, or press Ctrl+C, to stop.")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    with httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
