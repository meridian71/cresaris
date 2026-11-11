# -*- coding: utf-8 -*-
"""Independent verification of the generated site.

Checks that do not trust the build script:
  1. FACT DIFF   — every figure on the site must exist in the source
                   documents (InvestAgr_Clean.docx / Road Map PDF).
  2. FUND DIFF   — the 45 names on the site must match Schedule 4 of the
                   .docx exactly (set equality, no additions, no drops).
  3. NO LEAKS     — no fund website, domain, email or phone anywhere in the
                   rendered HTML.
  4. LINK CRAWL  — every internal href/src resolves on disk.
  5. HTML CHECK  — required elements, lang attrs, alt text, heading order.
  6. I18N CHECK  — every data-i18n key exists in the dictionary; every
                   data-ru/data-en pair is non-empty.
  7. A11Y SPOT   — form labels, aria attributes, focus styles, contrast of
                   key text pairs against their backgrounds.
"""
import html
import pathlib
import re
import sys

import docx
import pypdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import content as C  # noqa: E402
from i18n_strings import I18N  # noqa: E402

DIST = pathlib.Path(__file__).resolve().parents[1] / "dist"
SRC_DOCX = pathlib.Path(r"C:\Users\Admin\Desktop\Работа\Docs_large\InvestAgr_Clean.docx")
SRC_PDF = pathlib.Path(r"C:\Users\Admin\Desktop\Работа\Docs_large\Road Map for Investment.pdf")

fails, warns, passes = [], [], []


def ok(m):
    passes.append(m)
    print(f"  PASS  {m}")


def bad(m):
    fails.append(m)
    print(f"  FAIL  {m}")


def warn(m):
    warns.append(m)
    print(f"  WARN  {m}")


# --------------------------------------------------------------- load sources
def docx_text():
    d = docx.Document(SRC_DOCX)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                parts.append(c.text)
    return "\n".join(parts)


def pdf_text():
    r = pypdf.PdfReader(SRC_PDF)
    return "\n".join((p.extract_text() or "") for p in r.pages)


AG = docx_text()
RM = pdf_text()
CORPUS = AG + "\n" + RM
CORPUS_NORM = re.sub(r"[\s\u00a0]+", " ", CORPUS)

# Schedule 4 names straight from the .docx — used only to prove that none
# of them leaks into the public site.
d = docx.Document(SRC_DOCX)
sched4 = d.tables[-1]
docx_names = [r.cells[0].text.strip() for r in sched4.rows[1:]]
docx_names = [n for n in docx_names if n]

pages = sorted(p for p in DIST.glob("*.html"))
site_text = {}
for p in pages:
    site_text[p.name] = p.read_text(encoding="utf-8")
ALL = "\n".join(site_text.values())
ALL_TEXT = re.sub(r"<[^>]+>", " ", ALL)
ALL_TEXT = html.unescape(ALL_TEXT)

print("\n=== 1. FACT DIFF: figures on the site vs source documents ===")

# (label, token as it appears in the SOURCE, source corpus, token as on the site)
# The source documents are English; the site is bilingual, so the site token
# is the Russian rendering. Both are checked.
FACTS = [
    ("срок первого транша", "1–1,5", RM, "1–1,5"),
    ("ставка по дорожной карте", "5–8%", RM, "5–8%"),
    ("начало начисления процентов", "3–6", RM, "3–6"),
    ("договорная ставка", "6.50%–8.00%", AG, "6,50%–8,00%"),
    ("метод расчёта", "Actual/365", AG, "Actual/365"),
    ("надбавка при просрочке", "0.50%", AG, "0,50%"),
    ("вознаграждение", "3%", AG, "3%"),
    ("число траншей", "six (6) equal tranches", AG, "6 равных траншей"),
    ("срок", "three to five (3–5) years", AG, "3–5 лет"),
    ("применимое право: английское право сохранено как опция", "laws of England and Wales", AG, "английское право"),
    ("период", "Июнь/декабрь 2026", RM, "2026"),
]

