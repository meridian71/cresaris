# CRESARIS GROUP — деплой

Папка `deploy/` — готовый к публикации сайт целиком: `index.html` лежит в
корне, папка заливается на хостинг как есть. Собирается из `dist/`
автоматически при каждой сборке (`python tools/build.py`), поэтому её
содержимое всегда совпадает с тем, что собирается, — руками здесь ничего
править не нужно. Вспомогательные файлы (архив, nginx-конфиг, этот файл,
мастер `.htaccess`) лежат рядом, в `package/`.

## Что внутри

```
deploy/                  ← ЭТА папка загружается на сервер целиком
├── index.html (визитка)  mechanics.html  process.html
├── funds.html  company.html  documents.html
├── robots.txt  sitemap.xml  .htaccess
├── manifest.txt          размер и SHA-256 каждого файла
└── assets/
    ├── app.css  fonts.css  i18n.js  i18n-dict.js  favicon.svg
    └── fonts/*.woff2                32 файла, 636 KiB

package/                 вспомогательное, на сервер не грузится
├── cresaris-site.zip    тот же сайт архивом (для shared-хостингов)
├── nginx/cresaris.group.conf  конфиг серверного блока
├── DEPLOY.md            этот файл
└── .htaccess            мастер: копируется в deploy/ при каждой сборке
```

Итого: **48 файлов, ~1,2 MiB.** Внешних зависимостей нет — шрифты, скрипты и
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
sudo rsync -av --delete --exclude=manifest.txt ../deploy/ /var/www/cresaris.group/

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

Загрузите папку `deploy/` целиком в публичную директорию хостинга —
`.htaccess` уже лежит внутри, рядом с `index.html`. Либо залейте
`package/cresaris-site.zip` через панель хостинга и распакуйте в корень
сайта: архив собран из тех же файлов, `.htaccess` в нём тоже есть.

`.htaccess` закрывает то же, что и nginx-конфиг: gzip, кеширование,
заголовки безопасности, правильный MIME для woff2. Если хостинг не даёт
включать `.htaccess` — сайт всё равно работает, пропадёт только сжатие и
заголовки.

## Вариант 3 — любой статический хостинг

Достаточно загрузить папку `deploy/` целиком: `index.html` уже в корне.
Обслуживание HTTPS и заголовков — на стороне хостинга (Cloudflare Pages,
GitHub Pages, Netlify — все подойдут, каталог публикации — `deploy/`).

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
cd ../deploy
awk '{print $1"  "$3}' manifest.txt | sha256sum -c -
```

И в браузере: переключатель языков в правом верхнем углу переключает
страницу, адресная строка меняется на `?lang=en` / `?lang=kz`, содержимое
и `<title>` следуют за языком.

## Обновление сайта

```powershell
cd C:\Projects\visitka\site2
python tools\build.py      # пересобирает dist/ и заново собирает deploy/
```

Скрипт сам перезапишет `deploy/` (включая `manifest.txt`) и
`package/cresaris-site.zip`. Дальше — залить `deploy/` на сервер (rsync с
`--delete`, либо перезалив архива) и перезагрузить nginx. Отдельного шага
«собрать деплой» не существует: он всегда идёт в комплекте со сборкой.

## Чего в бандле нет и почему

- **Исходных документов** (`InvestAgr_Clean.docx`, `Road Map for Investment.pdf`) —
  они конфиденциальные, на сайт не выкладываются и в разметку не ведут.
- **Исходников сборки** (`tools/`) — это не статика, ей не место на сервере.
- **Шрифтов, отличных от локальных** — CDN не используется, всё на месте.

Заполненные реквизиты компании (`[●]` на визитке) правятся в
`site2/tools/content.py` → `COMPANY`, после чего `python tools/build.py`.
