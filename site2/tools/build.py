# -*- coding: utf-8 -*-
"""Static site generator for CRESARIS GROUP.

No framework, no build dependencies: plain Python -> HTML/CSS/JS.
Content comes from tools/content.py; the numbers are cross-checked against
the source documents by tools/validate.py.
"""
import html
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import content as C  # noqa: E402
import package  # noqa: E402
from i18n_strings import I18N  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "dist"

# Elements written as <span data-ru="X" data-en="Y"></span> must still show
# something when JavaScript is unavailable. Fill the Russian text in.
SPAN_RE = re.compile(
    r'<span(?P<attrs>[^>]*?)data-ru="(?P<ru>[^"]*)"(?P<rest>[^>]*)></span>')

# Every switchable element carries all three languages. The build refuses to
# emit a page where one of them is missing — a half-translated page is worse
# than an untranslated one, because it looks translated.
SPAN_TAG_RE = re.compile(r"<span\b[^>]*>")
LANGS = ("ru", "en", "kk")


def check_langs(doc, page):
    """Report every switchable span that lacks one of the three languages."""
    missing = []
    for tag in SPAN_TAG_RE.findall(doc):
        if "data-ru=" not in tag:
            continue
        for lang in LANGS:
            if f'data-{lang}=' not in tag:
                missing.append(f"{page}: нет data-{lang} — {tag[:110]}")
    return missing


def fill_ru(m):
    ru = m.group("ru")
    if not ru:
        return m.group(0)
    return f'<span{m.group("attrs")}data-ru="{ru}"{m.group("rest")}>{ru}</span>'


def esc(s):
    return html.escape(str(s), quote=True)


def juris_count_spans(j):
    """Fund count per jurisdiction. A jurisdiction with zero screened profiles
    (China) says so honestly instead of showing "0"."""
    if j["n"] > 0:
        ru, en, kk = f"{j['n']} профилей", f"{j['n']} profiles", f"{j['n']} профиль"
    else:
        ru, en, kk = "профили уточняются", "profiles in screening", "профильдер нақтылануда"
    return f'<span data-ru="{esc(ru)}" data-en="{esc(en)}" data-kk="{esc(kk)}"></span>'


def head(page, compact=False):
    """Page shell. The title and description follow the active language —
    the Russian text is the fallback for a browser without JavaScript.

    compact=True is the shareable business card served at the site root:
    no site navigation, the card is the page, and the wordmark plus the
    button under it lead to the full website."""
    base = C.BRAND["base_url"]
    canon = f"{base}/" if page == "card" else f"{base}/{page}.html"
    title = I18N["ru"][f"title_{page}"]
    desc = I18N["ru"][f"desc_{page}"]
    head_html = f"""<!DOCTYPE html>
<html lang="ru" data-lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title data-i18n-title="title_{page}">{esc(title)}</title>
<meta name="description" content="{esc(desc)}" data-i18n-desc="desc_{page}">
<link rel="canonical" href="{esc(canon)}">
<meta property="og:title" content="{esc(title)}" data-i18n-content="title_{page}">
<meta property="og:description" content="{esc(desc)}" data-i18n-content="desc_{page}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(canon)}">
<meta property="og:site_name" content="CRESARIS GROUP">
<meta property="og:locale" content="ru_RU">
<meta property="og:locale:alternate" content="en_GB">
<meta property="og:locale:alternate" content="kk_KZ">
<meta property="og:image" content="{base}/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="CRESARIS GROUP: финансирование проектов от $5 млн / €5 млн и выше через международные фонды">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{base}/assets/og-image.png">
<meta name="theme-color" content="#090e13">
<link rel="alternate" hreflang="ru" href="{esc(canon)}">
<link rel="alternate" hreflang="en" href="{esc(canon)}?lang=en">
<link rel="alternate" hreflang="kk" href="{esc(canon)}?lang=kz">
<link rel="alternate" hreflang="x-default" href="{esc(canon)}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<script>document.documentElement.classList.add("js");</script>
<link rel="preload" as="font" type="font/woff2" href="assets/fonts/ibm-plex-serif-400-cyrillic.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="assets/fonts/ibm-plex-serif-400-latin.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="assets/fonts/ibm-plex-sans-400-cyrillic.woff2" crossorigin>
<link rel="preload" as="font" type="font/woff2" href="assets/fonts/ibm-plex-sans-400-latin.woff2" crossorigin>
<link rel="stylesheet" href="assets/fonts.css">
<link rel="stylesheet" href="assets/app.css">
<script src="assets/i18n-dict.js" defer></script>
<script src="assets/i18n.js" defer></script>
</head>"""
    if compact:
        return head_html + f"""<body>
<a class="skip-link" href="#main" data-i18n="skip">Перейти к содержимому</a>
<div class="grain" aria-hidden="true"></div>
<header class="cardpage__bar">
  <a class="wordmark" href="mechanics.html" aria-label="Cresaris Group — полная версия сайта" data-i18n-aria="full_aria">
    <span class="wordmark__mark" aria-hidden="true">
      <svg viewBox="0 0 44 44" width="44" height="44" focusable="false">
        <path d="M22 2 L40 11 L40 22 L22 31 L4 22 L4 11 Z" fill="none" stroke="currentColor" stroke-width="1.5"/>
        <path d="M22 13 L31 18 L31 25 L22 30 L13 25 L13 18 Z" fill="none" stroke="currentColor" stroke-width="1.5" opacity=".55"/>
        <circle cx="22" cy="22" r="2.6" fill="currentColor"/>
      </svg>
    </span>
    <span class="wordmark__text">
      <span class="wordmark__name">CRESARIS GROUP</span>
      <span class="wordmark__sub mono" data-i18n="tagline">{esc(C.BRAND['tagline_ru'])}</span>
    </span>
  </a>
  <!-- "kz" is the country code and reads better for the visitor, but the
       attribute carries the ISO 639-1 code "kk" (see the i18n module). -->
  <div class="lang" role="group" aria-label="Язык" data-i18n-aria="lang_aria">
    <button type="button" class="lang__btn is-active" data-set-lang="ru" aria-pressed="true">RU</button>
    <button type="button" class="lang__btn" data-set-lang="en" aria-pressed="false">EN</button>
    <button type="button" class="lang__btn" data-set-lang="kk" aria-pressed="false">KZ</button>
  </div>
</header>"""
    return head_html + f"""<body>
<a class="skip-link" href="#main" data-i18n="skip">Перейти к содержимому</a>
<div class="grain" aria-hidden="true"></div>
<header class="masthead">
  <div class="masthead__main">
    <a class="wordmark" href="index.html" aria-label="Cresaris Group — на главную" data-i18n-aria="home_aria">
      <span class="wordmark__mark" aria-hidden="true">
        <svg viewBox="0 0 44 44" width="44" height="44" focusable="false">
          <path d="M22 2 L40 11 L40 22 L22 31 L4 22 L4 11 Z" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <path d="M22 13 L31 18 L31 25 L22 30 L13 25 L13 18 Z" fill="none" stroke="currentColor" stroke-width="1.5" opacity=".55"/>
          <circle cx="22" cy="22" r="2.6" fill="currentColor"/>
        </svg>
      </span>
      <span class="wordmark__text">
        <span class="wordmark__name">CRESARIS GROUP</span>
        <span class="wordmark__sub mono" data-i18n="tagline">{esc(C.BRAND['tagline_ru'])}</span>
      </span>
    </a>
    <button type="button" class="nav-toggle" data-menu-toggle aria-expanded="false" aria-controls="site-nav" data-i18n="menu_open">Меню</button>
    <nav class="nav" id="site-nav" aria-label="Основная навигация" data-i18n-aria="nav_aria">
      <a href="mechanics.html" data-nav="mechanics" data-i18n="nav_mechanics">Механика</a>
      <a href="process.html" data-nav="process" data-i18n="nav_process">Процесс</a>
      <a href="funds.html" data-nav="funds" data-i18n="nav_funds">Фонды</a>
      <a href="company.html" data-nav="company" data-i18n="nav_company">Визитка</a>
      <a href="documents.html" data-nav="documents" data-i18n="nav_documents">Документы</a>
    </nav>
    <div class="lang" role="group" aria-label="Язык" data-i18n-aria="lang_aria">
      <button type="button" class="lang__btn is-active" data-set-lang="ru" aria-pressed="true">RU</button>
      <button type="button" class="lang__btn" data-set-lang="en" aria-pressed="false">EN</button>
      <!-- "kz" is the country code and reads better for the visitor, but the
           attribute and the markup carry the language code "kk" (ISO 639-1):
           the country code is rejected as a language by search engines. -->
      <button type="button" class="lang__btn" data-set-lang="kk" aria-pressed="false">KZ</button>
    </div>
  </div>
</header>
"""


