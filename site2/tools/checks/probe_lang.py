# -*- coding: utf-8 -*-
"""Run the built site in a real browser and check what the visitor sees.

Copies the deployment bundle into checks/out/probe-site, injects a probe
script there, serves it over HTTP and reads the result from Chrome. The
bundle itself is never modified.
"""
import html as htmlmod
import http.server
import pathlib
import re
import shutil
import socketserver
import subprocess
import sys
import threading

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "deploy" / "site"
OUT = pathlib.Path(__file__).resolve().parent / "out"
WORK = OUT / "probe-site"
PORT = 8814
BASE = f"http://127.0.0.1:{PORT}"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

PAGES = ("index", "mechanics", "process", "funds", "company", "documents")

PROBE = """
<script>
window.__errs = [];
window.addEventListener("error", function (e) { window.__errs.push(String(e.message)); });
window.addEventListener("load", function () {
  var out = [];
  function dump(tag) {
    var lang = document.documentElement.lang;
    var attr = "data-" + lang;
    var left = 0, applied = 0;
    document.querySelectorAll("[data-ru]").forEach(function (el) {
      var want = (el.getAttribute(attr) || "").trim();
      if (want && el.textContent.trim() === want) applied++;
      else left++;
    });
    var desc = document.querySelector('meta[name="description"]');
    out.push("[" + tag + "] lang=" + lang +
             " | title=" + document.title.slice(0, 50) +
             " | applied=" + applied + " not applied=" + left +
             " | desc=" + (desc ? desc.getAttribute("content").slice(0, 40) : "-") +
             " | errors=" + window.__errs.length);
  }
  var labels = [];
  document.querySelectorAll("[data-set-lang]").forEach(function (b) {
    labels.push(b.textContent.trim());
  });
  out.push("buttons=" + labels.join("/"));
  function click(lang, cb) {
    var b = document.querySelector('[data-set-lang="' + lang + '"]');
    if (!b) { out.push("NO BUTTON " + lang); return cb(); }
    b.click();
    setTimeout(function () {
      out.push("clicked " + lang + " -> url=" + location.search +
               " active=" + b.classList.contains("is-active"));
      cb();
    }, 120);
  }
  click("kk", function () {
    dump("kk");
    click("en", function () {
      dump("en");
      click("ru", function () {
        dump("ru");
        var pre = document.createElement("pre");
        pre.id = "DEBUGOUT";
        pre.textContent = out.join("\\n");
        document.body.appendChild(pre);
      });
    });
  });
});
</script>
"""


def prepare():
    if WORK.exists():
        shutil.rmtree(WORK)
    shutil.copytree(BUNDLE, WORK)
    for page in PAGES:
        src = WORK / f"{page}.html"
        dst = WORK / f"_p_{page}.html"
        dst.write_text(src.read_text(encoding="utf-8").replace("</body>", PROBE + "\n</body>"),
                       encoding="utf-8")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WORK), **kw)

    def log_message(self, *a):
        pass


def serve():
    srv = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    srv.allow_reuse_address = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def dom(url):
    res = subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--window-size=1440,1200",
         "--virtual-time-budget=15000", "--dump-dom", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    blocks = re.findall(r'<pre id="DEBUGOUT">(.*?)</pre>', res.stdout, re.S)
    return htmlmod.unescape(blocks[-1]) if blocks else None


ok = bad = 0


def check(label, cond, detail=""):
    global ok, bad
    if cond:
        ok += 1
        print(f"  ok   {label}")
    else:
        bad += 1
        print(f"  FAIL {label}" + (f" — {detail}" if detail else ""))


def main():
    if not BUNDLE.exists():
        raise SystemExit("нет deploy/site — сначала python tools/build.py")
    OUT.mkdir(parents=True, exist_ok=True)
    prepare()
    srv = serve()

    try:
        for page in PAGES:
            text = dom(f"{BASE}/_p_{page}.html")
            print(f"--- {page}.html ---")
            check(f"{page}: браузер отдал результат", text is not None)
            if text is None:
                continue
            check(f"{page}: кнопки RU/EN/KZ", "buttons=RU/EN/KZ" in text,
                  [ln for ln in text.splitlines() if ln.startswith("buttons")])
            check(f"{page}: клик KZ меняет адрес на ?lang=kz",
                  "clicked kk -> url=?lang=kz active=true" in text)
            for tag in ("kk", "en", "ru"):
                line = [ln for ln in text.splitlines() if ln.startswith(f"[{tag}]")]
                check(f"{page}: {tag} переключил всё (not applied=0)",
                      bool(line) and "not applied=0" in line[0],
                      line[0] if line else "нет вывода")
            check(f"{page}: html lang=kk в казахской версии",
                  re.search(r"\[kk\] lang=kk ", text) is not None)
            check(f"{page}: html lang=en в английской версии",
                  re.search(r"\[en\] lang=en ", text) is not None)
            check(f"{page}: ошибок JS нет",
                  all("errors=0" in ln for ln in text.splitlines() if ln.startswith("[")))

        for q, expect in (("?lang=kz", "kk"), ("?lang=kk", "kk"), ("?lang=en", "en")):
            text = dom(f"{BASE}/_p_index.html{q}")
            check(f"прямая ссылка index.html{q} открывает {expect}",
                  text is not None and f"[{expect}] lang={expect}" in text,
                  text.splitlines()[3] if text and len(text.splitlines()) > 3 else "")
    finally:
        srv.shutdown()

    print(f"\nPASS {ok}   FAIL {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
