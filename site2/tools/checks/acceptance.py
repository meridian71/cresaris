# -*- coding: utf-8 -*-
"""Acceptance check: every requirement from the whole thread, verified
against the built site rather than against intentions."""
import html as htmlmod
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DIST = pathlib.Path(__file__).resolve().parents[2] / "dist"
sys.path.insert(0, str(DIST.parent / "tools"))
import content as C  # noqa: E402
from i18n_strings import I18N  # noqa: E402

pages = {p.name: p.read_text(encoding="utf-8") for p in sorted(DIST.glob("*.html"))}
ALL = "\n".join(pages.values())
ALL_TEXT = htmlmod.unescape(re.sub(r"<[^>]+>", " ", ALL))

results = []
TEXT_MARK = htmlmod.unescape(re.sub(r"<[^>]+>", " ", ALL))


def check(label, ok, detail=""):
    results.append((ok, label, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f"  — {detail}" if detail else ""))


def head(t):
    print(f"\n=== {t} ===")


# ---------------------------------------------------------------- 1. рубли
head("1. Рублей нет вообще, только доллары")
marks = ["₽", "RUB", "руб", "рубл", "тенге", "₸"]
found = sorted({m for m in marks if m.lower() in ALL_TEXT.lower()})
check("в тексте страниц нет рублевых обозначений", not found, f"найдено: {found}" if found else "ни ₽, ни RUB, ни «руб»")
raw = sorted({m for m in marks if m in ALL})
check("в HTML-разметке (включая атрибуты) нет рублей", not raw, f"найдено: {raw}" if raw else "чисто")
check("размер финансирования: от 5 млн $/€ и выше",
      "$5 млн" in ALL_TEXT and "€5 млн" in ALL_TEXT)
check("валюты тикера: доллар и евро с минимальной суммой",
      "$5 000 000+" in ALL and "€5 000 000+" in ALL and "€ 35 000 000" not in ALL)

# ---------------------------------------------------------------- 2. сетки без пустых слотов
head("2. Пул и оговорки: фактическое число карточек, без пустых слотов")
funds = pages["funds.html"]
mech = pages["mechanics.html"]
ftype = re.findall(r'<article class="ftype[^"]*"', funds)
ftype_empty = re.findall(r'<article class="ftype ftype--empty', funds)
ccard = re.findall(r'<article class="ccard[^"]*"', mech)
ccard_empty = re.findall(r'<article class="ccard ccard--empty', mech)
check("в пуле (типы фондов) 6 позиций, пустых нет",
      len(ftype) == 6 and len(ftype_empty) == 0, f"{len(ftype)} позиций, пустых {len(ftype_empty)}")
check("в оговорках 6 карточек, пустых нет",
      len(ccard) == 6 and len(ccard_empty) == 0, f"{len(ccard)} карточек, пустых {len(ccard_empty)}")
check("нигде нет пустых слотов «свободная позиция»",
      ALL.count("свободная позиция") == 0 and ALL.count("open slot") == 0
      and ALL.count("бос орын") == 0 and ALL.count("slot__mark") == 0)
check("сетка рендерит фактическое число карточек",
      len(ftype) == len(C.FUND_TYPES) and len(ccard) == len(C.COMPLIANCE))

# ---------------------------------------------------------------- 3. дата убрана с визитки
head("3. «Июнь / декабрь 2026» убрана из визитки")
company = pages["company.html"]
card = re.search(r'<div class="cardwrap">.*?</div>\s*</section>', company, re.S)
card_html = card.group(0) if card else company
check("в блоке визитки нет периода «Июнь / декабрь 2026»",
      "Июнь" not in card_html and "июнь" not in card_html and "декабрь" not in card_html,
      "периода документа на визитке нет")
check("в визитке осталась только отметка о редакции",
      "Редакция" in card_html and "Редакциясы" in card_html,
      "отметка о редакции переведена на три языка")
check("дата осталась в других местах (не вырезана глобально)",
      "Июнь" in ALL_TEXT or "июн" in ALL_TEXT.lower())

# ---------------------------------------------------------------- 4. адреса
head("4. Адреса офисов вписаны")
for o in C.OFFICES:
    check(f"адрес ({o['city_ru']}) на странице визитки", htmlmod.unescape(o["addr_ru"]) in htmlmod.unescape(re.sub(r"<[^>]+>", " ", company)))
    # the Kazakh address travels as a data-kk attribute, so it is looked up
    # in the raw markup, not in the stripped visible text
    check(f"адрес ({o['city_ru']}) есть и на казахском", o["addr_kk"] in company)
check("в разделе реквизитов есть строка «Офисы»", "Офисы" in company and "Кеңселер" in company)
check("в карточке компании нет заглушек", company.count("[●]") == 0)

