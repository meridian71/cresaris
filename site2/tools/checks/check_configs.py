# -*- coding: utf-8 -*-
"""Structural check of the shipped server configs.

Cannot replace `nginx -t` (no nginx on this machine), but catches the
mistakes that actually happen while hand-editing: unbalanced braces, a
directive missing its semicolon, a block left open, or caching set with
add_header (which would silently drop HSTS/CSP).
"""
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEPLOY = pathlib.Path(__file__).resolve().parents[2] / "deploy"
PACKAGE = pathlib.Path(__file__).resolve().parents[2] / "package"
NGINX = PACKAGE / "nginx" / "cresaris.group.conf"
HTACCESS = PACKAGE / ".htaccess"

ok = bad = 0


def report(cond, msg):
    global ok, bad
    if cond:
        ok += 1
        print(f"  ok   {msg}")
    else:
        bad += 1
        print(f"  FAIL {msg}")


def strip_comments(text):
    return "\n".join(l for l in text.splitlines() if not l.strip().startswith("#"))


def parse(text):
    """Return (blocks, loose_directives, errors).

    A directive may span lines (gzip_types does), so lines are joined at the
    statement level: ';' closes a directive, '{' opens a block, '}' closes it.
    """
    t = re.sub(r'"(?:[^"\\]|\\.)*"', '""', text)  # drop quoted strings
    blocks, loose, errors = [], [], []
    stack = []
    buf = []
    for ch in t:
        if ch == "{":
            header = "".join(buf).strip()
            if not header:
                errors.append("block without a header")
            stack.append({"header": header, "body": ""})
            buf = []
        elif ch == "}":
            if not stack:
                errors.append("unexpected }")
                continue
            blk = stack.pop()
            if "".join(buf).strip():
                blk["body"] += "".join(buf)
                errors.append(f"directive without ';': {''.join(buf).strip()[:40]}")
            buf = []
            if stack:
                stack[-1]["body"] += blk["header"] + " { " + blk["body"] + " }"
            else:
                blocks.append(blk)
        elif ch == ";":
            stmt = " ".join("".join(buf).split())
            if not stmt:
                errors.append("empty directive")
            elif stack:
                stack[-1]["body"] += stmt + "; "
            else:
                loose.append(stmt)
            buf = []
        else:
            buf.append(ch)
    if stack:
        errors.append(f"unclosed block: {stack[-1]['header'][:40]}")
    if "".join(buf).strip():
        errors.append(f"trailing text: {''.join(buf).strip()[:40]}")
    return blocks, loose, errors


raw = NGINX.read_text(encoding="utf-8")
body = strip_comments(raw)
blocks, loose, errors = parse(body)

report(not errors, "nginx: syntax parses cleanly" + ("" if not errors else f" — {errors[:3]}"))
servers = [b for b in blocks if b["header"].startswith("server")]
report(len(servers) == 2, f"nginx: two server blocks (found {len(servers)})")
report(all(b["header"] == "server" for b in blocks), "nginx: only server blocks at top level")

server = servers[-1]["body"] if servers else ""
locations = [b for b in blocks if False]  # filled below
# nested blocks live inside the server body text; re-parse it for locations
inner, inner_loose, inner_err = parse(server)
report(not inner_err, "nginx: server block parses cleanly")
locs = [b for b in inner if re.match(r"^location\b", b["header"])]
report(len(locs) >= 6, f"nginx: locations found ({len(locs)})")
report(all("add_header" not in b["body"] for b in locs),
       "nginx: no add_header inside location (would drop HSTS/CSP)")
report("expires" in server, "nginx: caching uses expires")
report(server.count("try_files") >= 4, "nginx: static fallthrough guarded with try_files")
report("include mime.types" in server, "nginx: full mime map included")
report("includeSubDomains" not in body, "nginx: HSTS does not cover subdomains")
report("error_page 404 /index.html" not in body, "nginx: no soft-404 masking")
report('deny all' in server, "nginx: dotfiles denied")

for needle in ("server_name cresaris.group www.cresaris.group", "listen 443 ssl",
               "listen 80", "ssl_certificate", "gzip on", "Content-Security-Policy",
               "Strict-Transport-Security", "deny all"):
    report(needle in body, f"nginx: has {needle!r}")

# ------------------------------------------------------------------ htaccess
h = strip_comments(HTACCESS.read_text(encoding="utf-8"))
opens = re.findall(r"<(\w+)(?:\s[^>]*)?>", h)
closes = re.findall(r"</(\w+)>", h)
report(sorted(opens) == sorted(closes), "htaccess: <IfModule> blocks balanced")
report("font/woff2" in h, "htaccess: woff2 type declared")
report("Cache-Control" in h, "htaccess: caching declared")
report("includeSubDomains" not in h, "htaccess: HSTS does not cover subdomains")
report("Content-Security-Policy" in h, "htaccess: CSP present")
report(h.count("AddType") >= 2, "htaccess: mime types declared")

# the copy shipped in deploy/ must be the master, not an older edit
deployed = DEPLOY / ".htaccess"
report(deployed.exists() and deployed.read_bytes() == HTACCESS.read_bytes(),
       "deploy/.htaccess matches the master in package/")

print(f"\nPASS {ok}   FAIL {bad}")
raise SystemExit(1 if bad else 0)