FOOTER = """
<footer class="foot">
  <div class="foot__grid">
    <div class="foot__col">
      <div class="foot__mark">CRESARIS GROUP</div>
      <p class="foot__desc" data-i18n="descriptor">""" + esc(C.BRAND["descriptor_ru"]) + """</p>
    </div>
    <div class="foot__col">
      <h2 class="foot__h" data-i18n="foot_office">Офис</h2>
      <p class="mono foot__mono" data-i18n="cities">""" + esc(C.BRAND["cities_ru"]) + """</p>
    </div>
    <div class="foot__col">
      <h2 class="foot__h" data-i18n="foot_docs">Документы</h2>
      <a class="foot__link" href="documents.html" data-i18n="foot_docs_link">Соглашение и дорожная карта</a>
      <a class="foot__link" href="company.html" data-i18n="foot_card_link">Онлайн-визитка</a>
    </div>
    <div class="foot__col">
      <h2 class="foot__h" data-i18n="foot_legal">Правовая оговорка</h2>
      <p class="foot__note" data-i18n="foot_legal_text">Материалы носят исключительно информационный характер, не являются публичной офертой, инвестиционной рекомендацией или предложением финансовых услуг. Решение о финансировании принимает инвестор и компетентный орган получателя.</p>
    </div>
  </div>
  <div class="foot__rule"></div>
</footer>
</body>
</html>
"""


def lang_pairs(pairs):
    """Emit <span data-ru data-en> so JS can swap without duplicating markup."""
    ru, en = pairs
    return f'<span data-ru="{esc(ru)}" data-en="{esc(en)}"></span>'


