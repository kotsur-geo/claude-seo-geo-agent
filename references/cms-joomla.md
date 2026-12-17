# Joomla 4 / 5 · где что лежит в админке

Версии: Joomla 4.4 и 5.x (уже вышла и Joomla 6.x, пути в справке те же, но отдельно не сверяла) · Проверено по документации: 2026-12-15
Как узнать: в коде страницы `<meta name="generator" content="Joomla! - Open Source Content Management">` (версию туда пишет только если включено Joomla Version в Global Configuration), блок `<script type="application/json" class="joomla-script-options new">`, пути `/media/system/js/`, `/media/templates/site/...`, `/components/com_...`. Шаблон Helix Ultimate: пути `/templates/<имя>/` и кнопка Template Options в стиле шаблона.
Версия точно: System → Information Panel → System Information (попросить скрин у владельца).
Нет поля / другая версия / путь не совпал → попроси скриншот экрана, путь не придумывай.

Справка ядра: docs.joomla.org закрыт для автоматов (403), тексты взяты с тех же страниц через официальный прокси help.joomla.org (`/proxy?keyref=Help5.x:...`) и из кода/языковых файлов github.com/joomla/joomla-cms (ветка 5.4-dev, тег 4.4.14).

## Штатно (ядро)

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title статьи | Если у статьи свой пункт меню: Menus → [меню] → пункт → вкладка Page Display → Browser Page Title. Если статья открыта через блог/категорию: Content → Articles → статья → вкладка Options → Browser Page Title | Поле статьи работает только при просмотре через «чужой» пункт меню (не single article). Пусто → берётся название пункта меню / статьи | [меню](https://help.joomla.org/proxy?keyref=Help5.x:Menu_Item:_New_Item&lang=en), [статья](https://help.joomla.org/proxy?keyref=Help5.x:Articles:_Edit&lang=en) |
| H1 | Menus → пункт → Page Display → Show Page Heading + Page Heading (текст H1, «usually displayed inside H1») | Show Page Heading = No → в шаблоне H1 = заголовок статьи или пропадает. Проверять по коду | [меню](https://help.joomla.org/proxy?keyref=Help5.x:Menu_Item:_New_Item&lang=en) |
| Имя сайта в title | System → Global Configuration → Site → SEO → Site Name in Page Titles (No / Before / After). По умолчанию No | Включено → все title длиннее на имя сайта | [Global Config](https://help.joomla.org/proxy?keyref=Help5.x:Site_Global_Configuration&lang=en), [дефолт в установщике](https://github.com/joomla/joomla-cms/blob/5.4-dev/installation/src/Model/ConfigurationModel.php) |
| meta description | Страница меню: Menus → пункт → вкладка Metadata → Meta Description. Статья: Content → Articles → статья → вкладка Publishing → Meta Description. Категория: Content → Categories → категория → Publishing → Meta Description. Сайт целиком: System → Global Configuration → Site → Metadata → Site Meta Description | Пусто везде → на всех страницах одно общее описание сайта | [меню](https://help.joomla.org/proxy?keyref=Help5.x:Menu_Item:_New_Item&lang=en), [статья](https://help.joomla.org/proxy?keyref=Help5.x:Articles:_Edit&lang=en), [категория](https://help.joomla.org/proxy?keyref=Help5.x:Articles:_Edit_Category&lang=en) |
| canonical | Штатного поля на странице нет. System → Manage → Plugins → System - SEF → Site Domain: если заполнено, ядро ставит canonical = этот домен + текущий путь И query (?...) | Без Site Domain canonical ядро не ставит. С ним canonical копирует текущий адрес с параметрами, дубли не склеивает | [код плагина](https://github.com/joomla/joomla-cms/blob/5.4-dev/plugins/system/sef/src/Extension/Sef.php), [подписи](https://github.com/joomla/joomla-cms/blob/5.4-dev/administrator/language/en-GB/plg_system_sef.ini) |
| noindex страницы | Menus → пункт → Metadata → Robots; статья: Publishing → Robots; категория: Publishing → Robots (noindex, follow и т.д.) | По умолчанию Use Global | [статья](https://help.joomla.org/proxy?keyref=Help5.x:Articles:_Edit&lang=en) |
| noindex по типу / весь сайт | Весь сайт: System → Global Configuration → Site → Metadata → Robots. Для типа (все статьи/категории компонента): Content → Articles → Options (Use Global у категории ссылается на Options компонента) | Глобальный Robots = noindex после разработки: частая причина «сайт не в индексе» | [Global Config](https://help.joomla.org/proxy?keyref=Help5.x:Site_Global_Configuration&lang=en), [категория](https://help.joomla.org/proxy?keyref=Help5.x:Articles:_Edit_Category&lang=en) |
| robots.txt | Файл `robots.txt` в корне сайта, правится через FTP / файловый менеджер хостинга. При установке ядро переименовывает `robots.txt.dist` в `robots.txt`, при обновлении свой robots.txt не трогает, новый лежит рядом как `.dist` | В админке редактора нет (в документации не нашла) | [установщик](https://github.com/joomla/joomla-cms/blob/5.4-dev/installation/src/Model/CleanupModel.php), [robots.txt.dist](https://github.com/joomla/joomla-cms/blob/5.4-dev/robots.txt.dist) |
| sitemap.xml | Штатно нет. Расширения ниже (OSMap, JSitemap, 4SEO) | Адрес зависит от расширения | [JED OSMap](https://extensions.joomla.org/extension/osmap/) |
| hreflang | System → Manage → Plugins → System - Language Filter: Item Associations, Add Alternate Meta Tags, Add x-default Meta Tag, x-default Language (все по умолчанию Yes/Default). Связи страниц: Components → Multilingual Associations. Код языка в URL: System → Manage → Content Languages → URL Language Code | hreflang выводится только для страниц, у которых есть связь (Association) с переводом, иначе тегов нет | [код плагина](https://github.com/joomla/joomla-cms/blob/5.4-dev/plugins/system/languagefilter/src/Extension/LanguageFilter.php), [подписи](https://github.com/joomla/joomla-cms/blob/5.4-dev/administrator/language/en-GB/plg_system_languagefilter.ini), [Associations](https://help.joomla.org/proxy?keyref=Help5.x:Multilingual_Associations&lang=en) |
| 301-редиректы | System → Manage → Redirects (компонент) + плагин System - Redirect должен быть включён (System → Manage → Plugins). Поля: Expired URL, New URL. Код по умолчанию 301; другие коды только после Options → Activate Advanced Mode | Работает только при Use URL Rewriting = Yes и переименованном `.htaccess`. Expired URL не должен открываться как живая страница | [Redirects](https://help.joomla.org/proxy?keyref=Help5.x:Redirects:_Links&lang=en), [создание](https://help.joomla.org/proxy?keyref=Help5.x:Redirects:_New_or_Edit&lang=en), [подписи](https://github.com/joomla/joomla-cms/blob/5.4-dev/administrator/language/en-GB/com_redirect.ini) |
| JSON-LD schema | Только Joomla 5+: плагин System - Schema.org (настроить Base Type: Organization / Person). Потом в статье вкладка Schema → Schema Type (Article, BlogPosting, Book, Event, JobPosting, Organization, Person, Recipe, Custom). Custom = поле JSON Code для любого JSON-LD | В Joomla 4 этих плагинов нет. Без настройки системного плагина вкладка просит его настроить | [плагины в репо](https://github.com/joomla/joomla-cms/tree/5.4-dev/plugins/schemaorg), [подписи](https://github.com/joomla/joomla-cms/blob/5.4-dev/administrator/language/en-GB/plg_system_schemaorg.ini), [Custom](https://github.com/joomla/joomla-cms/blob/5.4-dev/administrator/language/en-GB/plg_schemaorg_custom.ini) |
| FAQ + FAQPage | Блок FAQ штатно нет (текст в статье). Разметка: Joomla 5 → Schema → Custom → вставить FAQPage JSON-LD | Вопросы в JSON-LD должны совпадать с видимым текстом | см. строку выше |
| Код GSC / Bing (meta) | Штатного поля в ядре нет (в документации не нашла). Варианты: поле шаблона (Helix ниже) или правка файла шаблона: System → Templates Panel → Site Templates → шаблон → Editor (index.php, в `<head>`) | Правка index.php шаблона слетит при обновлении шаблона; лучше child template (там же кнопка Create Child Template) | [Templates: Customise](https://help.joomla.org/proxy?keyref=Help5.x:Templates:_Customise&lang=en) |
| Код GSC / Bing (файл) | HTML-файл в корень через FTP / файловый менеджер хостинга | Корень из админки Joomla не открыть (в документации не нашла) | - |
| favicon | Стандартный шаблон Cassiopeia берёт `favicon.ico` и `joomla-favicon.svg` из папки images шаблона (по коду). Поля в админке нет → в документации не нашла, попросить скриншот | Заменить файлы в child template, иначе обновление вернёт значок Joomla | [Cassiopeia index.php](https://github.com/joomla/joomla-cms/blob/5.4-dev/templates/cassiopeia/index.php) |
| llms.txt | Файл в корень через FTP / файловый менеджер хостинга, как robots.txt | В .htaccess Joomla реальные файлы отдаются как есть, в index.php не уходят | [htaccess.txt](https://github.com/joomla/joomla-cms/blob/5.4-dev/htaccess.txt) |

## Helix Ultimate (шаблон JoomShaper)

Открыть: System → Templates Panel → Site Templates Styles → стиль Helix → кнопка Template Options (путь к стилям: [справка Joomla](https://help.joomla.org/proxy?keyref=Help5.x:Templates:_Styles&lang=en); название кнопки и вкладки: [JoomShaper](https://www.joomshaper.com/documentation/helix-framework/customization-tips)).

| Что | Где | Ловушка | Источник |
|---|---|---|---|
| Код GSC / Bing, JSON-LD на весь сайт, apple-touch-icon | Template Options → Custom Code → Before </head> | Код попадает на ВСЕ страницы: JSON-LD конкретной страницы сюда не класть. PHP не вставлять. После обновления Helix проверить, что код в поле остался (были жалобы на очистку, не офиц.) | [Custom Code](https://www.joomshaper.com/documentation/helix-framework/custom-code-css-js-meta) |
| Счётчики | Custom Code → After <body> / Before </body> | | там же |
| favicon | Template Options → Basic → Logo → Favicon (в новых версиях Helix поле может быть в Basic → Header: не нашёл, где ожидалось → скриншот). JoomShaper советует ещё favicon.ico 48×48 в корень | | [Basic](https://www.joomshaper.com/documentation/helix-framework/basic) |
| Open Graph статей | Template Options → Blog → опция Open Graph (+ Facebook App ID, Twitter Username) | Стоит SEO-расширение с OG → выключить, иначе теги задвоятся | [Blog](https://www.joomshaper.com/documentation/helix-framework/blog) |
| Скорость | Template Options → Advanced → Compress CSS / JavaScript, Lazy loading | Сжатие JS может ломать анимации | [Advanced](https://www.joomshaper.com/documentation/helix-framework/advanced) |
| Генератор в meta | Языковой оверрайд HELIX_ULTIMATE_GENERATOR_TEXT (Helix 2.0.9+) | | [Customization tips](https://www.joomshaper.com/documentation/helix-framework/customization-tips) |
| schema, canonical, robots | В документации Helix не нашла | | - |

## SP Page Builder (JoomShaper)

| Что | Где | Ловушка | Источник |
|---|---|---|---|
| description, robots, Open Graph | Редактор страницы → Page Settings → SEO: Meta Description, Keywords, Robots, Open Graph Title / Description / Image / Type / Author | Поля title страницы в документации нет. Что главнее (поля SPPB или Metadata пункта меню) → в документации не нашла, сверять по коду страницы | [Page Settings](https://www.joomshaper.com/documentation/sp-page-builder/options-of-sp-page-builder) |
| JSON-LD | Page Settings → Schema: Article, BlogPosting, Book, Event, Organization, Person, Recipe, JobPosting, Custom | Работает только при включённом плагине Joomla Schema.org, то есть Joomla 5+. FAQPage в списке нет | [Schema](https://www.joomshaper.com/documentation/sp-page-builder/options-of-sp-page-builder/schema) |
| FAQ-блок | Аддон Accordion (есть стиль FAQ) | Разметку FAQPage аддон не генерирует (в документации нет); выбор тега H2/H3 для вопросов не описан | [Accordion](https://www.joomshaper.com/documentation/sp-page-builder/addons/content/accordion) |
| Бесплатный и платный тариф | в документации не нашла | | - |

## Расширения для sitemap и schema

| Расширение | Что даёт | Цена | Источник |
|---|---|---|---|
| OSMap (Joomlashack) | XML + HTML sitemap, картинки, Google News; платный тариф: больше сторонних компонентов. J3-J6 | Бесплатно (есть платный тариф) | [JED](https://extensions.joomla.org/extension/osmap/) (сайт Joomlashack закрыт для автоматов) |
| JSitemap Professional (J!Extensions Store) | sitemap, редактор robots.txt, hreflang, Schema.org/OG, meta-дашборд, генерация llms.txt | Платно, 49.99 EUR | [сайт](https://storejextensions.org/extensions/jsitemap_professional.html), [JED](https://extensions.joomla.org/extension/jsitemap) |
| 4SEO (Weeblr) | sitemap с отправкой в Google/Bing, авто-schema для статей, редиректы, canonical, title/description любой страницы. J3-J6 | Платно: $95/год (3 сайта), старший тариф $249/год | [weeblr.com/4seo](https://weeblr.com/4seo) |
| Google Structured Data (Tassos) | Бесплатно: Article, Breadcrumbs, статьи Joomla. Платный тариф: FAQ, LocalBusiness, Product, Custom Code, интеграция с SP Page Builder. J4-J6 | Бесплатный + платный тариф (подписка) | [сравнение тарифов](https://tassos.gr/joomla-extensions/google-structured-data/freevspro) |

## Ловушки
- robots.txt.dist в 4.4.14, 5.4.x и 6.2 одинаковый: закрыты /administrator/, /api/, /bin/, /cache/, /cli/, /components/, /includes/, /installation/, /language/, /layouts/, /libraries/, /logs/, /modules/, /plugins/, /tmp/. /media/, /templates/, /images/ открыты. Если расширение грузит CSS/JS из /components/ или /modules/, Google их не видит: проверить в GSC → Проверка URL.
- Старые сайты (с Joomla 3 до 3.3) при обновлении robots.txt не меняют: там могут быть закрыты /media/, /templates/, /images/. Ядро само об этом предупреждает в панели. Сверить с robots.txt.dist рядом.
- Сайт в подпапке (/joomla/): robots.txt перенести в корень домена и добавить префикс папки ко всем Disallow (написано в самом файле).
- После установки Use URL Rewriting = No: адреса вида /index.php/страница. Включить: Global Configuration → Site → SEO → Use URL Rewriting = Yes И переименовать htaccess.txt в .htaccess (Nginx: настраивать сервер). Иначе и редиректы компонента не работают.
- Смена URL-схемы на живом сайте (включение rewriting, суффикса .html, Content → Articles → Options → Integration → Routing → Remove IDs from URLs, по умолчанию No) меняет адреса всех страниц: заранее план 301.
- Joomla 5.1+: плагин System - SEF → Strict handling of index.php (301 с /index.php/ на чистый адрес), Trailing slash for URLs. 5.2+: Strict Routing (301 с дублирующих адресов на правильный), Enforce a suffix by redirect. На новой установке 5.2+ включены (index.php строго, без слеша в конце, Strict Routing, суффикс), а на сайтах, обновлённых со старых версий, обычно выключены: проверить в плагине. В Joomla 4.4 у плагина только Site Domain. Источник: [base.sql 5.4](https://github.com/joomla/joomla-cms/blob/5.4-dev/installation/sql/mysql/base.sql), [sef.xml](https://github.com/joomla/joomla-cms/blob/5.4-dev/plugins/system/sef/sef.xml).
- Дубли одной статьи через разные пункты меню, категории и параметры (?Itemid=, ?start=, id в адресе): ядро без Strict Routing их не склеивает, а canonical ядра (если задан Site Domain) повторяет текущий адрес с query.
- Мультиязычность: Remove URL Language Code по умолчанию No, значит даже основной язык живёт под префиксом (/en/, /de/). Перевод без Association = нет hreflang. Language Filter включён, а Content Language не опубликован → ошибки на сайте.
- Meta description пустые → везде одно Site Meta Description из Global Configuration (дубли description).
- Helix: Open Graph шаблона + SEO-расширение = двойные og-теги. Сжатие CSS/JS шаблона может ломать скрипты.

## Не подтверждено документацией
- Путь Global Configuration в справке: System → Setup Panel → Global Configuration (подтверждено); путь к Options статей (Content → Articles → кнопка Options) взят по логике справки категорий, отдельной страницы не открывала.
- Где в админке менять favicon стандартного шаблона Cassiopeia (только по коду шаблона).
- Поле для meta-тега верификации GSC/Bing в ядре: нет в справке.
- Загрузка произвольного файла (llms.txt, файл GSC) в корень из админки Joomla: в справке не нашла, только хостинг/FTP.
- SP Page Builder: поле title страницы, приоритет SEO-полей SPPB над Metadata пункта меню, Free/Pro для SEO и Schema.
- Helix Ultimate: schema, canonical, robots, hreflang не описаны.
- OSMap: адрес sitemap по умолчанию и документация (joomlashack.com отдаёт 403 автоматам), данные только из JED.
- JSitemap: совместимость J4/J5 на сайте разработчика не указана (JED пишет J3-J6); адрес sitemap не указан.
- 4SEO: hreflang не упомянут; FAQ-схема не названа.
- Tassos: Free/Pro прочитан по таблице без галочек (пустая клетка = есть) → при покупке сверить глазами.
- Schemantra: не проверяла.
