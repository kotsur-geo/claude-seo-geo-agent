# WordPress · где что лежит в админке

Версии: WordPress 6.x и 7.x (7.0 вышла 20.05.2026, в документации уже упоминается 7.2), Yoast SEO 25.3+, Rank Math (текущая) · Проверено по документации: 2026-12-15
Как узнать: в коде страницы пути `/wp-content/`, `/wp-includes/`; тег `<meta name="generator" content="WordPress X.Y">` ([dev](https://developer.wordpress.org/reference/functions/get_the_generator/)), X.Y = версия. Генератор часто убирают плагинами, тогда версию спросить у владельца (Dashboard → Updates).
Какой SEO-плагин стоит: в `<head>` комментарий/классы `yoast-schema-graph` или `rank-math-schema`; карта сайта `/sitemap_index.xml` = плагин, `/wp-sitemap.xml` = ядро без плагина.
Нет поля / другая версия / путь не совпал → попроси скриншот экрана, путь не придумывай.

Сначала выясни: какая тема (классическая или блочная), какой SEO-плагин (Yoast / Rank Math / нет), есть ли WPML/Polylang, WooCommerce. От этого зависят все пути ниже.

## Штатно в WordPress (без SEO-плагина)

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title | Ядро собирает title само (тема с поддержкой `title-tag`, с 4.1): заголовок записи + Site Title. Site Title: Settings → General → Site title; в блочной теме ещё Appearance → Editor → Identity | Отдельного поля SEO-title в ядре нет. Нужен плагин | [general](https://wordpress.org/documentation/article/settings-general-screen/), [title-tag](https://developer.wordpress.org/reference/functions/add_theme_support/), [identity](https://wordpress.org/documentation/article/site-editor-identity/) |
| meta description | В ядре поля нет (в документации ядра не нашла) → ставить Yoast или Rank Math | Tagline (Settings → General) это не description | [general](https://wordpress.org/documentation/article/settings-general-screen/) |
| H1 | Заголовок записи/страницы в редакторе; как он выводится (H1 или нет) решает тема | В блочной теме проверить шаблон в Appearance → Editor | в документации не нашла точного правила → смотреть код страницы |
| noindex весь сайт | Settings → Reading → Search engine visibility → «Discourage search engines from indexing this site» | Галочка = `noindex,nofollow` на всём сайте (meta-тег с 5.3) и отключённый wp-sitemap (карта есть с 5.5). Это не гарантия: поисковики могут не послушаться | [reading](https://wordpress.org/documentation/article/settings-reading-screen/), [sitemaps 5.5](https://make.wordpress.org/core/2020/07/22/new-xml-sitemaps-functionality-in-wordpress-5-5/) |
| noindex одной страницы | Штатно нет → плагин | | |
| robots.txt | Виртуальный, редактора в ядре нет. По умолчанию: `User-agent: *`, `Disallow: /wp-admin/`, `Allow: /wp-admin/admin-ajax.php` + ссылка на sitemap | Физический файл robots.txt в корне перекрывает виртуальный | [do_robots](https://developer.wordpress.org/reference/functions/do_robots/), [sitemaps 5.5](https://make.wordpress.org/core/2020/07/22/new-xml-sitemaps-functionality-in-wordpress-5-5/) |
| sitemap.xml | С 5.5 автоматически: `https://домен/wp-sitemap.xml`. Включать не надо | Выключается при «Discourage search engines»; Yoast выключает его и ставит свой | [make.wordpress](https://make.wordpress.org/core/2020/07/22/new-xml-sitemaps-functionality-in-wordpress-5-5/) |
| canonical | Ядро выводит canonical на записи само, поля нет → плагин | | в документации не нашла поля → плагин |
| 301-редиректы | Штатного менеджера нет. Ядро само делает 301 со старого слага записи на новый | Смена структуры ссылок (Settings → Permalinks) ломает все URL, редиректов ядро не делает | [wp_old_slug_redirect](https://developer.wordpress.org/reference/functions/wp_old_slug_redirect/), [permalinks](https://wordpress.org/documentation/article/settings-permalinks-screen/) |
| Структура URL | Settings → Permalinks (Plain / Day and name / ... / Post name / Custom). Category base, Tag base | Если .htaccess не доступен на запись, WP покажет правила, их надо вставить руками | [permalinks](https://wordpress.org/documentation/article/settings-permalinks-screen/) |
| JSON-LD | В ядре нет → плагин или блок «Custom HTML» (не офиц. путь) | | в документации не нашла |
| FAQ-блок | Штатный блок Details (аккордеон) без разметки FAQPage | Разметку даёт только плагин | в документации не нашла FAQPage в ядре |
| Коды GSC / Bing | В ядре поля нет → плагин или HTML-файл в корень по FTP | | |
| favicon | 6.5+: Settings → General → Site Icon («Choose a Site icon»). 4.3-6.4: Appearance → Customize → Site Identity → Site Icon. Блочная тема: Appearance → Editor → Identity → Site Icon | Квадрат от 512×512, PNG | [favicon](https://wordpress.org/documentation/article/create-a-favicon/), [identity](https://wordpress.org/documentation/article/site-editor-identity/) |
| hreflang | В ядре нет → WPML или Polylang (ниже) | | |
| llms.txt | Без плагина: файл `llms.txt` в корень сайта (рядом с wp-config.php) по FTP / файловому менеджеру хостинга | Если плагин тоже генерирует llms.txt, будет конфликт: держать один источник | общая практика, путь «корень WordPress» см. [general: WordPress Address](https://wordpress.org/documentation/article/settings-general-screen/) |

## Yoast SEO

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title, description записи/страницы/рубрики | Редактор → боковая панель Yoast SEO → Search appearance (SEO title, Slug, Meta description) | | [shop page](https://yoast.com/help/how-do-i-change-the-woocommerce-shop-page-title/) |
| Шаблоны title/description | Yoast SEO → Settings → Content types → Posts (Pages, Products...) → Search appearance. Таксономии: Settings → Categories & tags. Переменные `%%title%%`, `%%sep%%`, `%%sitename%%` | По умолчанию title = заголовок + разделитель + имя сайта | [content types](https://yoast.com/help/yoast-seo-search-appearance-content-types-video-explanation/), [variables](https://yoast.com/help/list-available-snippet-variables-yoast-seo/) |
| canonical | Редактор → Yoast SEO → Advanced → Canonical URL (полный URL с https и www/без) | На странице с noindex Yoast canonical не выводит | [canonical](https://yoast.com/help/canonical-urls-in-yoast-seo/) |
| noindex страницы | Редактор → Yoast SEO → Advanced → «Allow search engines to show this content in search results?» → No | Advanced по умолчанию видят только editor/admin. Страница уходит и из sitemap | [noindex](https://yoast.com/help/how-do-i-noindex-urls/) |
| noindex типа страниц | Yoast SEO → Settings → Content types → (тип) или Categories & tags → выключить переключатель → Save changes. Архивы автора/дат: раздел Advanced | | [noindex](https://yoast.com/help/how-do-i-noindex-urls/) |
| robots.txt | Yoast SEO → Tools → File editor (создать/править) | Пункта нет, если правка файлов в WP запрещена. Если файл не записывается, править на сервере | [robots](https://yoast.com/help/how-to-edit-robots-txt-through-yoast-seo/) |
| sitemap.xml | Yoast SEO → Settings → Site features → Technical SEO → XML sitemaps (вкл/выкл). Адрес `/sitemap_index.xml` | Заменяет wp-sitemap (с 14.7). Перед включением выключить другие плагины карт и удалить физические sitemap-файлы | [sitemaps](https://yoast.com/help/xml-sitemaps-in-the-wordpress-seo-plugin/), [dev](https://developer.yoast.com/features/yoast-seo-abilities/feature-toggles/) |
| 301-редиректы | Только Premium: Yoast SEO → Redirects (Redirect Type 301, Old URL, New URL, Add redirect) | В бесплатном тарифе нет | [redirects](https://yoast.com/help/my-redirects-do-not-work/) |
| JSON-LD | Автоматический граф: WebPage, WebSite, Organization/Person. Кто сайт: Yoast SEO → Settings → Site representation. Тип по умолчанию: Settings → Content types → (тип) → Schema; для одной записи: боковая панель Yoast → Schema | Своё поле для произвольного кода в бесплатном тарифе в документации не нашла | [content types](https://yoast.com/help/yoast-seo-search-appearance-content-types-video-explanation/), [schema dev](https://developer.yoast.com/features/schema/plugins/yoast-seo/) |
| FAQ-блок | Блок «FAQ» (Yoast Structured Data blocks) в блочном редакторе, бесплатно, даёт FAQPage в граф | Google убрал FAQ-сниппеты в мае 2026, разметка теперь для понимания ИИ/поиском | [faq](https://yoast.com/how-to-build-an-faq-page/), [faq block](https://yoast.com/features/structured-data-blocks/faq-block/) |
| Коды GSC / Bing | Yoast SEO → Settings → Site connections → поля Google, Bing (также Baidu, Yandex, Pinterest) → Save changes | Google: вставлять meta-тег целиком (так в инструкции). Тег выводится только на главной | [GSC](https://yoast.com/help/how-to-add-your-website-to-google-search-console/), [Bing](https://yoast.com/help/how-to-connect-your-website-to-bing-webmaster-tools/) |
| llms.txt | Yoast SEO → Settings → Site features → AI tools → LLMS.txt (переключатель) → Save changes. Режим авто (cornerstone, обновление раз в неделю) или ручной выбор страниц. С версии 25.3 (10.06.2025) | Нет для multisite. «couldn't be auto-generated» = права на файлы сервера. Бесплатно ли: в статье не сказано | [llms](https://yoast.com/help/enable-llmstxt/), [25.3](https://developer.yoast.com/changelog/yoast-seo/25.3/) |

## Rank Math

Многие пункты видны только в Advanced Mode (переключатель вверху справа на Rank Math SEO → Dashboard). Модули включаются в Rank Math SEO → Dashboard → Modules.

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title, description | Редактор → иконка Rank Math → General → Edit Snippet → Title, Description → Update. Classic Editor: метабокс под текстом | Пустой description: шаблон → excerpt → первый абзац | [meta tags](https://rankmath.com/kb/seo-meta-tags/) |
| Шаблоны | Rank Math SEO → Titles & Meta → Global Meta / Homepage / Posts / Pages / Products / таксономии. Переменные через стрелку справа от поля, `%sep%` | Global Meta → Capitalize Titles делает Каждое Слово С Большой | [titles](https://rankmath.com/kb/titles-and-meta/), [meta tags](https://rankmath.com/kb/seo-meta-tags/) |
| canonical | Редактор → Rank Math → Advanced → Canonical URL | Advanced только в Advanced Mode. Запись с чужим canonical выпадает из sitemap | [advanced mode](https://rankmath.com/kb/advanced-mode/), [url not in sitemap](https://rankmath.com/kb/url-not-in-sitemap/) |
| noindex | Страница: Rank Math → Advanced → Robots Meta → No Index. Тип: Titles & Meta → (тип) → Robots Meta → Custom | noindex = выпадает из sitemap | [titles](https://rankmath.com/kb/titles-and-meta/), [url not in sitemap](https://rankmath.com/kb/url-not-in-sitemap/) |
| robots.txt | Rank Math SEO → General Settings → Edit robots.txt (нужен Advanced Mode) | Файл виртуальный: если в корне есть физический robots.txt, правки не работают, его надо удалить по FTP | [robots](https://rankmath.com/kb/how-to-edit-robots-txt-with-rank-math/), [general](https://rankmath.com/kb/general-settings/) |
| sitemap.xml | Rank Math SEO → Sitemap Settings. Адрес `/sitemap_index.xml` | Новые записи не видны = кэш: исключить sitemap из кэширования | [sitemaps](https://rankmath.com/kb/configure-sitemaps/) |
| 301-редиректы | Включить модуль Redirections (Dashboard → Modules), затем Rank Math SEO → Redirections → Add New → Redirection Type 301. Авто-301 при смене слага: General Settings → Redirections → Auto Post Redirect | Платный тариф: импорт CSV, категории, расписание, Sync to .htaccess | [redirections](https://rankmath.com/kb/setting-up-redirections/), [general](https://rankmath.com/kb/general-settings/) |
| JSON-LD | Тип по умолчанию: Titles & Meta → Posts (Pages...) → Schema Type. Для записи: вкладка Schema в метабоксе (Schema Generator). Бесплатно: Article, Product, Service, Person/Organization, LocalBusiness (Local SEO), Breadcrumb и др. | Custom Schema Builder, импорт JSON-LD, несколько схем на странице, шаблоны = только платный тариф | [schema](https://rankmath.com/kb/rich-snippets/), [generator](https://rankmath.com/kb/schema-generator/) |
| FAQ-блок | Блок «FAQ by Rank Math» в блочном редакторе (нужен модуль Schema). В бесплатном тарифе FAQ только так | Блок + FAQ из Schema Generator = ошибка Duplicate Field FAQPage, одно удалить. Google FAQ-сниппеты не показывает | [faq block](https://rankmath.com/kb/faq-schema-block/) |
| Коды GSC / Bing | Rank Math SEO → General Settings → Webmaster Tools → поле Google Search Console / Bing → Save Changes | Не верифицируется: проверить тег в коде, очистить кэш сайта и сервера | [verify](https://rankmath.com/kb/google-site-verification/), [general](https://rankmath.com/kb/general-settings/) |
| llms.txt | Rank Math SEO → Dashboard → модуль LLMS Txt (Advanced Mode) → General Settings → Edit llms.txt: типы записей, таксономии, лимит (100), доп. текст → Save. Адрес `/llms.txt` | По умолчанию пустой, пока не настроишь. noindex-записи не попадают. «Advanced llms.txt Generator» в платном тарифе | [llms](https://rankmath.com/kb/llms-txt/), [general](https://rankmath.com/kb/general-settings/) |

## Многоязычность (hreflang)

| Плагин | Где | Ловушка | Источник |
|---|---|---|---|
| WPML | Выводит hreflang сам. WPML → Settings → URLs and SEO → SEO Options: «Display alternative languages in the HEAD section» (вкл. по умолч.). Формат URL: папки / домены / `?lang=` | С WPML SEO + картой Yoast/Rank Math hreflang переезжает в sitemap, из head снимается. Региональные коды (fr-ca) в WPML → Settings → Languages, проверки формата нет | [urls-seo](https://wpml.org/documentation/customizing-wpml/urls-slugs-seo/), [wpml seo](https://wpml.org/documentation/wpml-core-and-add-on-plugins/wpml-seo/) |
| Polylang | Выводит hreflang сам. URL: Languages → Settings → URL modifications | x-default только на главной; `en` → `en-GB` только кодом (фильтр `pll_rel_hreflang_attributes`) | [hreflang](https://polylang.pro/hreflang-tag-attributes-and-polylang-everything-you-need-to-know/), [filters](https://polylang.pro/doc/filter-reference/) |

## WooCommerce коротко
- Товар и категория товаров: SEO-поля там же, где у записи (панель Yoast → Search appearance; Rank Math → Edit Snippet), canonical в Advanced. [Yoast](https://yoast.com/help/how-do-i-change-the-woocommerce-shop-page-title/), [Rank Math](https://rankmath.com/kb/how-to-set-product-meta-description/)
- Шаблоны: Yoast → Settings → Content types → Products; Rank Math → Titles & Meta → Products.
- Страница Shop (Yoast): Settings → Content types → Products → ссылка на Shop page → боковая панель → Search appearance. [Yoast](https://yoast.com/help/how-do-i-change-the-woocommerce-shop-page-title/)

## Ловушки
- Два SEO-плагина сразу (Yoast + Rank Math, или + All in One SEO): двойные title/description/canonical/schema и две карты. Оставить один. (вывод по логике, явной статьи «не ставьте два» в офиц. документации не нашла)
- «Discourage search engines» (Settings → Reading) часто забыта после разработки: весь сайт noindex и wp-sitemap выключен. Проверять первым делом.
- Физический robots.txt в корне перекрывает виртуальный от WP и Rank Math. Правки в плагине «не работают» = есть файл.
- Кэш-плагины и кэш хостинга: sitemap, verification-тег и llms.txt могут отдаваться старыми. Чистить кэш, sitemap исключить из кэша (Rank Math KB).
- Title темы vs плагина: старые темы пишут `<title>` руками без `title-tag`, тогда SEO-title плагина не применяется или title двоится. Проверять код страницы.
- Смена Permalinks на живом сайте = все URL новые без редиректов.
- Yoast: на noindex-странице нет canonical; Redirects только в Premium.
- Rank Math: без Advanced Mode не видно Advanced tab, robots.txt, Redirections, llms.txt.
- FAQ: два источника FAQPage (блок + генератор) = ошибка дубля.
- Мультиязык: hreflang уже выводит WPML/Polylang, вручную не добавлять второй раз.

## Не подтверждено документацией
- Есть ли в ядре WordPress поле meta description и правило вывода H1: в офиц. доках не нашла (по факту поля нет).
- Yoast: бесплатен ли llms.txt (статья молчит), что будет при физическом llms.txt; вставлять в поле Bing тег целиком или только код.
- Rank Math: бесплатен ли базовый модуль LLMS Txt (KB молчит; платный тариф упоминает «Advanced» генератор); выключает ли он wp-sitemap.xml; бесплатен ли Auto Post Redirect.
- Polylang: hreflang в бесплатном тарифе или только в платном (офиц. статья говорит «автоматически» без уточнения).
- WPML: x-default (на странице URLs and SEO не описан).
- Произвольный JSON-LD в бесплатном Yoast.
→ В этих случаях просить скриншот экрана.
