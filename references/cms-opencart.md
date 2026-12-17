# OpenCart · где что лежит в админке

Версии: OpenCart 3.0.x (сверено с кодом 3.0.5.1) и 4.x (сверено с кодом 4.1.0.4; docs.opencart.com описывает 4-ю версию) · Проверено по документации и официальному GitHub: 2026-12-15
Как узнать: в коде страницы пути `catalog/view/javascript/...` и `catalog/view/theme/...` (3.x), адреса вида `index.php?route=product/product&product_id=42`, если ЧПУ выключены. Версия: внизу админки строка «Version 3.0.x / 4.x», в файле `index.php` строка `define('VERSION', ...)`. 3.x и 4.x различаются: в 4.x иконка и мета главной на вкладке General, в 3.x иконка на вкладке Image.
Нет поля / другая версия / путь не совпал (особенно на русских и украинских сборках ocStore и на платных темах) → попроси скриншот экрана, путь не придумывай.

Сокращения источников: [D-settings](https://docs.opencart.com/admin-interface/system/settings.md), [D-server](https://docs.opencart.com/admin-interface/system/settings/server.md), [D-product](https://docs.opencart.com/admin-interface/overview/products/product-form-tabs.md), [D-category](https://docs.opencart.com/admin-interface/overview/categories.md), [D-info](https://docs.opencart.com/admin-interface/overview/information.md), [D-seourl](https://docs.opencart.com/design/seo-url.md), [D-lang](https://docs.opencart.com/admin-interface/system/localization/languages.md). Код: [3.0.5.1](https://github.com/opencart/opencart/tree/3.0.5.1/upload), [4.1.0.4](https://github.com/opencart/opencart/tree/4.1.0.4/upload). Все проверены 2026-12-15.

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title, description главной | System → Settings → Edit (карандаш у магазина) → вкладка General: Meta Title, Meta Tag Description, Meta Tag Keywords | В 4.x поля отдельно на каждый язык. Meta Title обязательный | [D-settings](https://docs.opencart.com/admin-interface/system/settings.md), код setting.twig 3.0.5.1 / 4.1.0.4 |
| title, description товара | Catalog → Products → Edit → вкладка General: Meta Tag Title, Meta Tag Description (на каждый язык) | Title страницы берётся из Meta Tag Title, а H1 из Product Name. Шаблона, который собирает title сам, штатно нет | [D-product](https://docs.opencart.com/admin-interface/overview/products/product-form-tabs.md), код catalog/controller/product/product.php |
| title, description категории | Catalog → Categories → Edit → вкладка General: Meta Tag Title, Meta Tag Description | H1 = Category Name | [D-category](https://docs.opencart.com/admin-interface/overview/categories.md) |
| title, description статической страницы | Catalog → Information → Edit → основная вкладка: Meta Tag Title, Meta Tag Description | H1 = Information Title | [D-info](https://docs.opencart.com/admin-interface/overview/information.md) |
| H1 | Отдельного поля H1 нет: H1 товара = Product Name, категории = Category Name, страницы = Title | На главной в стандартной теме H1 нет вообще, кроме случая «нет логотипа»: тогда название магазина в H1 в шапке на всех страницах (второй H1) | код header.twig и home.twig 3.0.5.1 / 4.1.0.4 |
| Блог (только 4.x) | CMS → Articles / Topics: Meta Tag Title, Meta Tag Description, Keyword | В 3.x штатного блога нет → модуль | код admin/language/en-gb/cms/article.php 4.1.0.4 |
| ЧПУ (SEO URL) включить | System → Settings → Edit → вкладка Server → Use SEO URLs = Yes | Без переименования `.htaccess.txt` в `.htaccess` (Apache, mod_rewrite) все ЧПУ отдают 404 | [D-server](https://docs.opencart.com/admin-interface/system/settings/server.md) |
| Адрес (slug) товара/категории/страницы | Карточка → вкладка SEO → Keyword (на каждый магазин и язык) | Должен быть уникален в связке магазин+язык. В 4.x только буквы (латиница, кириллица, греческий), цифры, `-`, `_`, `/` | [D-seourl](https://docs.opencart.com/design/seo-url.md), код oc_validate_path 4.1.0.4 |
| Все ЧПУ списком | Design → SEO URL (Store, Language, Key, Value, Keyword, Sort Order) | Смена Keyword ломает старые ссылки, нужен 301 | [D-seourl](https://docs.opencart.com/design/seo-url.md) |
| canonical | Ставит сама CMS: товар (по product_id), категория (с номером страницы), главная в 3.x. Поля в админке нет | На странице Information canonical нет (3.x и 4.x); на главной в 4.1 canonical нет | код product.php, category.php, information.php, home.php 3.0.5.1 / 4.1.0.4 |
| noindex | Штатного поля нет ни на странице, ни на типе страниц | Поле Robots на вкладке Server в 3.x это НЕ robots.txt и не noindex: список ботов, которым не выдаётся сессия | код language setting.php 3.0.5.1 (help_robots) |
| robots.txt | Файл `robots.txt` в корне установки, правится через FTP/хостинг. В админке редактора нет | По умолчанию закрывает `?page=` (пустой), sort, order, limit, filter_name, поиск; в 4.x ещё filter_group | код upload/robots.txt 3.0.5.1 / 4.1.0.4 |
| sitemap.xml 3.x | Extensions → Extensions → тип Feeds → Google Sitemap → Edit → Status. Адрес: `/index.php?route=extension/feed/google_sitemap` (поле Data Feed Url) | Адрес не `/sitemap.xml`: его и указывать в GSC и robots.txt, или ставить модуль | код admin/controller/extension/feed/google_sitemap.php 3.0.5.1 |
| sitemap.xml 4.x | Штатного фида нет: папка extension/opencart/.../feed в 4.1.0.4 пустая → модуль из Marketplace | | код 4.1.0.4 |
| hreflang, мультиязычность | Языки: System → Localization → Languages. hreflang штатно не выводится | В 4.x язык сидит в адресе (SEO URL с ключом `language`, по умолчанию `en-gb`): адреса вида `/en-gb/product/...` | [D-lang](https://docs.opencart.com/admin-interface/system/localization/languages.md), код header.php и opencart-en-gb.sql 4.1.0.4 |
| 301-редиректы | Штатно нет. Документация сама советует «set up 301 redirects» при смене Keyword, но инструмента нет → модуль или `.htaccess` | | [D-seourl](https://docs.opencart.com/design/seo-url.md) |
| JSON-LD | Штатного поля нет, CMS JSON-LD не выводит. Только правка темы (`header.twig`, шаблон товара) или модуль | Платные темы часто добавляют свою разметку: проверить, чтобы не было двух Product | код header.twig 4.1.0.4 |
| FAQ-блок | Штатного FAQ-блока и FAQPage нет. Текст FAQ можно вписать в Description, разметка через тему/модуль | | в документации не нашла |
| Код Google / Bing | Поля в админке нет. Мета-тег в `<head>` файла темы `common/header.twig` (3.x: `catalog/view/theme/<тема>/template/common/header.twig`; 4.x: `catalog/view/template/common/header.twig`), либо HTML-файл в корень через FTP | Если тег не появился: где сбросить кэш темы, в документации не нашла → попросить скриншот | код header.twig |
| favicon | 3.x: System → Settings → Edit → вкладка Image → Icon. 4.x: вкладка General → Icon | Подсказка в админке: PNG 16×16 | код setting.twig 3.0.5.1 / 4.1.0.4, [D-settings](https://docs.opencart.com/admin-interface/system/settings.md) |
| llms.txt | Через FTP/хостинг в корень установки (рядом с `index.php`, `robots.txt`) | Корень OpenCart это и есть корень сайта, файл отдаётся как есть | структура upload/ в GitHub |

## Ловушки
- `.htaccess.txt` не переименован → Use SEO URLs включены, а ЧПУ отдают 404. Проверка: открыть любую ЧПУ-ссылку.
- Дубли: один товар открывается по `index.php?route=product/product&product_id=N`, по ЧПУ, и с `path=` категории. Canonical на товаре спасает (строится по product_id), но на Information и главной 4.x его нет.
- H1: на главной стандартной темы H1 нет; без логотипа название магазина уходит в H1 шапки на всех страницах.
- Title в шаблонах не собирается: пустой Meta Tag Title = пустой/технический title. В 3.x и 4.x админка требует Meta Tag Title у товара (1-255 знаков), но товары, залитые импортом в базу, эту проверку обходят: проверить.
- Пагинация категорий: canonical ведёт на `&page=N` (своя страница), а robots.txt закрывает только пустой `?page=`. Фильтры и сортировки закрыты в robots.txt.
- Поле Robots на вкладке Server путают с robots.txt.
- Переход 3.x → 4.x меняет вид адресов (префикс языка `/en-gb/` и сегменты маршрутов `product`, `catalog` из таблицы SEO URL в установке по умолчанию) → нужен план 301 до обновления.
- Мультимагазин: Keyword задаётся отдельно на каждый магазин и язык, пустая клетка = адрес с параметрами.
- ocStore (русская сборка): официальный GitHub `myopencart/ocStore` есть только для 2.x; там у товара есть отдельное поле «HTML-тег H1» (meta_h1) и русские подписи «HTML-тег Title», «Мета-тег Description», «SEO URL». Для ocStore 3.x официальной документации не нашла → скриншот.

## Не подтверждено документацией
- Точное место кнопки сброса кэша тем в 4.x и нужен ли он после правки header.twig.
- Как именно 4.x собирает итоговый адрес из сегментов SEO URL (вид `/en-gb/product/macbook` выведен из таблицы по умолчанию, проверять на живом сайте).
- Отдельная вкладка «Store» на странице Information (документация называет её то Store, то Data).
- ocStore 3.x/4.x: поля H1, noindex, sitemap, редиректы. Украинская сборка ocStore-Ukraine заброшена с 2017.