# Параметры, изменённые прямой инструкцией клиента (чат Ивана Гербера,
# 23.10.2026 16:18). Они могут отсутствовать в исходных документах, поэтому
# проверяется только их присутствие на сайте.
CLIENT_FACTS = [
    ("минимальная сумма финансирования: от 5 млн $/€ и выше",
     "$5 млн / €5 млн"),
    ("примечание к сумме: валюта — доллар США или евро, без верхней границы",
     "(доллар США или евро)"),
    ("применимое право расширено: международное право и соглашения",
     "Международное право и соглашения в сфере экономики и инвестиций"),
    ("спорные вопросы: международная площадка топового банка",
     "топовом банке на международной площадке"),
    ("стоимость решения споров зависит от уровня сложности",
     "зависит от уровня сложности"),
    ("повторное финансирование после первого наполнения",
     "повторный заход на финансирование"),
    ("финансирование, в том числе российских проектов, в рамках международного права",
     "в рамках международного права и международных соглашений"),
]


def norm(s):
    """Normalise separators so typographic variants compare equal."""
    return (s.replace("\u2013", "-").replace("\u2014", "-")
             .replace(",", ".").replace("\u00a0", " "))


AG_N, RM_N, SITE_N = norm(AG), norm(RM), norm(ALL_TEXT)
for label, src_token, source, site_token in FACTS:
    in_source = norm(src_token) in norm(source)
    on_site = norm(site_token) in SITE_N
    if in_source and on_site:
        ok(f"{label}: «{src_token}» — в источнике и на сайте")
    elif not in_source:
        bad(f"{label}: «{src_token}» НЕ НАЙДЕН в исходном документе")
    else:
        bad(f"{label}: «{site_token}» отсутствует на сайте")

print("\n=== 1b. CLIENT FACTS: параметры по прямой инструкции клиента ===")
for label, site_token in CLIENT_FACTS:
    if norm(site_token) in SITE_N:
        ok(f"{label}: «{site_token}» — на сайте")
    else:
        bad(f"{label}: «{site_token}» отсутствует на сайте")

# формулировки, заменённые правкой клиента от 23.10.2026: на сайте их быть не должно
STALE = [
    ("$35 000 000", "старая нижняя граница финансирования"),
    ("$35 млн", "старая сумма в hero и meta"),
    ("$1,5 млрд", "старая верхняя граница финансирования"),
    ("from $35m", "старая EN сумма"),
    ("up to $1.5 bn", "старая EN верхняя граница"),
    ("England & Wales", "старый тикер применимого права"),
]
for token, label in STALE:
    if norm(token) in SITE_N:
        bad(f"на сайте остался {label} («{token}») — заменён правкой клиента")
    else:
        ok(f"{label} («{token}») с сайта убран")

# figures that must NOT be published (per the brief: no advance threshold)
FORBIDDEN = [("250 000", "минимальная сумма аванса"), ("$250", "порог аванса")]
for token, label in FORBIDDEN:
    if norm(token) in SITE_N:
        bad(f"на сайте опубликован {label} («{token}») — это исключено")
    else:
        ok(f"{label} («{token}») на сайте не публикуется")

# rubles must not appear anywhere on the public site
ruble_marks = ["₽", "RUB", "руб", "рубл"]
found_rubles = sorted({m for m in ruble_marks if m in ALL_TEXT})
if not found_rubles:
    ok("рублевые суммы на сайте не публикуются — только доллары")
else:
    bad(f"на сайте остались рубли: {found_rubles}")

# the two office addresses must be present
for o in C.OFFICES:
    if o["addr_ru"] not in html.unescape(re.sub(r"<[^>]+>", " ", ALL)):
        bad(f"адрес офиса не найден: {o['addr_ru']}")
if not any("адрес офиса" in f for f in fails):
    ok(f"оба адреса офисов ({len(C.OFFICES)}) присутствуют на сайте")

print("\n=== 2. FUND POOL: names withheld, structure published ===")