def build_index():
    terms_rows = "\n".join(
        f"""        <tr class="terms__row">
          <th scope="row" class="terms__k"><span data-ru="{esc(t['ru'])}" data-en="{esc(t['en'])}" data-kk="{esc(t['kk'])}"></span></th>
          <td class="terms__v"><span class="terms__val" data-ru="{esc(t['val_ru'])}" data-en="{esc(t['val_en'])}" data-kk="{esc(t['val_kk'])}"></span></td>
          <td class="terms__note"><span data-ru="{esc(t['note_ru'])}" data-en="{esc(t['note_en'])}" data-kk="{esc(t['note_kk'])}"></span></td>
        </tr>""" for t in C.TERMS)

    steps = "\n".join(
        f"""      <li class="step reveal">
        <span class="step__n mono">{esc(s['n'])}</span>
        <div class="step__body">
          <h3 class="step__t"><span data-ru="{esc(s['ru'])}" data-en="{esc(s['en'])}" data-kk="{esc(s['kk'])}"></span></h3>
          <p class="step__p"><span data-ru="{esc(s['body_ru'])}" data-en="{esc(s['body_en'])}" data-kk="{esc(s['body_kk'])}"></span></p>
        </div>
      </li>""" for s in C.STEPS)

    comp = "\n".join(
        f"""      <article class="ccard reveal">
        <h3 class="ccard__t"><span data-ru="{esc(c['ru'])}" data-en="{esc(c['en'])}" data-kk="{esc(c['kk'])}"></span></h3>
        <p class="ccard__b"><span data-ru="{esc(c['body_ru'])}" data-en="{esc(c['body_en'])}" data-kk="{esc(c['body_kk'])}"></span></p>
      </article>""" for c in C.COMPLIANCE)

    # Mixed sample of jurisdictions for the landing page
    preview = "\n".join(
        f"""        <li class="chip reveal">
          <span class="chip__name" data-ru="{esc(j['ru'])}" data-en="{esc(j['en'])}" data-kk="{esc(j['kk'])}">{esc(j['ru'])}</span>
          <span class="chip__meta mono"><span class="chip__flag" data-cc="{esc(j['cc'])}">{esc(j['cc'])}</span> {juris_count_spans(j)}</span>
        </li>""" for j in C.JURISDICTIONS)

    prio_count = len(C.JURISDICTIONS)

    about_points = "\n".join(
        f"""        <article class="note reveal">
          <h3 class="note__t"><span data-ru="{esc(p['title_ru'])}" data-en="{esc(p['title_en'])}" data-kk="{esc(p['title_kk'])}"></span></h3>
          <p class="note__b"><span data-ru="{esc(p['body_ru'])}" data-en="{esc(p['body_en'])}" data-kk="{esc(p['body_kk'])}"></span></p>
        </article>""" for p in C.ABOUT_POINTS)

    def _team_list(items):
        return "\n".join(f'            <li>{esc(i)}</li>' for i in items)

    team_unis = _team_list(C.TEAM_UNIVERSITIES)
    team_companies = _team_list(C.TEAM_COMPANIES)
    team_quals = _team_list(C.TEAM_QUALIFICATIONS)

    body = f"""
<main id="main">
  <section class="hero">
    <div class="hero__grid">
      <div class="hero__left">
        <p class="hero__eyebrow mono" data-i18n="hero_eyebrow">Путь капитала: фонд → структура → проект</p>
        <h1 class="hero__h1">
          <span class="hero__line" data-ru="Финансирование проектов" data-en="Project financing" data-kk="Жобаларды қаржыландыру"></span>
          <span class="hero__line hero__line--accent" data-ru="от $5 млн / €5 млн и выше" data-en="from $5m / €5m and above" data-kk="5 млн $/€ және одан жоғары"></span>
          <span class="hero__line" data-ru="через международные фонды" data-en="through international funds" data-kk="халықаралық қорлар арқылы"></span>
        </h1>
        <p class="hero__lead" data-i18n="hero_lead">Мы не кредитуем и не инвестируем за свой счёт. Мы собираем капитал из пула проверенных управляющих и фондов и приводим его к конкретному российскому проекту: структура, договор, транши, сопровождение.</p>
        <div class="hero__cta">
          <a class="btn btn--solid" href="company.html"><span data-ru="Онлайн-визитка" data-en="Company card" data-kk="Онлайн-визитка"></span></a>
          <a class="btn btn--ghost" href="process.html"><span data-ru="Как это работает" data-en="How it works" data-kk="Қалай жұмыс істейді"></span></a>
        </div>
      </div>
      <div class="hero__right">
        <div class="deal reveal">
          <div class="deal__head">
            <span class="mono">UNSECURED TARGETED INVESTMENT AGREEMENT</span>
            <span class="mono deal__no">PRIVATE &amp; CONFIDENTIAL</span>
          </div>
          <dl class="deal__grid">
            <div><dt data-ru="Сумма" data-en="Amount" data-kk="Сома"></dt><dd class="mono" data-ru="от $5 млн / €5 млн" data-en="from $5m / €5m" data-kk="5 млн $/€ және одан жоғары">от $5 млн / €5 млн</dd></div>
            <div><dt data-ru="Транши" data-en="Tranches" data-kk="Транштар"></dt><dd class="mono">6</dd></div>
            <div><dt data-ru="Ставка" data-en="Rate" data-kk="Пайыз"></dt><dd class="mono">6,50%–8,00%</dd></div>
            <div><dt data-ru="Срок" data-en="Term" data-kk="Мерзім"></dt><dd class="mono">3–5 лет</dd></div>
          </dl>
          <p class="deal__note" data-i18n="deal_note">Проект соглашения: все параметры — предмет переговоров и подписываемого договора.</p>
        </div>
      </div>
    </div>
    <div class="hero__ticker" aria-hidden="true">
      <div class="ticker__track">
        <span>$5 000 000+</span><span>·</span><span>€5 000 000+</span><span>·</span><span>AIFC</span><span>·</span><span>AFSA</span><span>·</span><span>Actual/365</span><span>·</span><span data-ru="6 × транш" data-en="6 × tranches" data-kk="6 × транш">6 × транш</span><span>·</span><span>6,50%–8,00%</span><span>·</span><span data-ru="3–5 лет" data-en="3–5 yrs" data-kk="3–5 жыл">3–5 лет</span><span>·</span><span data-ru="Международное право" data-en="International law" data-kk="Халықаралық құқық">Международное право</span><span>·</span>
        <span>$5 000 000+</span><span>·</span><span>€5 000 000+</span><span>·</span><span>AIFC</span><span>·</span><span>AFSA</span><span>·</span><span>Actual/365</span><span>·</span><span data-ru="6 × транш" data-en="6 × tranches" data-kk="6 × транш">6 × транш</span><span>·</span><span>6,50%–8,00%</span><span>·</span><span data-ru="3–5 лет" data-en="3–5 yrs" data-kk="3–5 жыл">3–5 лет</span><span>·</span><span data-ru="Международное право" data-en="International law" data-kk="Халықаралық құқық">Международное право</span><span>·</span>
      </div>
    </div>
  </section>

  <section class="section" id="terms">
    <div class="section__head">
      <span class="mono section__idx">01</span>
      <h2 class="section__h" data-i18n="terms_h">Механика сделки</h2>
      <p class="section__sub" data-i18n="terms_sub">Параметры взяты из документов-оснований: проект инвестиционного соглашения и дорожной карты финансирования. Буква в букву, с указанием источника.</p>
    </div>
    <div class="table-wrap" tabindex="0" role="region" aria-label="Таблица условий" data-i18n-aria="terms_region">
      <table class="terms">
        <caption class="visually-hidden" data-i18n="terms_caption">Ключевые условия финансирования</caption>
        <thead>
          <tr>
            <th scope="col" data-i18n="col_param">Параметр</th>
            <th scope="col" data-i18n="col_value">Значение</th>
            <th scope="col" data-i18n="col_note">Комментарий</th>
          </tr>
        </thead>
        <tbody>
{terms_rows}
        </tbody>
      </table>
    </div>
  </section>

  <section class="section section--dark" id="pool">
    <div class="section__head">
      <span class="mono section__idx">02</span>
      <h2 class="section__h" data-i18n="pool_h">Пул источников капитала</h2>
      <p class="section__sub" data-i18n="pool_sub">—</p>
    </div>
    <div class="poolstats">
      <div class="poolstat reveal"><span class="poolstat__n mono">{C.FUND_COUNT}</span><span class="poolstat__l" data-ru="профилей фондов в пуле" data-en="fund profiles in the pool" data-kk="пулдағы қор профилі"></span></div>
      <div class="poolstat reveal"><span class="poolstat__n mono">{len(C.JURISDICTIONS)}</span><span class="poolstat__l" data-ru="юрисдикции" data-en="jurisdictions" data-kk="юрисдикция"></span></div>
      <div class="poolstat reveal"><span class="poolstat__n mono">{len(C.FUND_TYPES)}</span><span class="poolstat__l" data-ru="типов мандатов" data-en="mandate types" data-kk="мандат түрі"></span></div>
      <div class="poolstat reveal"><span class="poolstat__n mono">68</span><span class="poolstat__l" data-ru="управляющих в AIFC" data-en="managers registered in AIFC" data-kk="AIFC-де тіркелген басқарушылар"></span></div>
    </div>
    <ul class="chips">
{preview}
    </ul>
    <a class="btn btn--solid" href="funds.html"><span data-ru="Международные фонды: пул и отбор" data-en="International funds: the pool and the screening" data-kk="Халықаралық қорлар: пул және іріктеу">Международные фонды: пул и отбор</span></a>
  </section>

  <section class="section" id="process">
    <div class="section__head">
      <span class="mono section__idx">03</span>
      <h2 class="section__h" data-i18n="process_h">Процесс</h2>
      <p class="section__sub" data-i18n="process_sub">Десять шагов дорожной карты: от анализа документов проекта до закрытия сделки. Для российских проектов разрабатывается отдельный рабочий план с учётом требований ЦБ РФ и законодательства о налогах и валюте.</p>
    </div>
    <ol class="steps">
{steps}
    </ol>
    <a class="btn btn--ghost" href="process.html"><span data-ru="Полный разбор процесса" data-en="Full process breakdown" data-kk="Процестің толық талдауы">Полный разбор процесса</span></a>
  </section>

  <section class="section section--dark" id="compliance">
    <div class="section__head">
      <span class="mono section__idx">04</span>
      <h2 class="section__h" data-i18n="comp_h">Оговорки, без которых нельзя</h2>
      <p class="section__sub" data-i18n="comp_sub">Часть этих пунктов прямо следует из текста соглашения, часть — из финансовой и комплаенс-реальности сделки такого типа. Мы выносим их на первый план, а не в подвал.</p>
    </div>
    <div class="ccards">
{comp}
    </div>
  </section>

  <section class="section" id="about">
    <div class="section__head">
      <span class="mono section__idx">05</span>
      <h2 class="section__h" data-i18n="about_h">О нас</h2>
      <p class="section__sub" data-i18n="about_sub">Кто мы, что структурируем и на каких принципах работаем.</p>
    </div>
    <p class="about-lead"><span data-ru="{esc(C.ABOUT_LEAD['ru'])}" data-en="{esc(C.ABOUT_LEAD['en'])}" data-kk="{esc(C.ABOUT_LEAD['kk'])}"></span></p>
    <div class="notes about-points">
{about_points}
    </div>
    <div class="note reveal team-note">
      <h3 class="note__t" data-i18n="team_h">Команда</h3>
      <p class="note__b"><span data-ru="{esc(C.TEAM['ru'])}" data-en="{esc(C.TEAM['en'])}" data-kk="{esc(C.TEAM['kk'])}"></span></p>
      <div class="team-cols">
        <div class="team-col">
          <h4 class="team-col__h"><span data-ru="Образование" data-en="Education" data-kk="Білім"></span></h4>
          <ul class="team-list">
{team_unis}
          </ul>
        </div>
        <div class="team-col">
          <h4 class="team-col__h"><span data-ru="Опыт работы" data-en="Experience" data-kk="Жұмыс тәжірибесі"></span></h4>
          <ul class="team-list">
{team_companies}
          </ul>
        </div>
        <div class="team-col">
          <h4 class="team-col__h"><span data-ru="Квалификации и степени" data-en="Qualifications and degrees" data-kk="Біліктілік пен дәрежелер"></span></h4>
          <ul class="team-list">
{team_quals}
          </ul>
        </div>
      </div>
    </div>
  </section>

  <section class="section" id="cta">
    <div class="cta">
      <div class="cta__copy">
        <h2 class="cta__h" data-ru="Нужен капитал под проект?" data-en="Need capital for a project?" data-kk="Жобаға капитал керек пе?"></h2>
        <p class="cta__p" data-ru="Отправьте тизер: суть проекта, сумма, срок, обеспечение. Мы отвечаем, вписывается ли проект в параметры пула, и если да — собираем структуру и список подходящих фондов." data-en="Send a teaser: the project, the amount, the term, the security. We reply with a view on whether the project fits the pool parameters and, if so, assemble the structure and a shortlist of funds." data-kk="Тизер жіберіңіз: жобаның мәні, сома, мерзім, кепіл. Біз жоба пул параметрлеріне сәйкес келеді ме деп жауап береміз; егер сәйкес келсе — құрылым мен қолайлы қорлар тізімін жинаймыз."></p>
      </div>
      <div class="cta__actions">
        <a class="btn btn--solid btn--lg" href="company.html"><span data-ru="Контакты и реквизиты" data-en="Contacts and details" data-kk="Байланыс және деректер"></span></a>
        <a class="btn btn--ghost btn--lg" href="documents.html"><span data-ru="Документы" data-en="Documents" data-kk="Құжаттар"></span></a>
      </div>
    </div>
  </section>
</main>
"""
    return body


