# Changelog · Изменения

## 3.6.6-free · 2026-12-11

Removed leftover code of paid-edition checks (sales pages, page batches) that the quick start never used. Nothing changes in steps 1-8; the sms/WhatsApp/Viber fix from 3.6.5 stays.

Убран код проверок платной версии (продающие страницы, пачки страниц), который быстрый старт не использовал. В шагах 1-8 ничего не меняется, исправление кнопок sms/WhatsApp/Viber из 3.6.5 на месте.

## 3.6.5-free · 2026-12-11

Contact buttons like `sms:+1…`, WhatsApp, Viber or Telegram links are no longer reported as broken internal links (they blocked step B5). Any link with its own scheme other than http/https is now treated as an action button, not a page of the site. Real broken internal links are still caught.

Кнопки `sms:+1…`, WhatsApp, Viber, Telegram больше не считаются битыми внутренними ссылками (из-за этого не закрывался шаг Б5). Любая ссылка со своей схемой, кроме http/https, теперь кнопка-действие, а не страница сайта. Настоящие битые ссылки по-прежнему ловятся.

## 3.6.4-free · 2026-12-10

License clarified with the author's [additional permissions and conditions](ADDITIONAL-PERMISSIONS.md): SEO and GEO services for your clients, including paid ones, are allowed; selling, giving away or publishing the agent or changed versions of it, renaming it or presenting it as your own are not. The author attribution in the license files stays. Installable as a Claude Code plugin: `/plugin marketplace add kotsur-geo/claude-seo-geo-agent`, then `/plugin install kotsur-seo-geo@kotsur-geo`.

Лицензия дополнена разрешениями и условиями автора (ADDITIONAL-PERMISSIONS.md): SEO/GEO-услуги клиентам, в том числе платные, можно; продавать, раздавать и выкладывать агента или его переделки, переименовывать и выдавать за своего нельзя. Указание автора в файлах лицензии сохраняется. Агента можно поставить плагином Claude Code (команды в README).

## 3.6.2-free · 2026-12-10

First public free release: quick start, steps 1-8 (connect, diagnosis 0-100, "before" measurement, search demand, fixes, preview and publish, legal minimum, summary), "repeat the measurement" on request. Works in any language: the report opens in the user's language, text checks cover 11 languages (en, de, pl, es, fr, it, pt, nl, tr, uk, ru).

License: PolyForm Shield 1.0.0 (use and change it for yourself, do not resell it or compete with the author). Changed files on purpose: `py -X utf8 scripts/_guard.py --modified` marks your copy as modified.

Первый публичный бесплатный выпуск: быстрый старт, шаги Б1-Б8, повтор замера по просьбе. Работает на любом языке: отчёт на языке пользователя, проверки текстов на 11 языках. Лицензия PolyForm Shield 1.0.0: пользоваться и менять под себя можно, перепродавать и конкурировать с автором нельзя.
