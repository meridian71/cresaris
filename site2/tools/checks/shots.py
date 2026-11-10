# -*- coding: utf-8 -*-
"""Screenshots of the deployment bundle, for eyeballing the result.

Serves deploy/site and writes PNGs to checks/out/shots/.
"""
import functools
import http.server
import pathlib
import socketserver
import subprocess
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "deploy" / "site"
SHOTS = pathlib.Path(__file__).resolve().parent / "out" / "shots"
PORT = 8815
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

TARGETS = (
    ("index_ru", "/index.html"),
    ("index_kz", "/index.html?lang=kz"),
    ("index_en", "/index.html?lang=en"),
    ("process_ru", "/process.html"),
    ("funds_ru", "/funds.html"),
    ("funds_en", "/funds.html?lang=en"),
    ("company_ru", "/company.html"),
    ("documents_ru", "/documents.html"),
)


def main():
    if not BUNDLE.exists():
        raise SystemExit("нет deploy/site — сначала python tools/build.py")
    SHOTS.mkdir(parents=True, exist_ok=True)

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(BUNDLE), **kw)

        def log_message(self, *a):
            pass

    srv = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    try:
        for name, path in TARGETS:
            out = SHOTS / f"{name}.png"
            subprocess.run(
                [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                 "--window-size=1440,1000", "--virtual-time-budget=8000",
                 f"--screenshot={out}", f"http://127.0.0.1:{PORT}{path}"],
                capture_output=True, timeout=180)
            print(f"{name:14s} {out.stat().st_size if out.exists() else 'MISSING'}")
    finally:
        srv.shutdown()

    print(f"\n{SHOTS}")


if __name__ == "__main__":
    main()