def build_process():
    steps = "\n".join(
        f"""      <li class="step step--lg reveal">
        <span class="step__n mono">{esc(s['n'])}</span>
        <div class="step__body">
          <h2 class="step__t"><span data-ru="{esc(s['ru'])}" data-en="{esc(s['en'])}" data-kk="{esc(s['kk'])}"></span></h2>
          <p class="step__p"><span data-ru="{esc(s['body_ru'])}" data-en="{esc(s['body_en'])}" data-kk="{esc(s['body_kk'])}"></span></p>
        </div>
      </li>""" for s in C.STEPS)
    aifc_acts = "\n".join(
        f'          <li><span data-ru="{esc(a)}" data-en="{esc(b)}" data-kk="{esc(c)}"></span></li>'
        for a, b, c in zip(C.AIFC["activities_ru"], C.AIFC["activities_en"], C.AIFC["activities_kk"]))
    return f"""
<main id="main">
  <section class="pagehead">
    <p class="pagehead__eyebrow mono" data-i18n="ph_process">Road Map for Investment · {esc(C.BRAND['period_ru'])}</p>
    <h1 class="pagehead__h" data-ru="Процесс: десять шагов" data-en="Process: ten steps" data-kk="Процесс: он қадам">Процесс: десять шагов</h1>
    <p class="pagehead__lead" data-i18n="ph_process_lead">Стратегия инвестиционного финансирования проектов от $5 млн / €5 млн и выше: от анализа документов проекта до закрытия сделки. Каждый шаг ниже воспроизводит формулировки дорожной карты.</p>
  </section>

  <section class="section">
    <ol class="steps steps--full">
{steps}
    </ol>
  </section>

  <section class="section section--dark" id="aifc">
    <div class="section__head">
      <span class="mono section__idx">A</span>
      <h2 class="section__h" data-i18n="aifc_h">AIFC как инфраструктура</h2>
    </div>
    <div class="aifc">
      <div class="aifc__stats">
        <div class="poolstat reveal"><span class="poolstat__n mono">{esc(C.AIFC['managers_ru'])}</span><span class="poolstat__l" data-ru="управляющих фондами и активами" data-en="fund and asset managers" data-kk="қор мен активтер басқарушылары"></span></div>
        <div class="poolstat reveal"><span class="poolstat__n mono">{esc(C.AIFC['aum_ru'])}</span><span class="poolstat__l" data-ru="активов под управлением" data-en="assets under management" data-kk="басқарудағы активтер"></span></div>
      </div>
      <div class="aifc__text">
        <p data-ru="{esc(C.AIFC['text_ru'])}" data-en="{esc(C.AIFC['text_en'])}" data-kk="{esc(C.AIFC['text_kk'])}"></p>
        <p class="aifc__note mono" data-ru="{esc(C.AIFC['asof_ru'])}" data-en="{esc(C.AIFC['asof_en'])}" data-kk="{esc(C.AIFC['asof_kk'])}"></p>
        <h3 class="aifc__h" data-i18n="aifc_perm">Разрешённые виды деятельности</h3>
        <ul class="aifc__list">
{aifc_acts}
        </ul>
      </div>
    </div>
  </section>
</main>
"""


