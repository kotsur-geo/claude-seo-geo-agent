# Webflow · где что лежит в админке

Версии: Webflow (облако, одна версия у всех), Designer + Site settings, интерфейс 2026 · Проверено по документации: 2026-12-15
Как узнать: в коде страницы `<meta content="Webflow" name="generator"/>`, атрибуты `data-wf-page` и `data-wf-site` на `<html>`, картинки с `cdn.prod.website-files.com` (проверено на живом сайте, не по документации).
Почти всё ниже требует платный Site plan или платный Workspace, и всё начинает работать только после Publish.
Нет поля / другая версия / путь не совпал → попроси скриншот экрана, путь не придумывай.

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title, description (страница, главная) | Designer → Pages panel → наведи на страницу → значок Settings (шестерёнка) → SEO settings → Title tag, Meta description | Глобального title нет: каждая страница отдельно. Без Publish ничего не меняется | [help](https://help.webflow.com/hc/en-us/articles/33961237278611) |
| title, description CMS-страниц (шаблон) | Pages panel → шаблон коллекции (Collection page) → Page settings → SEO settings → Add field (подставить поле коллекции) | Один шаблон на все записи: пустое поле = пустой title у всех | [help](https://help.webflow.com/hc/en-us/articles/33961237278611) |
| H1 | На холсте Designer: заголовок со свойством тега H1. Отдельного SEO-поля нет | в документации путь к выбору тега не нашла → попросить скриншот | |
| Open Graph | Pages panel → Page settings → Open Graph settings (title, description, image; галочки «взять из SEO») | Без OG соцсети тянут случайный текст | [help](https://help.webflow.com/hc/en-us/articles/33961370297107) |
| canonical на весь сайт | Site settings → SEO → Global canonical tag URL → `https://www.домен` (с протоколом, с www если домен с www, без слеша в конце) → Save → Publish | Слеш в конце = двойные слеши во всех canonical. Если canonical уже ставит GTM или другое: глобальный не включать, будет два | [help](https://help.webflow.com/hc/en-us/articles/33961263684115) |
| canonical одной страницы | Pages panel → шестерёнка → SEO settings → Page canonical URL (полный https-адрес) | Только для статичных страниц; перекрывает глобальный | [help](https://help.webflow.com/hc/en-us/articles/33961263684115) |
| noindex страницы | Page settings → SEO settings → Sitemap indexing → off → Publish. Ставит `<meta content="noindex" name="robots">` и убирает из sitemap | Тумблер есть только при включённом авто-sitemap | [help](https://help.webflow.com/hc/en-us/articles/33961368603539) |
| noindex записи CMS | CMS → коллекция → запись → Item details → Sitemap Indexing off → Save → Publish | Только платный Site plan | [help](https://help.webflow.com/hc/en-us/articles/33961368603539) |
| robots.txt | Site settings → SEO → Indexing → поле правил → Save → Publish. Там же Traffic control (тумблеры групп ботов: поисковые, AI) и Content-Signal | После создания файл не удалить, только заменить на `User-agent: *` `Disallow:`. Ссылку на sitemap Webflow дописывает сам | [help](https://help.webflow.com/hc/en-us/articles/41954080897683), [help](https://help.webflow.com/hc/en-us/articles/33961368603539) |
| sitemap.xml | Site settings → SEO tab → Sitemap → Auto-generate sitemap: Yes → Save → Publish. Адрес `домен/sitemap.xml`, с `<lastmod>` и hreflang (при Localize) | Свой sitemap: тот же раздел, Auto-generate: No, поле Custom sitemap.xml (hreflang тогда вручную). Удалить /sitemap.xml после публикации нельзя | [help](https://help.webflow.com/hc/en-us/articles/33961355371667) |
| hreflang, мультиязычность | Штатно: Webflow Localize. hreflang в `<head>` и в sitemap ставится сам; настройка: Localize panel → SEO (вкл/выкл, базовый URL). Перевод SEO полей: Locale view (вверху) → язык → Pages panel → Edit page settings | Перенаправление по языку браузера = 302, отключить штатно нельзя. Часть функций только на старших тарифах Localize | [help](https://help.webflow.com/hc/en-us/articles/33961235675155), [help](https://help.webflow.com/hc/en-us/articles/33961235760531) |
| 301-редиректы | Site settings → Publishing → 301 redirects → Old path / Redirect to path → Add redirect path → Publish. CSV: там же Import / Export | Import CSV стирает все старые редиректы: сначала Export. Живую страницу не перенаправить: сначала удалить, в черновик или сменить slug | [help](https://help.webflow.com/hc/en-us/articles/33961294898835), [CSV](https://help.webflow.com/hc/en-us/articles/33961211526291) |
| Смена slug | Page settings → Slug + галочка «Permanently redirect the old URL to this new one» → редирект создастся сам | Для языковых версий (/es/old) редирект отдельной строкой | [help](https://help.webflow.com/hc/en-us/articles/33961294898835) |
| JSON-LD | Pages panel → шестерёнка → раздел Schema markup → вставить код или Generate schema markup (Webflow AI) → Save → Publish. Выводится в `<head>` | Не дублировать в Custom code. В шаблоне CMS поля Reference, Multi-reference, Multi-image в schema нельзя | [help](https://help.webflow.com/hc/en-us/articles/45766917223955) |
| Код на всех страницах | Site settings → Custom code → Head code / Footer code (до 50 000 знаков) | Никаких `<html>`, `<head>`, `<body>` в коде: сломается вёрстка | [help](https://help.webflow.com/hc/en-us/articles/33961357265299) |
| Код на одной странице | Page settings → Custom code → Inside `<head>` tag / Before `</body>` tag | Код из Before `</body>` попадает в низ страницы, не в head | [help](https://help.webflow.com/hc/en-us/articles/33961357265299) |
| FAQ-блок | Штатного FAQ нет (не нашла); аккордеон собирают вручную: статья Create a custom accordion. FAQPage: в поле Schema markup | | [help](https://help.webflow.com/hc/en-us/articles/33961313037843) |
| Google Search Console | Dashboard → три точки у сайта → Settings → SEO tab → Google site verification → вставить только ID (что внутри `content="..."`) → Save changes → Publish | Свойство URL prefix с `https://`. После переезда на Webflow старый ID вставить сюда, иначе Google потеряет подтверждение | [help](https://help.webflow.com/hc/en-us/articles/33961258413459) |
| Bing | Отдельного поля нет (не нашла). meta-тег Bing → Site settings → Custom code → Head code | | [help](https://help.webflow.com/hc/en-us/articles/33961357265299) |
| favicon | Site Settings → General → Icons → Upload icon (один квадрат, размеры сделает сам) → Apply → Publish. Можно отдельный для тёмной темы | Имя файла видно в HTML | [help](https://help.webflow.com/hc/en-us/articles/33961256955539) |
| llms.txt | Штатно: Site settings → SEO → LLMs.txt → Upload file (UTF-8, до 100 КБ) → Save changes → Publish. Адрес `домен/llms.txt` | Только на своём домене, на webflow.io не публикуется. Других файлов в корень не положить (не нашла) | [help](https://help.webflow.com/hc/en-us/articles/43240104183315) (страница отдаёт 403 автоматам, путь сверен по тексту статьи через API справки; не совпал → скриншот) |

## Ловушки
- **Дубль на webflow.io.** Сайт живёт и на `имя.webflow.io`. Закрыть: Site settings → SEO → Indexing → Staging indexing: off → Save → Publish (ставит отдельный robots.txt только на webflow.io). Нужен платный план. Адрес staging: Site settings → Publishing → Staging.
- **robots.txt не убирает из индекса.** Уже проиндексированную страницу закрывать тумблером Sitemap indexing, не Disallow. Disallow + noindex в Custom code = страница всё равно в sitemap.
- **Global canonical tag URL пустой или с ошибкой** (http вместо https, без www, слеш в конце) ломает canonical на всех страницах сразу.
- **Импорт редиректов CSV перезаписывает все.** Порядок: старые правила срабатывают раньше новых, поэтому точечные ставить до широких `(.*)`. Спецсимволы в Old path экранировать `%`.
- **Редиректы и языки.** 301 не распространяется на `/es/...`: каждую языковую версию отдельной строкой.
- **Locale с страной** (en-GB) без языковой (en): посетителя с браузером «English» отправит на основной язык.
- **Шаблон CMS.** Одна ошибка в SEO settings шаблона = ошибка на всех записях коллекции. Проверять 2-3 записи на живом сайте.
- **Ассеты** (картинки, PDF) лежат на CDN Webflow: robots.txt своего домена их не закрывает.
- **Всё только после Publish** (и на нужный домен: в окне Publish галочки доменов).
- **Traffic control** (Site settings → SEO → Indexing): по умолчанию боты AI разрешены. Выключенный тумблер AI-ботов = сайта нет в ответах нейросетей.

## Не подтверждено документацией
- Как в Designer выставить тег H1 у заголовка (статья про HTML-теги есть, путь не проверяла).
- Подтверждение Bing: отдельной инструкции Webflow нет, путь через Head code выведен из общей статьи про custom code.
- Штатный FAQ-элемент: не нашла, только ручной аккордеон.
- Признаки Webflow в коде (generator, data-wf-*): проверено на живом сайте webflow.com, не в документации.
- Можно ли положить в корень другой произвольный файл, кроме llms.txt, robots.txt, sitemap.xml: не нашла.
