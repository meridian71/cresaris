# Публикация на Cloudflare Pages

Пошаговая инструкция для обоих сайтов CRESARIS GROUP. Оба сайта: чистая статика,
на стороне Cloudflare ничего собирать не нужно. Бесплатного плана Pages
достаточно: трафик не лимитирован, коммерческое использование разрешено,
свой домен и HTTPS бесплатны.

## 0. Что и куда загружать

| Проект | Папка для загрузки | Что в корне |
|---|---|---|
| `cresaris-group` (site2, основной сайт) | `site2/deploy/site/` | `index.html` (визитка), `mechanics.html`, `process.html`, `funds.html`, `company.html`, `documents.html`, `assets/`, `robots.txt`, `sitemap.xml` |
| `cresaris-v1` (site1, рукописная версия) | `site1/deploy/` | `index.html` (визитка), `full.html`, `privacy.html`, `terms.html`, `assets/` |

Важно: загружается папка целиком, чтобы `index.html` оказался в корне проекта,
а не внутри подпапки. Файл `.htaccess` в `site2/deploy/site/` на Pages
игнорируется (он для Apache) и не мешает: сжатие, HTTP/2 и HTTPS Pages делает сам.

## 1. Аккаунт

1. Зарегистрироваться на `dash.cloudflare.com` (бесплатный план).
2. Слева: **Workers & Pages** → **Create** → вкладка **Pages**.

## 2. Способ A: загрузка через браузер (ничего устанавливать не нужно)

1. **Upload assets** → ввести имя проекта (`cresaris-group`) → **Create project**.
2. Перетащить папку `site2/deploy/site` → **Deploy site**. Через минуту сайт
   откроется на `https://cresaris-group.pages.dev/`.
3. Тем же способом второй проект: имя `cresaris-v1`, папка `site1/deploy/`.

Каждая загрузка создаёт новую версию; старые сохраняются, откат в один клик
(проект → Deployments → Rollback). Ограничения free-плана нам не мешают:
до 20 000 файлов и 25 МБ на файл (у нас ~45 файлов и ~1 МБ).

## 3. Способ B: через wrangler (CLI, удобнее для повторных обновлений)

Нужен Node.js. В PowerShell:

```powershell
npm install -g wrangler
wrangler login                # откроет браузер для входа

wrangler pages project create cresaris-group --production-branch=main
wrangler pages deploy "C:\Projects\visitka\site2\deploy\site" --project-name=cresaris-group --branch=main

wrangler pages project create cresaris-v1 --production-branch=main
wrangler pages deploy "C:\Projects\visitka\site1\deploy" --project-name=cresaris-v1 --branch=main
```

Повторное обновление: та же команда `wrangler pages deploy ...`, она зальёт
только изменившиеся файлы.

## 4. Обновление после правок

- **site2**: `python tools\build.py` в папке `site2/` (пересобирает `dist/`
  и `deploy/` целиком) → заново выполнить `wrangler pages deploy` или
  перетащить папку в проект через браузер.
- **site1**: правки делаются прямо в `site1/`, затем файлы копируются в
  `site1/deploy/` (структура один в один; скрипт синка с манифестом лежит
  во временной папке `Temp\opencode\sync_deploy1.py` и при необходимости
  создаётся заново) → перезалить проект.

## 5. Свой домен (когда будет куплен)

1. Купить домен (можно прямо в Cloudflare Registrar по себестоимости, либо
   у любого регистратора).
2. Добавить домен в аккаунт Cloudflare (Free-план), у регистратора сменить
   nameservers на выданные Cloudflare.
3. В проекте Pages: **Custom domains** → **Set up a custom domain** →
   `cresaris.group`, затем так же `www.cresaris.group`. Сертификат
   выпустится автоматически за несколько минут.
4. Основной публичный сайт: домен цепляется к проекту `cresaris-group`
   (site2). site1 остаётся на `cresaris-v1.pages.dev`, либо получает второй
   поддомен (например `v1.cresaris.group`).

Про заглушки: канонические адреса, og:url, sitemap и hreflang уже указывают
на `https://cresaris.group/`. Если домен будет именно `cresaris.group`,
в коде ничего менять не нужно. Если возьмёте другой домен, нужно поправить
`base_url` в `site2/tools/content.py` и OG-мета в site1 (скажете, сделаю).

## 6. Что учесть в наших сайтах

- Языки `?lang=en` и `?lang=kz` работают как есть: переключение происходит
  на клиенте, серверу ничего не требуется, отдельные копии страниц не нужны.
- Форма связи отправляет mailto, серверная обработка не нужна.
- Своей страницы 404 в бандле нет: Pages отдаст свою стандартную. Если нужна
  своя, добавим `404.html` отдельной мелкой задачей.
- Долгий кеш шрифтов можно включить файлом `_headers` в корне проекта
  (не обязательно, Pages и так выставляет etag).

## 7. Проверка после публикации

1. `https://<проект>.pages.dev/` открывает визитку; кнопка «Перейти на
   основной сайт» ведёт на полный вариант.
2. site2: `/, /mechanics.html, /process.html, /funds.html, /company.html,
   /documents.html` отвечают 200; `/?lang=en` и `/?lang=kz` переключают язык.
3. site1: `/` (визитка) и `/full.html`; из terms/privacy «На главную» ведёт
   на визитку.
4. Детальная проверка site2 (заголовки, целостность по manifest.txt) описана
   в `site2/deploy/DEPLOY.md`, раздел «Проверка после публикации».