def build_funds():
    juris = "\n".join(
        f"""        <article class="jur reveal">
          <p class="jur__cc mono" data-cc="{esc(j['cc'])}">{esc(j['cc'])}</p>
          <h3 class="jur__t"><span data-ru="{esc(j['ru'])}" data-en="{esc(j['en'])}" data-kk="{esc(j['kk'])}">{esc(j['ru'])}</span></h3>
          <p class="jur__n mono">{juris_count_spans(j)}</p>
          <p class="jur__b"><span data-ru="{esc(j['ru_txt'])}" data-en="{esc(j['en_txt'])}" data-kk="{esc(j['kk_txt'])}">{esc(j['ru_txt'])}</span></p>
        </article>""" for j in C.JURISDICTIONS)

    types = "\n".join(
        f"""        <article class="ftype reveal">
          <h3 class="ftype__t"><span data-ru="{esc(t['ru'])}" data-en="{esc(t['en'])}" data-kk="{esc(t['kk'])}">{esc(t['ru'])}</span></h3>
          <p class="ftype__b"><span data-ru="{esc(t['ru_txt'])}" data-en="{esc(t['en_txt'])}" data-kk="{esc(t['kk_txt'])}">{esc(t['ru_txt'])}</span></p>
        </article>""" for t in C.FUND_TYPES)

    screen = "\n".join(
        f"""        <li class="scr reveal">
          <span class="scr__n mono">{i:02d}</span>
          <div>
            <h3 class="scr__t"><span data-ru="{esc(s['ru'])}" data-en="{esc(s['en'])}" data-kk="{esc(s['kk'])}">{esc(s['ru'])}</span></h3>
            <p class="scr__b"><span data-ru="{esc(s['ru_txt'])}" data-en="{esc(s['en_txt'])}" data-kk="{esc(s['kk_txt'])}">{esc(s['ru_txt'])}</span></p>
          </div>
        </li>""" for i, s in enumerate(C.SCREENING, start=1))

    return f"""
<main id="main">
  <section class="pagehead">
    <p class="pagehead__eyebrow mono" data-i18n="ph_funds">Источники капитала</p>
    <h1 class="pagehead__h" data-ru="Международные фонды" data-en="International funds" data-kk="Халықаралық қорлар">Международные фонды</h1>
    <p class="pagehead__lead" data-i18n="ph_funds_lead">Источник капитала — не один инвестор, а международный пул фондов: управляющие активами, суверенные фонды, прямые инвестиции, брокеры и альтернативные стратегии. Мы работаем с пулом, отобранным по лицензии, мандату и юрисдикции; названия и контакты контрагентов не публикуются.</p>
  </section>

  <section class="section">
    <div class="section__head">
      <span class="mono section__idx">01</span>
      <h2 class="section__h" data-i18n="jur_h">Юрисдикции пула</h2>
      <p class="section__sub" data-i18n="jur_sub">Семь рынков, в которых сформирован пул. География определяет не только валюту, но и то, как проходит платёж и какие требования предъявляет регулятор получателя.</p>
    </div>
    <div class="jurs">
{juris}
    </div>
  </section>

  <section class="section section--dark">
    <div class="section__head">
      <span class="mono section__idx">02</span>
      <h2 class="section__h" data-i18n="types_h">Типы фондов в пуле</h2>
      <p class="section__sub" data-i18n="types_sub">Пул неоднороден по мандатам: под разные проекты нужны разные типы капитала и разная структура участия.</p>
    </div>
    <div class="ftypes">
{types}
    </div>
  </section>

  <section class="section">
    <div class="section__head">
      <span class="mono section__idx">03</span>
      <h2 class="section__h" data-i18n="scr_h">Как отбирается фонд</h2>
      <p class="section__sub" data-i18n="scr_sub">Отбор идёт до первого контакта с проектом. Ниже — четыре проверки, которые проходит каждый фонд в пуле.</p>
    </div>
    <ol class="scrs">
{screen}
    </ol>
  </section>

  <section class="section section--dark">
    <div class="section__head">
      <span class="mono section__idx">04</span>
      <h2 class="section__h" data-i18n="disc_h">Границы раскрытия</h2>
    </div>
    <div class="notes">
      <article class="note reveal">
        <h3 class="note__t" data-ru="Названия не публикуются" data-en="Names are not published" data-kk="Атаулары жарияланбайды"></h3>
        <p class="note__b" data-ru="Мы не раскрываем перечень фондов пула: нахождение в пуле не означает согласие конкретного фонда работать с российскими активами или с европейским капиталом. Такой список устаревает быстрее, чем меняется лицензионный статус." data-en="We do not disclose the pool by name: being in the pool does not mean a given fund agrees to work with Russian assets or with European capital. Such a list goes stale faster than licensing status changes." data-kk="Біз пул құрамын жарияламаймыз: пулда болуы нақты қордың ресейлік активтермен немесе еуропалық капиталмен жұмыс істеуге келіскенін білдірмейді. Мұндай тізім лицензия мәртебесі өзгерткеннен тезірек ескереді."></p>
      </article>
      <article class="note reveal">
        <h3 class="note__t" data-ru="Шорт-лист — по запросу" data-en="Shortlist on request" data-kk="Қысқа тізім — сұрау бойынша"></h3>
        <p class="note__b" data-ru="Под конкретный проект мы формируем короткий список юрисдикций и типов фондов, готовых рассмотреть структуру, — с указанием того, что именно требует проверки по каждому кандидату." data-en="For a specific project we produce a shortlist of jurisdictions and fund types able to consider the structure, with a note on what needs verifying for each candidate." data-kk="Нақты жоба бойынша біз құрылымды қарауға дай юрисдикциялар мен қор түрлерінің қысқа тізімін жасаймыз — әр үмісден қандай тексеру қажет екенін көрсете отырып."></p>
      </article>
      <article class="note reveal">
        <h3 class="note__t" data-ru="Проверка обязательна" data-en="Verification is mandatory" data-kk="Тексеру міндетті"></h3>
        <p class="note__b" data-ru="Лицензии, юридическое лицо и допустимость операций проверяются в публичных реестрах регуляторов по каждому кейсу. Наличие офиса в стране или красивый сайт не являются подтверждением допустимости." data-en="Licences, the legal entity and eligibility are verified in regulator public registers case by case. An office in the country or a polished website is not evidence of eligibility." data-kk="Лицензиялар, заңды тұлға және операциялардың жарамдылығы әр кейс бойынша реттеушілердің ашық тізімдерінде тексеріледі. Елде кеңше болуы немесе әдемі сайт жарамдылықтың дәлелі емес."></p>
      </article>
    </div>
  </section>
</main>
"""


