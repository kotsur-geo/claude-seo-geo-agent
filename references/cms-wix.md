# Wix · где что лежит в админке

Версии: облачный Wix, три редактора: Wix Editor, Wix Studio (Studio Editor), Wix Harmony (новый). Дашборд один: раздел SEO теперь называется **SEO & GEO** · Проверено по документации: 2026-12-15
Как узнать: в коде страницы адреса static.wixstatic.com / parastorage.com, meta generator «Wix.com Website Builder» (не из документации, проверить по коду). Версии у Wix нет; спросить, в каком редакторе сайт (Wix Editor, Studio или Harmony): пути к SEO страницы разные.
Нет поля / другая версия / путь не совпал → попроси скриншот экрана, путь не придумывай.

Сокращения путей в редакторе (SEO одной страницы):
- **Wix Editor:** Pages & Menu → More Actions (…) у страницы → SEO basics
- **Studio Editor:** Pages → More Actions (…) у страницы → SEO Basics
- **Harmony:** Page (выпадашка слева сверху) → More Actions у страницы → SEO and accessibility → SEO

| Что | Где (путь в админке) | Ловушка | Источник |
|---|---|---|---|
| title, description страницы | Редактор: SEO basics одной страницы (см. сокращения выше). Harmony: … → SEO → Set title tag / Add meta description | Для товаров, постов и т.п. есть шаблоны: SEO & GEO → Tools and settings → SEO Settings → Edit by page type → тип → Customize defaults → Edit у «Basics & social share» (переменные через «+ Add Variable») | [SEO Settings](https://support.wix.com/en/article/customizing-your-seo-settings-1420929), [Harmony](https://support.wix.com/en/article/wix-harmony-editor-optimizing-your-site-with-seo) |
| Много страниц сразу | SEO & GEO → Tools and settings → SEO Settings → вкладка Edit by Page → страница → Basics / Advanced / Social share | - | [SEO Settings](https://support.wix.com/en/article/customizing-your-seo-settings-1420929) |
| H1 | Выделить текст → Edit Text → SEO & accessibility → «Choose HTML tag» → H1 (Wix Editor). Studio: Edit Text → Inspector → HTML tag. Harmony: Text styles на панели действий, или SEO → Organize heading structure | H1 задаётся тегом текстового элемента, а не полем SEO. Пустые строки со стилем H1 дают пустые теги H1. Проверка: исходный код страницы, поиск «&lt;h1» | [Heading tags](https://support.wix.com/en/article/managing-your-pages-heading-tags) |
| canonical | SEO basics страницы → Advanced SEO → Additional Tags → canonical → Edit → Tag Value → Apply. Сброс: Reset to Default | По умолчанию сам, на себя. Если поменять canonical, страница может выпасть из sitemap | [canonical](https://support.wix.com/en/article/changing-the-canonical-tags-for-your-sites-pages) |
| noindex страницы | SEO basics страницы → Advanced SEO → Robots Meta Tag → noindex. Harmony: … → SEO → выключить «Let search engines index this page» | Товары, категории, посты, услуги: из их раздела в дашборде → Edit SEO Settings → Advanced → Robots Meta Tag | [robots meta](https://support.wix.com/en/article/using-the-robots-meta-tag) |
| noindex типа страниц | SEO & GEO → Tools and settings → SEO Settings → тип → Customize Defaults → Edit у Robots meta tag. Или выключить «Let search engines index your page(s)». Пачкой: Edit by Page → выбрать → Set indexable status → Block indexing | - | [robots meta](https://support.wix.com/en/article/using-the-robots-meta-tag), [SEO Settings](https://support.wix.com/en/article/customizing-your-seo-settings-1420929) |
| robots.txt | SEO & GEO → Tools and settings → Robots.txt Editor → View File. Сброс: Reset to Default | По умолчанию всё открыто и есть ссылка на sitemap. Поддержка Wix за правки robots не отвечает | [robots.txt](https://support.wix.com/en/article/editing-your-sites-robotstxt-file) |
| sitemap.xml | Сам: домен/sitemap.xml (это индекс; внутри pages-sitemap.xml, blog-posts-sitemap.xml, store-products-sitemap.xml и т.д.). Отдельного редактора нет | Wix сам отправляет sitemap в Google после SEO Setup Checklist. Изменённый canonical убирает страницу из sitemap | [sitemap](https://support.wix.com/en/article/understanding-your-sites-sitemap-file) |
| hreflang, мультиязычность | Приложение Wix Multilingual. hreflang и x-default Wix ставит сам. Структура адресов: дашборд → Multilingual → Settings → Edit у URL structure: Subdirectories (/fr, по умолчанию), Subdomains (fr.домен), Language parameters (?lang=fr) | ?lang= не использовать: Google считает дублями. Поддомены: нужен Premium или Studio план, не работают при подключении домена «pointing». SEO каждого языка: переключить язык в редакторе → SEO basics страницы | [URL structure](https://support.wix.com/en/article/wix-multilingual-editing-your-multilingual-sites-url-structure), [SEO мультиязычный](https://support.wix.com/en/article/wix-multilingual-optimizing-seo-settings-for-multilingual-sites) |
| 301-редиректы | SEO & GEO → Tools and settings → URL Redirect Manager | Только с подключённым своим доменом. До 5000 редиректов. С главной нельзя. При смене slug страницы 301 ставится сам, у постов блога НЕТ: делать руками | [301](https://support.wix.com/en/article/setting-up-a-301-redirect-for-a-page-on-your-site) |
| JSON-LD (одна страница) | SEO basics страницы → Advanced SEO → Structured Data Markup → + Add New Markup → вставить JSON-LD → Apply | Только JSON-LD, до 7000 символов на разметку, до 5 разметок на страницу. Разметка должна совпадать с видимым текстом | [structured data](https://support.wix.com/en/article/adding-structured-data-markup-to-your-sites-pages-2546962) |
| JSON-LD (тип страниц) | SEO & GEO → Tools and settings → SEO Settings → Edit by page type → тип → Customize defaults → Edit у Structured data markup | Сам ставит: Product (Stores), Article/BlogPosting (Blog), Course (Bookings), Event (Events), Images (Portfolio). Пресет можно Include/Exclude | [пресеты](https://support.wix.com/en/article/understanding-preset-markups-for-your-sites-pages) |
| Код в HEAD | Settings → Development & integrations → Custom Code → + Add Custom Code → Place Code in: Head → All pages или Choose specific pages | Нужен опубликованный сайт с подключённым доменом | [Custom Code](https://support.wix.com/en/article/embedding-custom-code-on-your-site) |
| Доп. meta / link теги | SEO Settings → тип → Additional meta tags → + Add New Tag, или SEO basics страницы → Advanced SEO → Additional Tags | До 10 тегов, только &lt;meta&gt; и &lt;link&gt; | [SEO Settings](https://support.wix.com/en/article/customizing-your-seo-settings-1420929) |
| FAQ-блок | Приложение Wix FAQ из App Market | В документации ни слова про SEO и FAQPage-разметку: FAQPage добавлять JSON-LD вручную. AI-разметка FAQPage есть только у постов блога | [FAQ app](https://support.wix.com/en/article/about-the-wix-faq-app) |
| Google Search Console, Bing, Yandex | SEO & GEO → Tools and settings → Site Verification → раскрыть поисковик → вставить тег → Save | Поддерживает Google, Bing, Yandex, Pinterest, Naver. Тег ставится в код главной; удалишь тег, потеряешь подтверждение. Сайт должен быть опубликован | [Site Verification](https://support.wix.com/en/article/verifying-your-site-with-the-wix-site-verification-tool) |
| favicon | Settings → Website settings → Favicon → Upload Image | Нужен Premium + подключённый домен + публикация. Квадрат, кратно 48 px (48, 96, 144) | [favicon](https://support.wix.com/en/article/wix-editor-changing-your-favicon) |
| llms.txt | Штатно, делает сам: SEO & GEO → Tools and settings → Go to llms.txt → View File. Выключить: тумблер «Use your llms.txt file». Править: More Actions → Edit file | Нужен Premium с подключённым доменом и включённая индексация. После ручной правки файл перестаёт обновляться сам (вернуть: Reset to Default). Свой файл в корень положить нельзя, только через этот редактор | [llms.txt](https://support.wix.com/en/article/understanding-your-sites-llms-txt-file) |

## Ловушки
- **Раздел переименован.** Старые инструкции пишут «Marketing & SEO → SEO» или «SEO Dashboard»; сейчас в дашборде **SEO & GEO → Tools and settings**.
- **Три редактора, разные пути.** Wix Editor (Pages & Menu), Studio (Pages, Inspector), Harmony (Page → SEO and accessibility). Сначала узнать редактор, потом давать путь.
- **H1 = тег текста.** Название страницы и title не делают H1. Частые проблемы: H1 нет вовсе, несколько H1, пустой H1 из пустой строки со стилем H1.
- **Бесплатный адрес wixsite.com.** 301, favicon, llms.txt, Custom Code работают только с Premium и подключённым доменом.
- **Посты блога:** смена slug не ставит 301 сама.
- **Свой canonical** выкидывает страницу из sitemap.
- **Мультиязычность на ?lang=** даёт дубли. Менять на подкаталоги (Wix ставит 301 сам при переходе).
- **Studio-ветка сайта Wix Editor:** при публикации ветки меняются title и slug, видимость в поиске идёт по опубликованной ветке. Дизайн и контент страниц в Studio-ветку не переносятся, вернуться к ветке Wix Editor после публикации нельзя: перед публикацией сверить title, slug, меню и тексты со старой веткой. [ветки](https://support.wix.com/en/article/studio-editor-about-studio-branches-of-wix-editor-sites)
- **Поддержка Wix не помогает** с robots.txt, robots meta и structured data: ошибки тут на нас.

## Не подтверждено документацией
- Признаки Wix в коде (meta generator, wixstatic.com): не из официальной документации.
- Убирает ли noindex страницу из sitemap.
- Можно ли руками править hreflang.
- Выводит ли приложение Wix FAQ разметку FAQPage.
- Адрес llms.txt (по смыслу домен/llms.txt, в статье прямо не сказано), есть ли llms-full.txt, точный тариф.
- Пути структурированных данных и canonical в Harmony (статья отсылает в дашборд без шагов).
- Нужен ли Premium для Custom Code (статья требует только домен и публикацию).
- Импорт редиректов из CSV (в статье про 301 не упомянут).