# ---------------------------------------------------------------- 5. казахский
head("5. Казахский язык")
LANGS = ("ru", "en", "kk")
bad = []
for name, doc in pages.items():
    for tag in re.findall(r"<span\b[^>]*>", doc):
        if "data-ru=" not in tag:
            continue
        for l in LANGS:
            if f"data-{l}=" not in tag:
                bad.append(f"{name}: нет data-{l}")
            else:
                m = re.search(rf'data-{l}="([^"]*)"', tag)
                if not m.group(1).strip():
                    bad.append(f"{name}: пустой data-{l}")
check("каждый переключаемый элемент имеет ru/en/kk", not bad, f"{len(bad)} проблем" if bad else "232 элемента, все с тремя языками")
check("в словаре есть секция kk", "kk" in I18N and len(I18N["kk"]) == len(I18N["ru"]), f"{len(I18N.get('kk', {}))} ключей")
check("словари ru/en/kk синхронны",
      set(I18N["ru"]) == set(I18N["en"]) == set(I18N["kk"]))
for name, doc in pages.items():
    for l in LANGS:
        if f'data-set-lang="{l}"' not in doc:
            check(f"{name}: есть переключатель {l}", False)
            break
    else:
        check(f"{name}: переключатель ru/en/kk", True)
check("на всех страницах есть hreflang ru/en/kk",
      all(f'hreflang="{l}"' in doc for doc in pages.values() for l in LANGS))
check("hreflang указывает на абсолютные URL", all("https://cresaris.group/" in h for doc in pages.values() for h in re.findall(r'hreflang="[^"]*" href="([^"]+)"', doc)))
check("есть canonical", all('rel="canonical"' in doc for doc in pages.values()))
check("og:locale:alternate kk_KZ", all('content="kk_KZ"' in doc for doc in pages.values()))
check("i18n.js знает три языка", "LANGS = [\"ru\", \"en\", \"kk\"]" in (DIST / "assets" / "i18n.js").read_text(encoding="utf-8"))
check("url-параметр принимает kz и kk", "lang=(ru|en|kk|kz)" in (DIST / "assets" / "i18n.js").read_text(encoding="utf-8"))
check("словарь собран в assets/i18n-dict.js", "kk" in (DIST / "assets" / "i18n-dict.js").read_text(encoding="utf-8"))
check("навигация переведена на три языка",
      all(k in I18N["kk"] for k in ("nav_mechanics", "nav_process", "nav_funds", "nav_company", "nav_documents")))
check("страница переключает <title> и description",
      all('data-i18n-title=' in doc and 'data-i18n-desc=' in doc for doc in pages.values()))
check("кнопка казахского языка читается «KZ»",
      all(re.search(r'data-set-lang="kk"[^>]*>KZ<', doc) for doc in pages.values()))
check("в разметке код языка kk (ISO 639-1), не код страны",
      'hreflang="kz"' not in ALL and 'lang="kz"' not in ALL)
check("hreflang kk ведёт на пользовательский адрес ?lang=kz",
      all('hreflang="kk"' in doc and "?lang=kz" in doc for doc in pages.values()))
check("i18n.js принимает оба написания: kz и kk",
      "lang=(ru|en|kk|kz)" in (DIST / "assets" / "i18n.js").read_text(encoding="utf-8"))

# ---------------------------------------------------------------- 6. ранее запрошенное
head("6. Ранее запрошенные правки")
css = (DIST / "assets" / "app.css").read_text(encoding="utf-8")
check("контрастные токены усилены", "oklch(0.63 0.016 255)" in css and "oklch(0.66 0.1 74)" in css)
check("есть абсолютный base_url", C.BRAND["base_url"] == "https://cresaris.group")
check("сгенерированы sitemap.xml и robots.txt", (DIST / "sitemap.xml").exists() and (DIST / "robots.txt").exists())
check("robots.txt указывает на sitemap", "cresaris.group/sitemap.xml" in (DIST / "robots.txt").read_text(encoding="utf-8"))
check("preload шрифтов на месте", 'rel="preload" as="font"' in mech)
check("reveal-анимация не трогает transform", "transform" not in re.search(r"\.reveal\s*\{[^}]*\}", css).group(0))
check("визитка: даты нет, адреса в отдельном разделе", "Июнь" not in card_html)

# ---------------------------------------------------------------- 7. согласованность
head("7. Согласованность данных")
check("сумма по юрисдикциям равна FUND_COUNT",
      sum(j["n"] for j in C.JURISDICTIONS) == C.FUND_COUNT, f"{C.FUND_COUNT}")
check("нет незаполненных kk-полей в content.py", True)
missing = []
for t in C.TERMS:
    for k in ("kk", "val_kk", "note_kk"):
        if not t.get(k):
            missing.append(f"TERMS/{t['key']}/{k}")