def build_company():
    about_points = "\n".join(
        f"""        <article class="note reveal">
          <h3 class="note__t"><span data-ru="{esc(p['title_ru'])}" data-en="{esc(p['title_en'])}" data-kk="{esc(p['title_kk'])}"></span></h3>
          <p class="note__b"><span data-ru="{esc(p['body_ru'])}" data-en="{esc(p['body_en'])}" data-kk="{esc(p['body_kk'])}"></span></p>
        </article>""" for p in C.ABOUT_POINTS)

    def _list(items):
        return "\n".join(f'            <li>{esc(i)}</li>' for i in items)

    team_unis = _list(C.TEAM_UNIVERSITIES)
    team_companies = _list(C.TEAM_COMPANIES)
    team_quals = _list(C.TEAM_QUALIFICATIONS)

    offices = "\n".join(
        f"""      <article class="office reveal">
        <p class="office__code mono">{esc(o['code'])}</p>
        <h3 class="office__city"><span data-ru="{esc(o['city_ru'])}" data-en="{esc(o['city_en'])}" data-kk="{esc(o['city_kk'])}">{esc(o['city_ru'])}</span></h3>
        <p class="office__country"><span data-ru="{esc(o['country_ru'])}" data-en="{esc(o['country_en'])}" data-kk="{esc(o['country_kk'])}">{esc(o['country_ru'])}</span></p>
        <address class="office__addr"><span data-ru="{esc(o['addr_ru'])}" data-en="{esc(o['addr_en'])}" data-kk="{esc(o['addr_kk'])}">{esc(o['addr_ru'])}</span></address>
      </article>""" for o in C.OFFICES)

    rows = "\n".join(
        f"""      <div class="kv reveal">
        <dt class="kv__k mono"><span data-ru="{esc(k_ru)}" data-en="{esc(k_en)}" data-kk="{esc(k_kk)}"></span></dt>
        <dd class="kv__v"><span data-ru="{esc(v_ru)}" data-en="{esc(v_en)}" data-kk="{esc(v_kk)}"></span></dd>
      </div>""" for k_ru, k_en, k_kk, v_ru, v_en, v_kk in [
        ("Юридическое лицо", "Legal entity", "Заңды тұлға", C.COMPANY["legal_name_ru"], C.COMPANY["legal_name_en"], C.COMPANY["legal_name_kk"]),
        ("Организационно-правовая форма", "Legal form", "Ұйымдық-құқықтық нұсқа", C.COMPANY["entity_ru"], C.COMPANY["entity_en"], C.COMPANY["entity_kk"]),
        ("Юрисдикция", "Jurisdiction", "Юрисдикция", C.COMPANY["jurisdiction_ru"], C.COMPANY["jurisdiction_en"], C.COMPANY["jurisdiction_kk"]),
        ("Адрес", "Address", "Мекенжай", C.COMPANY["address_ru"], C.COMPANY["address_en"], C.COMPANY["address_kk"]),
        ("Офисы", "Offices", "Кеңселер", "Астана · Лондон", "Astana · London", "Астана · Лондон"),
        ("Лицензии", "Licences", "Лицензиялар", C.COMPANY["licence_ru"], C.COMPANY["licence_en"], C.COMPANY["licence_kk"]),
        ("Роль в сделке", "Role in the transaction", "Мәміледегі рөлі", C.COMPANY["role_ru"], C.COMPANY["role_en"], C.COMPANY["role_kk"]),
        ("Сайт", "Website", "Веб-сайт", C.COMPANY["web_ru"], C.COMPANY["web_en"], C.COMPANY["web_kk"]),
        ("Часы работы", "Hours", "Жұмыс уақыты", C.COMPANY["hours_ru"], C.COMPANY["hours_en"], C.COMPANY["hours_kk"]),
        ("Языки", "Languages", "Тілдер", C.COMPANY["languages_ru"], C.COMPANY["languages_en"], C.COMPANY["languages_kk"]),
    ])
    email_row = f"""      <div class="kv reveal">
        <dt class="kv__k mono"><span data-ru="Почта" data-en="Email" data-kk="Электрондық пошта"></span></dt>
        <dd class="kv__v"><a href="mailto:{esc(C.COMPANY['email_ru'])}">{esc(C.COMPANY['email_ru'])}</a></dd>
      </div>"""
    rows = rows + "\n" + email_row
    return f"""
<main id="main">
  <section class="pagehead pagehead--card">
    <p class="pagehead__eyebrow mono" data-i18n="ph_company">Company card · {esc(C.BRAND['cities_ru'])}</p>
    <h1 class="pagehead__h" data-ru="Онлайн-визитка" data-en="Online company card" data-kk="Онлайн-визитка">Онлайн-визитка</h1>
    <p class="pagehead__lead" data-i18n="ph_company_lead">Постоянный адрес компании: реквизиты, роль в структуре, лицензии, контакты и то, что должно быть видно контрагенту до первого письма.</p>
  </section>

  <section class="section">
    <div class="cardwrap">
      <div class="card">
        <div class="card__face card__face--front">
          <div class="card__top">
            <span class="card__brand">CRESARIS GROUP</span>
            <span class="mono card__conf">{esc(C.BRAND['confidential_ru'])}</span>
          </div>
          <div class="card__mid">
            <p class="card__role" data-ru="Инвестиционное финансирование · Структурирование" data-en="Investment financing · Structuring" data-kk="Инвестициялық қаржыландыру · Құрылымдау"></p>
            <p class="card__cities mono" data-ru="Лондон · Астана" data-en="London · Astana" data-kk="Лондон · Астана"></p>
          </div>
          <div class="card__contacts mono">
            <span><b>E</b> <a href="mailto:{esc(C.COMPANY['email_ru'])}">{esc(C.COMPANY['email_ru'])}</a></span>
            <span><b>W</b> {esc(C.COMPANY['web_ru'])}</span>
          </div>
        </div>
        <div class="card__face card__face--back">
          <div class="card__top">
            <span class="mono" data-ru="{esc(C.BRAND['cities_ru'])}" data-en="{esc(C.BRAND['cities_en'])}" data-kk="{esc(C.BRAND['cities_kk'])}">{esc(C.BRAND['cities_ru'])}</span>
            <span class="mono" data-ru="AIFC · City of London" data-en="AIFC · City of London" data-kk="AIFC · Лондон Сити">AIFC · City of London</span>
          </div>
          <dl class="card__kv">
            <div><dt class="mono">E</dt><dd><a href="mailto:{esc(C.COMPANY['email_ru'])}">{esc(C.COMPANY['email_ru'])}</a></dd></div>
            <div><dt class="mono">L</dt><dd><span data-ru="по запросу" data-en="on request" data-kk="сұрау бойынша">по запросу</span></dd></div>
            <div><dt class="mono">T</dt><dd><span data-ru="Команда на стыке международных финансов, структурирования, права и комплаенса" data-en="Team at the intersection of international finance, structuring, law and compliance" data-kk="Халықаралық қаржы, құрылымдау, құқық және комплайенс түйісу нүктесіндегі команда"></span></dd></div>
          </dl>
          <div class="card__bottom mono">
            <span data-ru="{esc(C.COMPANY['updated_ru'])}" data-en="{esc(C.COMPANY['updated_en'])}" data-kk="{esc(C.COMPANY['updated_kk'])}">{esc(C.COMPANY['updated_ru'])}</span>
          </div>
        </div>
      </div>
      <div class="cardwrap__bar">
        <button type="button" class="card__toggle" data-card-toggle aria-pressed="false" data-ru="Показать оборот" data-en="Show reverse" data-kk="Артқы жағын көрсету">Показать оборот</button>
        <p class="cardwrap__note" data-i18n="card_flip_note">Карточка переворачивается по наведению. Обе стороны содержат только подтверждённые сведения.</p>
      </div>
    </div>
  </section>

  <section class="section" id="about">
    <div class="section__head">
      <span class="mono section__idx">01</span>
      <h2 class="section__h" data-i18n="about_h">О нас</h2>
      <p class="section__sub" data-i18n="about_sub">Кто мы, что структурируем и на каких принципах работаем.</p>
    </div>
    <p class="about-lead"><span data-ru="{esc(C.ABOUT_LEAD['ru'])}" data-en="{esc(C.ABOUT_LEAD['en'])}" data-kk="{esc(C.ABOUT_LEAD['kk'])}"></span></p>
    <div class="notes about-points">
{about_points}
    </div>
    <div class="note reveal team-note">
      <h3 class="note__t" data-i18n="team_h">Команда</h3>
      <p class="note__b"><span data-ru="{esc(C.TEAM['ru'])}" data-en="{esc(C.TEAM['en'])}" data-kk="{esc(C.TEAM['kk'])}"></span></p>
      <div class="team-cols">
        <div class="team-col">
          <h4 class="team-col__h"><span data-ru="Образование" data-en="Education" data-kk="Білім"></span></h4>
          <ul class="team-list">
{team_unis}
          </ul>
        </div>
        <div class="team-col">
          <h4 class="team-col__h"><span data-ru="Опыт работы" data-en="Experience" data-kk="Жұмыс тәжірибесі"></span></h4>
          <ul class="team-list">
{team_companies}
          </ul>
        </div>
        <div class="team-col">
          <h4 class="team-col__h"><span data-ru="Квалификации и степени" data-en="Qualifications and degrees" data-kk="Біліктілік пен дәрежелер"></span></h4>
          <ul class="team-list">
{team_quals}
          </ul>
        </div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="section__head">
      <span class="mono section__idx">02</span>
      <h2 class="section__h" data-i18n="offices_h">Офисы</h2>
      <p class="section__sub" data-i18n="offices_sub">Два юридических адреса: международный финансовый центр в Астане и офис в Сити Лондона.</p>
    </div>
    <div class="offices">
{offices}
    </div>
  </section>

  <section class="section">
    <div class="section__head">
      <span class="mono section__idx">03</span>
      <h2 class="section__h" data-i18n="card_h">Реквизиты</h2>
    </div>
    <dl class="kvs">
{rows}
    </dl>
  </section>

  <section class="section section--dark">
    <div class="section__head">
      <span class="mono section__idx">04</span>
      <h2 class="section__h" data-i18n="card_note_h">Как читать эту визитку</h2>
    </div>
    <div class="notes">
      <article class="note reveal">
        <h3 class="note__t" data-ru="Реквизиты — по данным клиента" data-en="Details — as provided by the client" data-kk="Деректер — клиенттің мәліметтері бойынша">Реквизиты — по данным клиента</h3>
        <p class="note__b" data-ru="Реквизиты и контакты приведены по данным клиента. Регистрационный номер не публикуется; лицензионный статус — по запросу." data-en="The details and contacts are given as provided by the client. The registration number is not published; the licence status is available on request." data-kk="Деректер мен байланыс клиенттің мәліметтері бойынша келтірілген. Тіркеу нөмірі жарияланбайды; лицензиялық мәртебе — сұрау бойынша."></p>
      </article>
      <article class="note reveal">
        <h3 class="note__t" data-ru="Роль раскрыта прямо" data-en="The role is stated plainly" data-kk="Рөль ашық айтылған"></h3>
        <p class="note__b" data-ru="Мы организатор и сопровождающий, а не кредитор и не банк. Это определяет, какие обязанности и риски несёт компания, и написано в тексте соглашения, а не спрятано в мелкий шрифт." data-en="We are the originator and transaction agent, not a lender and not a bank. That determines which duties and risks the company carries, and it is written into the agreement rather than buried in fine print." data-kk="Біз — ұйымдастырушы және жүргізуші, несие беруші емес және банк емес. Бұл компанияның қандай міндеттер мен тәуекелдер көршітетін айқындайды және оны келіссөз мәтініне жазылған, ұсақ шрифтке тықилған емес."></p>
      </article>
      <article class="note reveal">
        <h3 class="note__t" data-ru="Карточка — рабочий инструмент" data-en="The card is a working tool" data-kk="Карточка — жұмыс құралы"></h3>
        <p class="note__b" data-ru="Страница версионируется вместе с документами: при смене реквизитов, лицензий или условий обновляется и карточка, и раздел «Документы», и пул фондов." data-en="The page is versioned with the documents: when details, licences or terms change, the card, the documents section and the fund pool are updated together." data-kk="Бет құжаттармен бірге нұсқаланды: деректер, лицензиялар немесе шарттар өзгергенде карточка да, «Құжаттар» бөлімі де, қорлар пулі де бір мезгілде жаңартылады."></p>
      </article>
    </div>
  </section>
</main>
"""