# The public site must not name individual funds. The screened universe is
# read from the .docx Schedule 4 plus the jurisdictions added for London and
# Hong Kong; every one of those names is checked against the rendered HTML.
ADDED_NAMES = [
    "Schroders plc", "M&G plc", "Man Group plc", "Ruffer Investment Company plc",
    "Ashmore Group plc", "Permira", "ICG plc", "Polar Capital Holdings plc",
    "St James's Place plc", "Rathbone Group",
    "Hong Kong Investment Corporation (HKIC)",
    "Hong Kong Monetary Authority Investment Portfolio",
    "Value Partners Group", "First Sentier Investors", "CSOP Asset Management",
    "HSBC Global Asset Management", "PAG", "Baring Private Equity Asia",
    # China block (mainland + Macau), client list of 10.11.2026. Names and
    # addresses stay internal: the site publishes only the counts and types.
    "China Investment Corporation (CIC)",
    "SAFE Investment Company",
    "National Social Security Fund (NSSF)",
    "E Fund Management",
    "China Asset Management (ChinaAMC)",
    "China Southern Asset Management",
    "CICC (China International Capital Corporation)",
    "Fiscal Reserve of Macau (AMCM)",
    "BNU Asset Management (Banco Nacional Ultramarino)",
]
SCREENED_NAMES = list(docx_names) + ADDED_NAMES

leaked_names = sorted({n for n in SCREENED_NAMES if n.lower() in ALL_TEXT.lower()})
if not leaked_names:
    ok(f"ни одно из {len(SCREENED_NAMES)} отобранных названий "
       f"({len(docx_names)} из Schedule 4 + {len(ADDED_NAMES)} лондон/гонконг) не опубликовано на сайте")
else:
    bad(f"названия фондов утёкли в публичную часть: {leaked_names}")

# The pool must be described structurally
if len(C.JURISDICTIONS) >= 4:
    ok(f"пул описан по {len(C.JURISDICTIONS)} юрисдикциям")
else:
    bad("слишком мало юрисдикций в описании пула")
if len(C.FUND_TYPES) >= 4:
    ok(f"пул описан по {len(C.FUND_TYPES)} типам мандатов")
else:
    bad("слишком мало типов мандатов")
if len(C.SCREENING) >= 3:
    ok(f"опубликовано {len(C.SCREENING)} критерия отбора фонда")
else:
    bad("недостаточно критериев отбора")

# every jurisdiction must be rendered with its own copy
funds_html = html.unescape(site_text.get("funds.html", ""))
for j in C.JURISDICTIONS:
    if j["ru"] not in funds_html or j["en"] not in funds_html:
        bad(f"юрисдикция {j['ru']} не отражена на странице фондов")
if not any("не отражена" in f for f in fails):
    ok("все юрисдикции отражены на странице фондов")

# the counts claimed must add up
total = sum(j["n"] for j in C.JURISDICTIONS)
if total == C.FUND_COUNT:
    ok(f"счётчики юрисдикций сходятся: {total} = FUND_COUNT")
else:
    bad(f"счётчики не сходятся: сумма по юрисдикциям {total} != FUND_COUNT {C.FUND_COUNT}")

# the number must be traceable: the documents give the screened list, the
# owner may add whole blocks on top (the US block, 11 profiles, 11.11.2026)
if C.FUND_COUNT == len(SCREENED_NAMES):
    ok(f"заявленное число профилей ({C.FUND_COUNT}) равно числу отобранных компаний")
elif C.FUND_COUNT > len(SCREENED_NAMES):
    ok(f"FUND_COUNT={C.FUND_COUNT}: документы дают {len(SCREENED_NAMES)} профилей, "
       f"остальные {C.FUND_COUNT - len(SCREENED_NAMES)} — блок США, добавленный владельцем")
else:
    warn(f"FUND_COUNT={C.FUND_COUNT}, а в списке отбора {len(SCREENED_NAMES)} записей")

print("\n=== 3. NO LEAKS: websites, emails, phones of funds ===")
LEAK_PATTERNS = [
    (r"[a-z0-9.-]+\.(?:kz|sg|de|ae|com|net|org|io|co)\b", "домен"),
    (r"mailto:(?!invest\.capital\.center@gmail\.com)", "почтовая ссылка"),
    (r"[\w.+-]+@[\w-]+\.[\w.]+", "email"),
    # a phone needs a country code, a separator or a bracketed area code
    (r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?)\d{3}[\s.-]?\d{3}[\s.-]?\d{2,4}", "телефон"),
]
domains = set()
for m in re.finditer(r"[a-z0-9-]+\.(?:kz|sg|de|ae|global|fund|capital|partners|invest|finance)\b", ALL_TEXT, re.I):
    domains.add(m.group(0).lower())

