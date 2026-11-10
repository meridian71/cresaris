"""Download IBM Plex woff2 subsets (latin + cyrillic) locally and emit fonts.css."""
import pathlib
import re
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

OUT = pathlib.Path(__file__).resolve().parents[1] / "dist" / "assets" / "fonts"
OUT.mkdir(parents=True, exist_ok=True)

QUERIES = [
    "family=IBM+Plex+Serif:ital,wght@0,400;0,600;1,400",
    "family=IBM+Plex+Sans:wght@400;500;600",
    "family=IBM+Plex+Mono:wght@400;500",
]

url = "https://fonts.googleapis.com/css2?" + "&".join(QUERIES) + "&display=swap"
req = urllib.request.Request(url, headers={"User-Agent": UA})
css = urllib.request.urlopen(req, timeout=40).read().decode("utf-8")

# Blocks are preceded by a /* subset */ comment
pattern = re.compile(r"/\*\s*([\w-]+)\s*\*/\s*@font-face\s*\{([^}]*)\}")
kept = []
for subset, body in pattern.findall(css):
    if subset not in ("latin", "latin-ext", "cyrillic", "cyrillic-ext"):
        continue
    fam = re.search(r"font-family:\s*'([^']+)'", body).group(1)
    wght = re.search(r"font-weight:\s*(\d+)", body).group(1)
    style = re.search(r"font-style:\s*(\w+)", body).group(1)
    src = re.search(r"url\((https[^)]+)\)", body).group(1)
    urange = re.search(r"unicode-range:\s*([^;]+);", body)
    kept.append((fam, wght, style, subset, src, urange.group(1).strip() if urange else None))

out_css = []
for fam, wght, style, subset, src, urange in kept:
    slug = fam.lower().replace(" ", "-") + "-" + wght + ("-italic" if style == "italic" else "") + "-" + subset + ".woff2"
    dest = OUT / slug
    if not dest.exists():
        r = urllib.request.Request(src, headers={"User-Agent": UA})
        data = urllib.request.urlopen(r, timeout=40).read()
        dest.write_bytes(data)
    out_css.append(
        "@font-face {\n"
        f"  font-family: '{fam}';\n"
        f"  font-style: {style};\n"
        f"  font-weight: {wght};\n"
        "  font-display: swap;\n"
        f"  src: url('fonts/{slug}') format('woff2');\n"
        + (f"  unicode-range: {urange};\n" if urange else "")
        + "}\n"
    )

css_path = pathlib.Path(__file__).resolve().parents[1] / "dist" / "assets" / "fonts.css"
css_path.write_text("\n".join(out_css), encoding="utf-8")

total = sum(p.stat().st_size for p in OUT.glob("*.woff2"))
print(f"faces: {len(kept)}  files: {len(list(OUT.glob('*.woff2')))}  bytes: {total}")
