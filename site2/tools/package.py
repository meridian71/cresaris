# -*- coding: utf-8 -*-
"""Assemble the deployment bundle from dist/.

The bundle is generated, never edited by hand: build.py calls this at the
end of every build, so deploy/ can never drift from the site it ships.

    deploy/
    ├── site/            the document root — this is what goes on the server
    ├── cresaris-site.zip   the same tree, zipped (shared hosting)
    ├── manifest.txt     size and SHA-256 of every file
    ├── nginx/           server block
    └── .htaccess        source of site/.htaccess (Apache config)
"""
import hashlib
import pathlib
import re
import shutil
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
DEPLOY = ROOT / "deploy"
SITE = DEPLOY / "site"
ZIP = DEPLOY / "cresaris-site.zip"
HTACCESS = DEPLOY / ".htaccess"

# Files in dist/ that must never be published.
SKIP_PREFIX = ("_", ".")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_site():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)
    for p in sorted(DIST.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(DIST)
        if rel.parts[0].startswith(SKIP_PREFIX):
            continue
        dst = SITE / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst)
    # Apache reads .htaccess from the document root itself, so it has to sit
    # inside site/ or shared hosting would never see it.
    if HTACCESS.exists():
        shutil.copy2(HTACCESS, SITE / ".htaccess")


def bundle_files():
    return sorted(p for p in SITE.rglob("*") if p.is_file())


def check_links():
    """Every relative href/src inside the bundle must resolve on disk."""
    broken = []
    for p in SITE.rglob("*.html"):
        doc = p.read_text(encoding="utf-8")
        for attr in re.findall(r'(?:href|src)="([^"]+)"', doc):
            if attr.startswith(("http", "mailto:", "#", "data:")):
                continue
            target = (p.parent / attr.split("#")[0].split("?")[0]).resolve()
            if not target.exists():
                broken.append(f"{p.name} -> {attr}")
    return broken


def write_manifest(files):
    lines = [
        "CRESARIS GROUP — deployment manifest",
        "domain: https://cresaris.group",
        "languages: ru (default), en (?lang=en), kk/kz (?lang=kz)",
        "",
        f"{'sha256':64s}  {'bytes':>8s}  path",
    ]
    for p in files:
        rel = p.relative_to(SITE)
        lines.append(f"{sha256(p)}  {p.stat().st_size:8d}  {rel.as_posix()}")
    total = sum(p.stat().st_size for p in files)
    lines.append("")
    lines.append(f"files: {len(files)}   bytes: {total}   ({total / 1024:.0f} KiB)")
    (DEPLOY / "manifest.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return total


def write_zip(files):
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            z.write(p, p.relative_to(SITE).as_posix())
    return ZIP.stat().st_size


def main():
    if not DIST.exists():
        raise SystemExit("dist/ не найден — сначала python tools/build.py")

    copy_site()
    files = bundle_files()
    if not files:
        raise SystemExit("dist/ пуст")

    total = write_manifest(files)
    zipped = write_zip(files)

    broken = check_links()
    if broken:
        for b in broken:
            print("  битая ссылка:", b)
        raise SystemExit(f"в бандле {len(broken)} битых ссылок")

    html = [p for p in files if p.suffix == ".html"]
    print(f"deploy/site: {len(files)} files, {total / 1024:.0f} KiB, {len(html)} pages")
    print(f"deploy/cresaris-site.zip: {zipped / 1024:.0f} KiB")
    print("deploy/manifest.txt: written")
    print("bundle ready")


if __name__ == "__main__":
    main()