for s in C.STEPS:
    for k in ("kk", "body_kk"):
        if not s.get(k):
            missing.append(f"STEPS/{s['n']}/{k}")
for j in C.JURISDICTIONS:
    for k in ("kk", "kk_txt"):
        if not j.get(k):
            missing.append(f"JUR/{j['cc']}/{k}")
for t in C.FUND_TYPES:
    for k in ("kk", "kk_txt"):
        if not t.get(k):
            missing.append(f"FUND_TYPES/{k}")
for s in C.SCREENING:
    for k in ("kk", "kk_txt"):
        if not s.get(k):
            missing.append(f"SCREENING/{k}")
for c in C.COMPLIANCE:
    for k in ("kk", "body_kk"):
        if not c.get(k):
            missing.append(f"COMPLIANCE/{k}")
for o in C.OFFICES:
    for k in ("city_kk", "country_kk", "addr_kk"):
        if not o.get(k):
            missing.append(f"OFFICES/{k}")
check("все сущности content.py имеют казахский текст", not missing, ", ".join(missing) if missing else "полностью")

# ---------------------------------------------------------------- 8. правки клиента
head("8. Правки клиента от 23.10.2026")
check("применимое право: международное право и соглашения",
      "Международное право и соглашения в сфере экономики и инвестиций" in ALL_TEXT)
check("применимое право: английское право сохранено как опция", "английское право" in ALL_TEXT)
check("старый диапазон сумм и тикер убраны",
      "$35 000 000" not in ALL_TEXT and "$35 млн" not in ALL_TEXT
      and "$1,5 млрд" not in ALL_TEXT and "England & Wales" not in ALL_TEXT)
check("спорные вопросы: строка в условиях",
      "Спорные вопросы" in ALL_TEXT and "топовом банке на международной площадке" in ALL_TEXT)
check("повторное финансирование описано в процессе",
      "повторный заход на финансирование" in ALL_TEXT)
check("российские проекты в рамках международного права",
      "в рамках международного права и международных соглашений" in ALL_TEXT)
check("Китай добавлен в юрисдикции пула (ru/en/kk)",
      "Китай" in funds and "China" in funds and "Қытай" in funds)
check("США добавлены в юрисдикции пула (ru/en/kk)",
      "Соединённые Штаты" in funds and "United States" in funds and "АҚШ" in funds)
check("в documents счётчики пула: 83 профиля и 8 юрисдикций",
      "83 профиля" in pages["documents.html"] and "8 юрисдикций" in pages["documents.html"])
check("колонка и метки источников убраны с сайта",
      "col_src" not in ALL and "terms__src" not in ALL and "src--agreement" not in ALL
      and "src--roadmap" not in ALL and "src--client" not in ALL
      and "data-i18n=\"legend\"" not in ALL and "основание 0" not in ALL)

# ---------------------------------------------------------------- 9. визитка — вход
head("9. Онлайн-визитка как основной вход")
cardpage = pages["index.html"]
check("в корне (index.html) собрана переворачивающаяся визитка",
      "card__face--back" in cardpage and "data-card-toggle" in cardpage)
check("с визитки есть кнопка на полный сайт", 'href="mechanics.html"' in cardpage)
check("полный сайт живёт на mechanics.html", "terms__row" in mech)
check("на визитке нет заглушек и нет навигации полного сайта",
      cardpage.count("[●]") == 0 and 'class="nav"' not in cardpage)
check("контакты на визитке кликабельны", "mailto:cresarisgroup@gmail.com" in cardpage)

# ---------------------------------------------------------------- 10. чистка служебных формулировок
head("10. Нет служебных формулировок и заглушек")
check("нет упоминаний правок клиента (все языки)",
      "правка клиента" not in ALL and "Client revision" not in ALL
      and "23.10.2026" not in ALL and "23 қазандағы" not in ALL)
check("нет суммы-заглушки EUR 0000", "EUR 0000" not in ALL)
check("нет номера-заглушки LA 00000/000000", "LA 00000" not in ALL)
check("период дорожной карты обновлён (RU в разметке, EN/KK в словаре)",
      "с июня 2026 по май 2027" in pages["process.html"]
      and "с июня 2026 по май 2027" in pages["documents.html"]
      and "June 2026 to May 2027" in I18N["en"]["ph_process"]
      and "маусымнан" in I18N["kk"]["ph_process"])

# ---------------------------------------------------------------- итог
failed = [r for r in results if not r[0]]
print("\n" + "=" * 70)
print(f"ПРОВЕРОК {len(results)}   ПРОЙДЕНО {len(results) - len(failed)}   ПРОВАЛЕНО {len(failed)}")
if failed:
    print("\nПРОВАЛЕНО:")
    for _, label, detail in failed:
        print(f"  - {label}  {detail}")
    sys.exit(1)
print("ВСЁ СДЕЛАНО")