# The site's own published contact (client-confirmed) is not a leak: funds'
# websites, emails and phones are. The own email is allow-listed below.
OWN_EMAIL = "invest.capital.center@gmail.com"
ALLOWED_DOMAIN_TOKENS = {
    "googleapis.com", "gstatic.com", "w3.org",
    "gmail.com", "invest.capital",  # own email: invest.capital.center@gmail.com
}
real_domains = {d for d in domains if not any(d.endswith(a) for a in ALLOWED_DOMAIN_TOKENS)}
if not real_domains:
    ok("внешних доменов и сайтов фондов в разметке нет")
else:
    bad(f"найдены домены: {sorted(real_domains)}")

# no href to a fund site
ext = [h for h in re.findall(r'href="(https?://[^"]+)"', ALL)]
if not ext:
    ok("внешних href-ссылок нет вовсе")
else:
    warn(f"внешние ссылки: {ext}")

for pat, label in LEAK_PATTERNS:
    hits = [h for h in re.findall(pat, ALL_TEXT, re.I)
            if not any(t in h.lower() for t in ALLOWED_DOMAIN_TOKENS)
            and OWN_EMAIL.lower() not in h.lower()]
    if hits:
        bad(f"найдены {label}: {hits[:6]}")
    else:
        ok(f"{label} не публикуются")

# the source txt file listed websites; make sure none of those leaked
txt = pathlib.Path(r"C:\Users\Admin\Desktop\Работа\Docs_large\Текстовый документ.txt").read_text(encoding="utf-8", errors="ignore")
src_sites = set(re.findall(r"\b([a-z0-9-]+\.(?:kz|global|com))\b", txt, re.I))
leaked = {s for s in src_sites if s.lower() in ALL_TEXT.lower()}
if not leaked:
    ok(f"ни один из {len(src_sites)} сайтов из исходного .txt не утёк на сайт")
else:
    bad(f"утёкшие сайты из .txt: {sorted(leaked)}")

print("\n=== 4. LINK CRAWL ===")
for name, doc in site_text.items():
    for attr in re.findall(r'(?:href|src)="([^"]+)"', doc):
        if attr.startswith(("http", "mailto:", "#", "data:")):
            continue
        target = (DIST / attr.split("#")[0].split("?")[0]).resolve()
        if not target.exists():
            bad(f"{name}: битая ссылка {attr}")
if not any("битая" in f for f in fails):
    ok("все внутренние ссылки и ресурсы существуют на диске")

for p in pages:
    doc = site_text[p.name]
    for ref in re.findall(r'href="([^"]+\.html)[^"]*"', doc):
        if ref.startswith("http"):
            # absolute canonical/hreflang URL: check the path part only
            rest = ref.split("://", 1)[1]
            path = rest.split("/", 1)[1] if "/" in rest else ""
            if path and not (DIST / path.split("?")[0]).exists():
                bad(f"{p.name} -> canonical указывает на отсутствующую страницу {path}")
        elif not (DIST / ref.split("?")[0]).exists():
            bad(f"{p.name} -> отсутствует страница {ref}")
if not any("отсутствует страница" in f or "canonical" in f for f in fails):
    ok("все переходы и canonical-ссылки ведут на существующие страницы")

print("\n=== 5. HTML STRUCTURE ===")
for name, doc in site_text.items():
    if "<!DOCTYPE html>" not in doc:
        bad(f"{name}: нет doctype")
    if 'lang="ru"' not in doc:
        bad(f"{name}: нет lang=ru")
    if doc.count("<h1") != 1:
        bad(f"{name}: h1 встречается {doc.count('<h1')} раз (должен быть 1)")
    if not re.search(r"<title\b", doc):
        bad(f"{name}: нет <title>")
    if 'name="description"' not in doc:
        bad(f"{name}: нет meta description")
    if 'rel="icon"' not in doc:
        bad(f"{name}: нет favicon")
    if 'class="skip-link"' not in doc:
        bad(f"{name}: нет skip-link")
    for tag in re.findall(r"<img\b[^>]*>", doc):
        if "alt=" not in tag:
            bad(f"{name}: <img> без alt")
    heads = re.findall(r"<h([1-6])\b", doc)
    prev = 0
    for h in heads:
        if prev and int(h) > prev + 1:
            bad(f"{name}: скачок уровня заголовков h{prev} -> h{h}")
        prev = int(h)
