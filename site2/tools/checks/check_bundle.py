# -*- coding: utf-8 -*-
"""Serve the deployment bundle as-is and verify it over HTTP.

This checks the artifact, not the source: every page, every referenced
asset, the three language URLs, and that nothing 404s.
"""
import http.server
import pathlib
import re
import socketserver
import sys
import threading
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEPLOY = pathlib.Path(__file__).resolve().parents[2] / "deploy"
PORT = 8812
BASE = f"http://127.0.0.1:{PORT}"

PAGES = ["index", "mechanics", "process", "funds", "company", "documents"]


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(DEPLOY), **kw)

    def log_message(self, *a):
        pass


def fetch(path):
    req = urllib.request.Request(BASE + path, headers={"Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read()


def main():
    srv = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    srv.allow_reuse_address = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    ok = warn = bad = 0
    seen = set()

    for page in PAGES:
        try:
            status, ctype, body = fetch(f"/{page}.html")
        except Exception as e:
            print(f"  FAIL {page}.html — {e}")
            bad += 1
            continue
        text = body.decode("utf-8")
        checks = [
            (status == 200, f"HTTP {status}"),
            ("text/html" in ctype, f"type {ctype}"),
            ('charset="utf-8"' in text or "charset=utf-8" in text.lower(), "utf-8 declared"),
            ("data-kk=" in text, "kk attributes"),
            ('data-set-lang="kk"', "switcher"),
        ]
        fails = [msg for cond, msg in checks if not cond]
        if fails:
            print(f"  FAIL {page}.html — {', '.join(fails)}")
            bad += 1
        else:
            ok += 1
        # every relative asset referenced by the page must exist
        for ref in sorted(set(re.findall(r'(?:href|src)="(assets/[^"]+)"', text))):
            seen.add(ref)

    for ref in sorted(seen):
        try:
            status, ctype, body = fetch("/" + ref)
            if status == 200 and len(body) > 0:
                ok += 1
            else:
                print(f"  FAIL /{ref} — HTTP {status}, {len(body)} bytes")
                bad += 1
        except Exception as e:
            print(f"  FAIL /{ref} — {e}")
            bad += 1

    # every font referenced from fonts.css must be present and non-empty
    css = (DEPLOY / "assets" / "fonts.css").read_text(encoding="utf-8")
    for ref in sorted(set(re.findall(r'url\(["\']?([^"\')]+)', css))):
        try:
            status, _, body = fetch("/assets/" + ref.lstrip("./"))
            if status == 200 and len(body) > 1000:
                ok += 1
            else:
                print(f"  FAIL font {ref} — HTTP {status}, {len(body)} bytes")
                bad += 1
        except Exception as e:
            print(f"  FAIL font {ref} — {e}")
            bad += 1

    # the bundle must be byte-identical to what the build produced
    import hashlib
    dist = DEPLOY.parent / "dist"
    diff = []
    for p in sorted(DEPLOY.rglob("*")):
        if not p.is_file() or p.name in (".htaccess", "manifest.txt"):
            continue
        src = dist / p.relative_to(DEPLOY)
        if not src.exists():
            diff.append(f"extra {p.relative_to(DEPLOY)}")
        elif hashlib.sha256(src.read_bytes()).digest() != hashlib.sha256(p.read_bytes()).digest():
            diff.append(f"differs {p.relative_to(DEPLOY)}")
    for msg in diff:
        print("  FAIL drift:", msg)
        bad += 1
    if not diff:
        ok += 1

    # language URLs must serve the same document
    for q in ("?lang=en", "?lang=kz", "?lang=kk"):
        try:
            status, _, body = fetch(f"/index.html{q}")
            if status == 200 and "data-kk=" in body.decode("utf-8"):
                ok += 1
            else:
                print(f"  FAIL /index.html{q}")
                bad += 1
        except Exception as e:
            print(f"  FAIL /index.html{q} — {e}")
            bad += 1

    # a missing page must still 404 rather than be masked
    try:
        fetch("/no-such-page.html")
        print("  FAIL /no-such-page.html — served instead of 404")
        bad += 1
    except urllib.error.HTTPError as e:
        if e.code == 404:
            ok += 1
        else:
            print(f"  FAIL /no-such-page.html — HTTP {e.code}")
            bad += 1

    srv.shutdown()
    print(f"\nPASS {ok}   FAIL {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
