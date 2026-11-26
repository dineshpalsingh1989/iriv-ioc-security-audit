#!/usr/bin/env python3
"""Local security-audit app with a browser dashboard.

Run it (`python app.py`, or double-click the downloaded .exe). Your browser opens a dashboard; type the IP of a
gateway you own, click Run, and the audit runs on this computer and shows the results. The scan needs raw network
access a browser cannot do, so it runs here and the page only shows it.

Serves on 127.0.0.1 only — it is not reachable from the network.
"""
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import urllib.parse
import webbrowser

import audit

HOST = "127.0.0.1"
PORT = int(os.environ.get("AUDIT_PORT", "8780"))
HOSTNAME = re.compile(r"^[A-Za-z0-9_.\-]{1,255}$")  # IPv4 or a simple hostname


def asset_dir():
    # When frozen by PyInstaller the files live under sys._MEIPASS.
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def load_page():
    with open(os.path.join(asset_dir(), "docs", "index.html"), "rb") as f:
        return f.read()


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
        elif u.path == "/api/run":
            q = urllib.parse.parse_qs(u.query)
            ip = (q.get("ip") or [""])[0].strip()
            active = (q.get("active") or ["0"])[0] == "1"
            if not HOSTNAME.match(ip):
                self._send(400, b'{"error":"Enter the IP address of a device you own."}', "application/json")
                return
            try:
                report = audit.audit(ip, audit.DEFAULT_PORTS, 1.5, active)
            except Exception as e:  # never let one target crash the app
                report = {"target": ip, "error": f"The audit could not run: {e}"}
            self._send(200, json.dumps(report).encode(), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def log_message(self, *a):
        pass


PAGE = b""


def main():
    global PAGE
    PAGE = load_page()
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer((HOST, PORT), Handler) as httpd:
        url = f"http://{HOST}:{PORT}/"
        print(f"IRIV IOC Security Audit is running.\nOpen {url} (opening your browser now; press Ctrl+C to stop).")
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
