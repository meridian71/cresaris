# -*- coding: utf-8 -*-
"""Run every check and print one summary.

    python tools/checks/run_all.py              без браузера (быстро)
    python tools/checks/run_all.py --browser    плюс реальный Chrome
"""
import pathlib
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent

STATIC = (
    ("validate", ROOT / "tools" / "validate.py", "собранный сайт: языки, цифры, ссылки"),
    ("acceptance", HERE / "acceptance.py", "требования треда к dist/"),
    ("bundle", HERE / "check_bundle.py", "deploy/site по HTTP, сверка с dist/"),
    ("configs", HERE / "check_configs.py", "nginx и .htaccess"),
)
BROWSER = (
    ("probe", HERE / "probe_lang.py", "Chrome: переключение языков, JS-ошибки"),
)


def run(label, path, note):
    started = time.time()
    res = subprocess.run([sys.executable, str(path)], cwd=str(ROOT),
                         capture_output=True, text=True, encoding="utf-8",
                         errors="replace")
    took = time.time() - started
    tail = [ln for ln in res.stdout.strip().splitlines() if ln.strip()][-1:] or [""]
    status = "ok  " if res.returncode == 0 else "FAIL"
    print(f"  {status} {label:11s} {took:5.1f}s  {tail[0][:90]}")
    if res.returncode != 0:
        for line in res.stdout.splitlines():
            if "FAIL" in line:
                print(f"        {line.strip()[:110]}")
        err = res.stderr.strip().splitlines()[-3:]
        for line in err:
            print(f"        {line[:110]}")
    return res.returncode


def main():
    todo = list(STATIC)
    if "--browser" in sys.argv:
        todo += list(BROWSER)

    print("проверки CRESARIS GROUP\n")
    failed = 0
    for label, path, note in todo:
        if not path.exists():
            print(f"  skip {label:11s} нет {path}")
            failed += 1
            continue
        failed += run(label, path, note) != 0

    print(f"\n{'ВСЁ ЗЕЛЁНОЕ' if not failed else f'ПРОВАЛОВ: {failed}'}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