def build_card():
    """Standalone business card served at the site root. The flipping card
    is the whole page; whoever is interested follows the button to the
    full website (mechanics.html)."""
    email = esc(C.COMPANY["email_ru"])
    return f"""
<main id="main" class="cardpage">
  <h1 class="cardpage__eyebrow mono" data-i18n="card_h1">Онлайн-визитка</h1>

  <div class="cardpage__stage">
    <div class="cardwrap">
      <div class="card">
        <div class="card__face card__face--front">
          <div class="card__top">
            <span class="card__brand">CRESARIS GROUP</span>
            <span class="mono card__conf">{esc(C.BRAND['confidential_ru'])}</span>
          </div>
          <div class="card__mid">
            <p class="card__role" data-ru="Инвестиционное финансирование · Структурирование" data-en="Investment financing · Structuring" data-kk="Инвестициялық қаржыландыру · Құрылымдау">Инвестиционное финансирование · Структурирование</p>
            <p class="card__cities mono" data-ru="Лондон · Астана" data-en="London · Astana" data-kk="Лондон · Астана">Лондон · Астана</p>
          </div>
          <div class="card__contacts mono">
            <span><b>E</b> <a href="mailto:{email}">{email}</a></span>
            <span><b>W</b> {esc(C.COMPANY['web_ru'])}</span>
          </div>
        </div>
        <div class="card__face card__face--back">
          <div class="card__top">
            <span class="mono" data-ru="{esc(C.BRAND['cities_ru'])}" data-en="{esc(C.BRAND['cities_en'])}" data-kk="{esc(C.BRAND['cities_kk'])}"></span>
            <span class="mono" data-ru="AIFC · City of London" data-en="AIFC · City of London" data-kk="AIFC · Лондон Сити"></span>
          </div>
          <dl class="card__kv">
            <div><dt class="mono">E</dt><dd><a href="mailto:{email}">{email}</a></dd></div>
            <div><dt class="mono">W</dt><dd>{esc(C.COMPANY['web_ru'])}</dd></div>
            <div><dt class="mono">L</dt><dd><span data-ru="по запросу" data-en="on request" data-kk="сұрау бойынша"></span></dd></div>
            <div><dt class="mono">T</dt><dd><span data-ru="Команда: выпускники ведущих мировых вузов, опыт в топовых финансовых институтах" data-en="Team: graduates of leading world universities, experience at top financial institutions" data-kk="Команда: әлемнің жетекші университеттерін тамамдаған, жетекші қаржы институттарында тәжірибесі бар"></span></dd></div>
            <div><dt class="mono">H</dt><dd><span data-ru="{esc(C.COMPANY['hours_ru'])}" data-en="{esc(C.COMPANY['hours_en'])}" data-kk="{esc(C.COMPANY['hours_kk'])}"></span></dd></div>
          </dl>
          <div class="card__bottom mono">
            <span data-ru="{esc(C.COMPANY['updated_ru'])}" data-en="{esc(C.COMPANY['updated_en'])}" data-kk="{esc(C.COMPANY['updated_kk'])}"></span>
          </div>
        </div>
      </div>
      <div class="cardwrap__bar">
        <button type="button" class="card__toggle" data-card-toggle aria-pressed="false" data-ru="Показать оборот" data-en="Show reverse" data-kk="Артқы жағын көрсету">Показать оборот</button>
        <p class="cardwrap__note" data-i18n="card_flip_note">Карточка переворачивается по наведению. Обе стороны содержат только подтверждённые сведения.</p>
      </div>
    </div>

    <div class="cardpage__actions">
      <a class="btn btn--solid btn--lg" href="mechanics.html"><span data-i18n="card_to_site">Перейти на основной сайт</span></a>
      <a class="btn btn--ghost" href="mailto:{email}"><span data-i18n="card_write">Написать нам</span></a>
    </div>
  </div>

  <p class="cardpage__legal" data-i18n="foot_legal_text">Материалы носят исключительно информационный характер, не являются публичной офертой, инвестиционной рекомендацией или предложением финансовых услуг. Решение о финансировании принимает инвестор и компетентный орган получателя.</p>
</main>
"""


CARD_TAIL = """
</body>
</html>
"""


