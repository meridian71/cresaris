# CRESARIS GROUP — деплой

Готовый к публикации бандл. Собран из `site/dist` автоматически при каждой
сборке (`python tools/build.py`), поэтому содержимое `site/` всегда совпадает
с тем, что собирается — руками здесь ничего править не нужно.

## Что внутри

```
deploy/
├── site/                    корень сайта — ЭТО загружается на сервер
│   ├── index.html  process.html  funds.html  company.html  documents.html
│   ├── robots.txt  sitemap.xml  .htaccess
│   └── assets/
│       ├── app.css  fonts.css  i18n.js  i18n-dict.js  favicon.svg
│       └── fonts/*.woff2                32 файла, 636 KiB
├── cresaris-site.zip        тот же сайт архивом (для shared-хостингов)
├── manifest.txt             размер и SHA-256 каждого файла
├── nginx/cresaris.group.conf  конфиг серверного блока
└── .htaccess                исходник site/.htaccess
```

Итого: **45 файлов, 868 KiB.** Внешних зависимостей нет — шрифты, скрипты и
стили свои, CDN не используется.

## Три языка — один документ

Версии ru / en / kk — это **один и тот же HTML**: язык переключается скриптом
на клиенте по параметру адреса.

| Адрес | Что откроется |
|---|---|
| `https://cresaris.group/` | русский (по умолчанию) |
| `https://cresaris.group/?lang=en` | английский |
| `https://cresaris.group/?lang=kz` | казахский |

`?lang=kk` тоже работает (код языка ISO 639-1). На сервере это не требует
ничего: статический файл отдаётся одинаково, разница только в скрипте.
Поэтому **rewrite-правила и отдельные копии страниц не нужны** — и не надо
заводить отдельные URL для языков.

Канонический адрес у всех страниц один — без параметра, русский вариант.
`hreflang` в `<head>` объявляет все три версии, поисковик их свяжет сам.

## Вариант 1 — nginx (свой сервер)

```bash
# 1. развернуть корень сайта
sudo mkdir -p /var/www/cresaris.group
sudo rsync -av --delete site/ /var/www/cresaris.group/

# 2. конфиг
sudo cp nginx/cresaris.group.conf /etc/nginx/sites-available/cresaris.group
sudo ln -s /etc/nginx/sites-available/cresaris.group /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# 3. сертификат (если его ещё нет)
sudo certbot --nginx -d cresaris.group -d www.cresaris.group
```

Путь `/var/www/cresaris.group` зашит в конфиге — поменяйте его, если
документ root у вас другой.

## Вариант 2 — Apache / shared-хостинг

Скопируйте **содержимое** `site/` в публичную директорию хостинга — вместе
с `.htaccess`, он уже лежит внутри. Либо залейте `cresaris-site.zip` через
панель хостинга и распакуйте в корень сайта: архив собран из `site/`,
`.htaccess` в нём тоже есть.

`.htaccess` закрывает то же, что и nginx-конфиг: gzip, кеширование,
заголовки безопасности, правильный MIME для woff2. Если хостинг не даёт
включать `.htaccess` — сайт всё равно работает, пропадёт только сжатие и
заголовки.

## Вариант 3 — любой статический хостинг

Достаточно загрузить содержимое `site/`. Обслуживание HTTPS и заголовков —
на стороне хостинга (Netlify, Vercel, Cloudflare Pages, GitHub Pages — все
подойдут, каталог публикации — `site`).

## DNS

| Тип | Имя | Значение |
|---|---|---|
| A | `cresaris.group` | IP вашего сервера |
| A | `www` | IP вашего сервера |
| AAAA | `cresaris.group` | IPv6, если есть |

После смены DNS: `dig cresaris.group` и проверка сертификата.

## Проверка после публикации

```bash
# доступность всех страниц
for p in "" process funds company documents; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "https://cresaris.group/$p.html")
  echo "$p.html -> $code"
done

# три языка отдают один документ
curl -s "https://cresaris.group/?lang=kz" | grep -c 'data-kk='

# заголовки
curl -sI "https://cresaris.group/" | head -20

# целостность бандла: сверьте с manifest.txt
cd site && grep -E '^[0-9a-f]{64}  ' ../manifest.txt | sha256sum -c -
```

И в браузере: переключатель языков в правом верхнем углу переключает
страницу, адресная строка меняется на `?lang=en` / `?lang=kz`, содержимое
и `<title>` следуют за языком.

## Обновление сайта

```powershell
cd C:\Users\Admin\Desktop\Работа\Docs_large\site
python tools\build.py      # пересобирает dist/ и заново собирает deploy/
```

Скрипт сам перезапишет `deploy/site`, `deploy/cresaris-site.zip` и
`deploy/manifest.txt`. Дальше — залить `deploy/site` на сервер (rsync с
`--delete`, либо перезалив архива) и перезагрузить nginx. Отдельного шага
«собрать деплой» не существует: он всегда идёт в комплекте со сборкой.

## Чего в бандле нет и почему

- **Исходных документов** (`InvestAgr_Clean.docx`, `Road Map for Investment.pdf`) —
  они конфиденциальные, на сайт не выкладываются и в разметку не ведут.
- **Исходников сборки** (`tools/`) — это не статика, ей не место на сервере.
- **Шрифтов, отличных от локальных** — CDN не используется, всё на месте.

Заполненные реквизиты компании (`[●]` на визитке) правятся в
`site/tools/content.py` → `COMPANY`, после чего `python tools/build.py`.