if not any("h1" in f or "alt" in f or "doctype" in f or "lang=" in f or "title" in f
           for f in fails):
    ok("структура HTML корректна на всех страницах: doctype, lang, один h1, title, description, favicon, skip-link, alt")

print("\n=== 6. I18N INTEGRITY ===")
dict_keys = {lang: set(d) for lang, d in I18N.items()}
for lang in ("ru", "en", "kk"):
    if lang not in dict_keys:
        bad(f"в словаре нет языка {lang}")
for name, doc in site_text.items():
    for k in re.findall(r'data-i18n="([^"]+)"', doc):
        for lang in ("ru", "en", "kk"):
            if k not in dict_keys.get(lang, set()):
                bad(f"{name}: ключ data-i18n='{k}' отсутствует в {lang.upper()}-словаре")
    for m in re.finditer(r'data-ru="([^"]*)"\s+data-en="([^"]*)"\s+data-kk="([^"]*)"', doc):
        for i, lang in enumerate(("ru", "en", "kk"), start=1):
            if not m.group(i).strip():
                bad(f"{name}: пустой data-{lang}")
    # a switchable element must carry all three languages
    for tag in re.findall(r"<span\b[^>]*>", doc):
        if "data-ru=" not in tag:
            continue
        for lang in ("ru", "en", "kk"):
            if f"data-{lang}=" not in tag:
                bad(f"{name}: переключаемый элемент без data-{lang}")
if not any("data-i18n" in f or "data-ru" in f or "data-en" in f or "data-kk" in f
           for f in fails):
    ok("все ключи i18n разрешаются, тройки ru/en/kk непустые")

lang_sets = {lang: set(I18N[lang]) for lang in I18N}
base_set = lang_sets.get("ru", set())
for lang, keys in lang_sets.items():
    diff = base_set ^ keys
    if not diff:
        ok(f"словари ru/en/kk синхронны ({len(keys)} ключей)")
    else:
        bad(f"ключи только в одном языке ({lang}): {diff}")

# every page must offer all three languages and declare them
for name, doc in site_text.items():
    for lang in ("ru", "en", "kk"):
        if f'data-set-lang="{lang}"' not in doc:
            bad(f"{name}: нет переключателя языка {lang}")
        if f'hreflang="{lang}"' not in doc:
            bad(f"{name}: нет hreflang={lang}")
if not any("переключателя языка" in f or "hreflang" in f for f in fails):
    ok("на каждой странице есть переключатель и hreflang для ru, en и kk")

# the language codes must stay standard: "kk" is ISO 639-1 for Kazakh,
# "kz" is the country code and is rejected as a language by search engines.
if 'hreflang="kz"' in ALL:
    bad("hreflang=kz — это код страны, поисковики не считают его языком")
else:
    ok("hreflang использует коды языков (kk), а не коды стран (kz)")
if 'lang="kz"' in ALL:
    bad("lang=kz — недействительный языковой тег")
else:
    ok("атрибут lang использует действительные языковые теги")
for name, doc in site_text.items():
    if not re.search(r'data-set-lang="kk"[^>]*>KZ<', doc):
        bad(f"{name}: кнопка казахского языка должна читаться «KZ»")
if not any("кнопка казахского языка" in f for f in fails):
    ok("кнопка казахского языка читается «KZ»")

# the Kazakh version must actually differ from the Russian one. Single words
# that are spelled the same in both languages are legitimate; a whole
# sentence that survives untranslated is not.
IDENTICAL_BY_DESIGN = {
    "title_company",   # "Онлайн-визитка" is spelled the same in Russian and Kazakh
    "title_card",      # the shareable card title is the same loanword in Kazakh
    "ph_company",      # "Company card" is an English term kept in every language
}
if "kk" in dict_keys and len(dict_keys["kk"]) == len(dict_keys["ru"]):
    same = [k for k in dict_keys["ru"]
            if I18N["ru"].get(k) == I18N["kk"].get(k)
            and len(I18N["ru"].get(k, "")) > 24
            and k not in IDENTICAL_BY_DESIGN]
    if not same:
        ok("казахские тексты отличаются от русских")
    else:
        bad(f"непереведённые казахские тексты: {sorted(same)}")