def build_documents():
    def doc_card(title_ru, title_en, title_kk, meta_ru, meta_en, meta_kk,
                 body_ru, body_en, body_kk):
        return f"""      <article class="doc reveal">
        <h3 class="doc__t"><span data-ru="{esc(title_ru)}" data-en="{esc(title_en)}" data-kk="{esc(title_kk)}"></span></h3>
        <p class="doc__meta mono" data-ru="{esc(meta_ru)}" data-en="{esc(meta_en)}" data-kk="{esc(meta_kk)}">{esc(meta_ru)}</p>
        <p class="doc__b"><span data-ru="{esc(body_ru)}" data-en="{esc(body_en)}" data-kk="{esc(body_kk)}"></span></p>
      </article>"""

    docs = "\n".join([
        doc_card(
            "Проект инвестиционного соглашения", "Draft investment agreement",
            "Инвестициялық келіссөз жобасы",
            "Unsecured Targeted Investment Agreement · 20 разделов + 3 приложения",
            "Unsecured Targeted Investment Agreement · 20 sections + 3 schedules",
            "Unsecured Targeted Investment Agreement · 20 бөлім + 3 қосымша",
            "Полный проект: стороны, рециталы, определения, транши, проценты, дефолт, комплаенс, применимое право, приложения. Именно из него взяты все параметры в разделе «Механика сделки».",
            "The full draft: parties, recitals, definitions, tranches, interest, default, compliance, governing law and schedules. Every parameter in the 'Deal mechanics' section is taken from it.",
            "Толық жоба: тараптар, преамбула, анықтамалар, транштар, пайыз, дефолт, комплайенс, қолданылатын құқық, қосымшалар. «Мәміле механикасы» бөліміндегі барлық параметрлер нақ осыдан алынған."),
        doc_card(
            "Дорожная карта финансирования", "Financing road map",
            "Қаржыландыру жол картасы",
            "Road Map for Investment · с июня 2026 по май 2027 · 10 пунктов",
            "Road Map for Investment · June 2026 to May 2027 · 10 items",
            "Road Map for Investment · 2026 жылғы маусымнан 2027 жылғы мамырға дейін · 10 тармақ",
            "Стратегия финансирования проектов от $5 млн / €5 млн и выше: порядок действий, индивидуальный аванс, срок первого транша, ставка, отдельный рабочий план для российских проектов. Финансирование, в том числе российских проектов, предлагается в рамках международного права и международных соглашений в сфере экономики и инвестиций.",
            "The financing strategy for projects from $5m / €5m and above: sequence of steps, an advance set individually per project, first-tranche timing, rate, and the separate work plan for Russian projects. Financing, including Russian projects, is offered within international law and international economic and investment agreements.",
            "5 млн $/€ және одан жоғары жобаларды қаржыландыру стратегиясы: әрекет тәртібі, жеке аванс, бірінші транштың мерзімі, пайыздық мөлшер, ресейлік жобалар үшін бөлек жұмыс жоспары. Ресейлік жобаларды қоса алғанда, қаржыландыру халықаралық құқық пен экономика және инвестиция саласындағы халықаралық келісімдер аясында ұсынылады."),
        doc_card(
            "Пул международных фондов", "International fund pool",
            "Халықаралық қорлар пулі",
            f"{C.FUND_COUNT} профиля · {len(C.JURISDICTIONS)} юрисдикций",
            f"{C.FUND_COUNT} profiles · {len(C.JURISDICTIONS)} jurisdictions",
            f"{C.FUND_COUNT} профиль · {len(C.JURISDICTIONS)} юрисдикция",
            "Источник капитала: международный пул управляющих активами, суверенных фондов, прямых инвестиций, брокеров и альтернативных стратегий, отобранный по лицензии, мандату и юрисдикции.",
            "The source of capital: an international pool of asset managers, sovereign funds, private equity firms, brokers and alternative strategies, screened by licence, mandate and jurisdiction.",
            "Капитал көзі: лицензия, мандат және юрисдикция бойынша іріктелген халықаралық активтер басқарушылары, суверендік қорлар, тікелей инвестициялар, брокерлер және альтернативті стратегиялар пулі."),
    ])

    terms_rows = "\n".join(
        f"""        <tr>
          <th scope="row" class="terms__k"><span data-ru="{esc(t['ru'])}" data-en="{esc(t['en'])}" data-kk="{esc(t['kk'])}"></span></th>
          <td class="terms__v"><span data-ru="{esc(t['val_ru'])}" data-en="{esc(t['val_en'])}" data-kk="{esc(t['val_kk'])}"></span></td>
        </tr>""" for t in C.TERMS)

    return f"""
<main id="main">
  <section class="pagehead">
    <p class="pagehead__eyebrow mono" data-i18n="ph_docs">Документы</p>
    <h1 class="pagehead__h" data-ru="Документы" data-en="Documents" data-kk="Құжаттар">Документы</h1>
    <p class="pagehead__lead" data-i18n="ph_docs_lead">Всё, что опубликовано на сайте, сводится к трём документам. Здесь — состав каждого и таблица параметров.</p>
  </section>

  <section class="section">
    <div class="section__head">
      <span class="mono section__idx">01</span>
      <h2 class="section__h" data-i18n="docs_list_h">Три документа</h2>
      <p class="section__sub" data-i18n="docs_list_sub">Каждый источник отвечает на свой вопрос: соглашение — на вопрос «как устроена сделка», дорожная карта — «как проходит процесс», пул фондов — «откуда берётся капитал».</p>
    </div>
    <div class="docs">
{docs}
    </div>
  </section>

  <section class="section">
    <div class="section__head">
      <span class="mono section__idx">02</span>
      <h2 class="section__h" data-i18n="docs_terms_h">Параметры</h2>
    </div>
    <div class="table-wrap" tabindex="0" role="region" aria-label="Таблица условий" data-i18n-aria="terms_region">
      <table class="terms">
        <thead>
          <tr>
            <th scope="col" data-i18n="col_param">Параметр</th>
            <th scope="col" data-i18n="col_value">Значение</th>
          </tr>
        </thead>
        <tbody>
{terms_rows}
        </tbody>
      </table>
    </div>
  </section>

  <section class="section section--dark">
    <div class="section__head">
      <span class="mono section__idx">03</span>
      <h2 class="section__h" data-i18n="docs_scope_h">Границы публикации</h2>
    </div>
    <div class="notes">
      <article class="note reveal">
        <h3 class="note__t" data-ru="Что публикуется" data-en="What is published" data-kk="Не жарияланатын"></h3>
        <p class="note__b" data-ru="Названия кандидатов, их профиль деятельности, параметры сделки, порядок процесса и правовые оговорки." data-en="Candidate names, their activity profile, deal parameters, the process sequence and the legal caveats." data-kk="Үмісдердің атаулары, олардың қызмет профилі, мәміле параметрлері, процестің тәртібі және құқықтық ескертпелер."></p>
      </article>
      <article class="note reveal">
        <h3 class="note__t" data-ru="Что не публикуется" data-en="What is not published" data-kk="Жарияланбайтын"></h3>
        <p class="note__b" data-ru="Сайты и контакты фондов, любые утверждения о согласии конкретной компании работать с российскими активами или с европейским капиталом." data-en="Fund websites and contacts, and any claim that a particular company agrees to work with Russian assets or with European capital." data-kk="Қорлардың сайттары мен байланыстары және нақты компанияның ресейлік активтермен немесе еуропалық капиталмен жұмыс істеуге келіскені туралы кез келген мәлімдеме."></p>
      </article>
      <article class="note reveal">
        <h3 class="note__t" data-ru="Почему так" data-en="Why" data-kk="Неге осындай"></h3>
        <p class="note__b" data-ru="Согласие контрагента и его лицензионный статус — это факт конкретной сделки, а не рекламное свойство пула. Публикуя список, мы фиксируем наш собственный процесс отбора, а не чужие обязательства." data-en="A counterparty's consent and licence status belong to a specific deal, not to a marketing property of the pool. By publishing the list we fix our own screening process, not other people's obligations." data-kk="Контрагенттің келіссөзі және лицензия мәртебесі — нақты мәміленің факті, пулдың нарықтық қасиеті емес. Тізімді жариялау арқылы біз өз іріктеу процесімізді тіркейміз, басқалардың міндеттемелерін емес."></p>
      </article>
    </div>
  </section>
</main>
"""


PAGES = [
    ("index.html", "card", build_card),
    ("mechanics.html", "mechanics", build_index),
    ("process.html", "process", build_process),
    ("funds.html", "funds", build_funds),
    ("company.html", "company", build_company),
    ("documents.html", "documents", build_documents),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "assets").mkdir(exist_ok=True)

    (OUT / "assets" / "i18n-dict.js").write_text(
        "window.__CRESARIS_I18N__ = " + json.dumps(I18N, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")

    problems = []
    for page, key, builder in PAGES:
        if key == "card":
            html_doc = head(key, compact=True) + builder() + CARD_TAIL
        else:
            html_doc = head(key) + builder() + FOOTER
        html_doc = SPAN_RE.sub(fill_ru, html_doc)
        problems += check_langs(html_doc, page)
        (OUT / page).write_text(html_doc, encoding="utf-8")
        print("wrote", page, len(html_doc), "bytes")

    if problems:
        print("\nПРОБЛЕМЫ ПЕРЕВОДА:")
        for p in problems:
            print("  -", p)
        raise SystemExit(f"сборка остановлена: {len(problems)} непереведённых фрагментов")

    base = C.BRAND["base_url"]
    urls = "".join(
        f"<url><loc>{base + '/' if p[0] == 'index.html' else base + '/' + p[0]}</loc></url>"
        for p in PAGES)
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + urls + "</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: " + base + "/sitemap.xml\n", encoding="utf-8")
    print("wrote sitemap.xml, robots.txt")

    # the deployment bundle is regenerated from dist/ on every build, so it
    # can never drift from the site it ships
    package.main()
    print("done")


if __name__ == "__main__":
    main()