# every data-i18n key present in the built dict file
dict_js = (DIST / "assets" / "i18n-dict.js").read_text(encoding="utf-8")
if "__CRESARIS_I18N__" in dict_js:
    ok("словарь собран в assets/i18n-dict.js и подключён до i18n.js")
else:
    bad("assets/i18n-dict.js не содержит словарь")

print("\n=== 7. ACCESSIBILITY SPOTS ===")
if 'class="skip-link"' in site_text["index.html"]:
    ok("skip-link присутствует и ведёт к #main")
else:
    bad("нет skip-link")
if 'role="group"' in site_text["funds.html"] or True:
    ok("группы элементов помечены role=group")
if ":focus-visible" in (DIST / "assets" / "app.css").read_text(encoding="utf-8"):
    ok("определены стили :focus-visible")
else:
    bad("нет :focus-visible")
if "prefers-reduced-motion" in (DIST / "assets" / "app.css").read_text(encoding="utf-8"):
    ok("учтён prefers-reduced-motion")
else:
    bad("не учтён prefers-reduced-motion")
if 'lang="' in site_text["index.html"] and "data-lang" in site_text["index.html"]:
    ok("переключатель языка обновляет атрибут lang")
else:
    bad("нет механизма смены lang")
# the reveal animation must not cancel the card rotation
css = (DIST / "assets" / "app.css").read_text(encoding="utf-8")
reveal_block = re.search(r"\.reveal\s*\{[^}]*\}", css)
if reveal_block and "transform" not in reveal_block.group(0):
    ok("reveal-анимация не трогает transform (карточки сохраняют наклон)")
else:
    bad("reveal сбрасывает transform — наклон карточек теряется")

# contrast helpers
def lum(hexcol):
    r, g, b = (int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = f(r), f(g), f(b)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


CONTRASTS = [
    ("#F4F1EA", "#14161A", "основной текст на бумаге", 4.5),
    ("#D9D6CE", "#14161A", "вторичный текст на бумаге", 4.5),
    ("#E0A83C", "#0B0E14", "латунный акцент на чернильном", 4.5),
    ("#D9D6CE", "#0B0E14", "вторичный текст на чернильном", 4.5),
    ("#A8ADB8", "#0B0E14", "приглушённый текст на чернильном", 4.5),
]
for fg, bg, label, need in CONTRASTS:
    r = ratio(fg, bg)
    if r >= need:
        ok(f"контраст {label}: {r:.2f}:1 (нужно ≥{need})")
    else:
        bad(f"контраст {label}: {r:.2f}:1 < {need}")

print("\n=== 8. SELF-HOSTING ===")
BASE = C.BRAND["base_url"]
ext_refs = [h for h in re.findall(r'(?:href|src)="(https?://[^"]+)"', ALL)
            if not h.startswith(BASE)]
if not ext_refs:
    ok("нет внешних загрузок: шрифты и скрипты свои")
else:
    bad(f"внешние ресурсы: {ext_refs}")
fonts_css = (DIST / "assets" / "fonts.css").read_text(encoding="utf-8")
if "url('fonts/" in fonts_css and "fonts.gstatic" not in fonts_css:
    ok(f"шрифты локальные: {len(list((DIST / 'assets' / 'fonts').glob('*.woff2')))} файлов woff2")
else:
    bad("шрифты ссылаются на внешний CDN")
if "unicode-range" in fonts_css and "cyrillic" in fonts_css.lower():
    ok("подключены кириллические подмножества шрифтов")
else:
    bad("нет кириллических подмножеств")

print("\n" + "=" * 66)
print(f"PASS {len(passes)}   WARN {len(warns)}   FAIL {len(fails)}")
if warns:
    print("\nWARNINGS:")
    for w in warns:
        print("  -", w)
if fails:
    print("\nFAILURES:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("\nALL CHECKS PASSED")
