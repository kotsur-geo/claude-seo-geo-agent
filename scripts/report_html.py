# -*- coding: utf-8 -*-
"""
report_html.py: всё, что агент записал в папку проекта, в красивые страницы для человека.

Человек не открывает .md и .csv: он видит страницы в браузере. Скрипт берёт файл проекта,
отчёты из files/ и замер из zamer/, делает рядом с каждым одноимённый .html и общую
страницу «ОТЧЁТ.html» в папке проекта: оглавление по шагам, все отчёты, таблицы, скрины замера.

Запуск (в конце КАЖДОГО шага и каждой сессии):
    py -X utf8 report_html.py --all "<папка проекта>" --open        (Windows)
    python3 report_html.py --all "<папка проекта>" --open           (macOS / Linux)
Один файл:
    py -X utf8 report_html.py "<путь к файлу .md / .csv / .txt>" --open
Язык отчёта (3.6.0): строка «Язык пользователя: <код>» в файле проекта (en, de, pl, es, fr, it, pt, nl, tr, uk, ru)
или флаг --lang=<код>. Нет ни того, ни другого: русский. Для ru и uk главная страница ОТЧЁТ.html, для остальных REPORT.html.

Только стандартная библиотека Python 3.8+. Ничего не отправляет в интернет.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import csv
import html
import io
import os
import re
import subprocess
import sys
import time

INDEX_NAME = "ОТЧЁТ.html"
INDEX_NAMES = ("ОТЧЁТ.html", "REPORT.html")

# Интерфейс отчёта на языке пользователя. Нет языка в словаре: английский.
UI = {
    "ru": ["← Весь отчёт", "Файл пустой.", "Где мы сейчас", "Все отчёты", "Скрины замеров", "Собрано %s. Нажмите на любой раздел, чтобы открыть.", "SEO/GEO отчёт", "сделан", "в работе", "не начат"],
    "uk": ["← Весь звіт", "Файл порожній.", "Де ми зараз", "Усі звіти", "Скріни замірів", "Зібрано %s. Натисніть на будь-який розділ, щоб відкрити.", "SEO/GEO звіт", "зроблено", "в роботі", "не почато"],
    "en": ["← Full report", "The file is empty.", "Where we are now", "All reports", "Measurement screenshots", "Built %s. Click any section to open it.", "SEO/GEO report", "done", "in progress", "not started"],
    "de": ["← Gesamter Bericht", "Die Datei ist leer.", "Wo wir gerade stehen", "Alle Berichte", "Screenshots der Messung", "Erstellt am %s. Klicken Sie auf einen Abschnitt, um ihn zu öffnen.", "SEO/GEO-Bericht", "erledigt", "in Arbeit", "nicht begonnen"],
    "pl": ["← Cały raport", "Plik jest pusty.", "Gdzie jesteśmy", "Wszystkie raporty", "Zrzuty ekranu z pomiaru", "Zebrano %s. Kliknij dowolną sekcję, aby ją otworzyć.", "Raport SEO/GEO", "zrobione", "w toku", "nie rozpoczęto"],
    "es": ["← Informe completo", "El archivo está vacío.", "Dónde estamos", "Todos los informes", "Capturas de la medición", "Generado el %s. Haz clic en cualquier sección para abrirla.", "Informe SEO/GEO", "hecho", "en curso", "sin empezar"],
    "fr": ["← Rapport complet", "Le fichier est vide.", "Où nous en sommes", "Tous les rapports", "Captures de la mesure", "Généré le %s. Cliquez sur une section pour l'ouvrir.", "Rapport SEO/GEO", "fait", "en cours", "pas commencé"],
    "it": ["← Report completo", "Il file è vuoto.", "A che punto siamo", "Tutti i report", "Screenshot della misurazione", "Generato il %s. Clicca su una sezione per aprirla.", "Report SEO/GEO", "fatto", "in corso", "non iniziato"],
    "pt": ["← Relatório completo", "O arquivo está vazio.", "Onde estamos", "Todos os relatórios", "Capturas da medição", "Gerado em %s. Clique em qualquer seção para abrir.", "Relatório SEO/GEO", "feito", "em andamento", "não iniciado"],
    "nl": ["← Volledig rapport", "Het bestand is leeg.", "Waar we nu staan", "Alle rapporten", "Screenshots van de meting", "Gemaakt op %s. Klik op een onderdeel om het te openen.", "SEO/GEO-rapport", "klaar", "bezig", "niet begonnen"],
    "tr": ["← Tüm rapor", "Dosya boş.", "Şu an neredeyiz", "Tüm raporlar", "Ölçüm ekran görüntüleri", "%s tarihinde oluşturuldu. Açmak için bir bölüme tıklayın.", "SEO/GEO raporu", "tamamlandı", "devam ediyor", "başlanmadı"],
}
# >>> credit: строка автора в подвале каждой страницы отчёта (3.6.3). По лицензии её не удаляют.
CREDIT = {
    "ru": "Сделано с SEO/GEO агентом Anna Kotsur · %s",
    "uk": "Зроблено з SEO/GEO агентом Anna Kotsur · %s",
    "en": "Made with the SEO/GEO agent by Anna Kotsur · %s",
    "de": "Erstellt mit dem SEO/GEO-Agenten von Anna Kotsur · %s",
}
CREDIT_LINK = '<a href="https://annakotsur.com">annakotsur.com</a>'
# <<< credit


def credit():
    if not CREDIT:
        return ""
    return '<p class="made">%s</p>' % (CREDIT.get(LANG) or CREDIT["en"]) % CREDIT_LINK


# Названия разделов (кроме русского). Нет перевода: английский, нет и его: имя файла.
TITLES_I18N = {
    "en": {"seo-geo-project.md": "Project file: where we are, what we decided, what's next", "audit-report.md": "Site diagnosis: score and what gets in the way",
           "pages.csv": "All pages of the site", "zamer-table.csv": "Measurement: what AI answers", "semantics.csv": "What people search for (keywords)",
           "page-map.md": "Page map: which query on which page", "changes.md": "Changes: before and after", "gate-log.txt": "Code check log",
           "recommendations.md": "Recommendations: what to do next for this site", "article-plans.md": "Article plans", "topics-table.csv": "Article topics",
           "plan-3-months.md": "3-month plan", "business-dna.md": "Business and customer profile", "client-research.md": "Customer voice: calls and reviews",
           "semantics-paid.csv": "Queries from paid tools", "link-candidates.csv": "Sites for links and mentions", "paid-spend.csv": "Spend on paid tools",
           "skeptic.md": "Skeptic check", "content-check.md": "Article check"},
    "de": {"seo-geo-project.md": "Projektdatei: wo wir stehen, was beschlossen ist, was als Nächstes kommt", "audit-report.md": "Diagnose der Website: Punktzahl und was stört",
           "pages.csv": "Alle Seiten der Website", "zamer-table.csv": "Messung: was KI antwortet", "semantics.csv": "Wonach Menschen suchen (Suchbegriffe)",
           "page-map.md": "Seitenplan: welche Suchanfrage auf welcher Seite", "changes.md": "Änderungen: vorher und nachher", "gate-log.txt": "Protokoll der Code-Prüfungen",
           "recommendations.md": "Empfehlungen: nächste Schritte für diese Website"},
    "uk": {"seo-geo-project.md": "Файл проєкту: де ми, що вирішили, що далі", "audit-report.md": "Діагноз сайту: бал і що заважає",
           "pages.csv": "Усі сторінки сайту", "zamer-table.csv": "Замір: що відповідає ШІ", "semantics.csv": "Що шукають люди (семантика)",
           "page-map.md": "Карта сторінок: який запит на якій сторінці", "changes.md": "Правки: було і стало", "gate-log.txt": "Журнал перевірок кодом",
           "recommendations.md": "Рекомендації: що робити далі цьому сайту"},
    "pl": {"seo-geo-project.md": "Plik projektu: gdzie jesteśmy, co ustaliliśmy, co dalej", "audit-report.md": "Diagnoza strony: wynik i co przeszkadza",
           "pages.csv": "Wszystkie strony serwisu", "zamer-table.csv": "Pomiar: co odpowiada AI", "semantics.csv": "Czego szukają ludzie (frazy)",
           "page-map.md": "Mapa stron: które zapytanie na której stronie", "changes.md": "Zmiany: przed i po", "gate-log.txt": "Dziennik kontroli kodem"},
    "es": {"seo-geo-project.md": "Archivo del proyecto: dónde estamos, qué decidimos, qué sigue", "audit-report.md": "Diagnóstico del sitio: puntuación y qué lo frena",
           "pages.csv": "Todas las páginas del sitio", "zamer-table.csv": "Medición: qué responde la IA", "semantics.csv": "Qué busca la gente (palabras clave)",
           "page-map.md": "Mapa de páginas: qué búsqueda en qué página", "changes.md": "Cambios: antes y después", "gate-log.txt": "Registro de comprobaciones"},
    "fr": {"seo-geo-project.md": "Fichier du projet : où nous en sommes, ce qui est décidé, la suite", "audit-report.md": "Diagnostic du site : score et freins",
           "pages.csv": "Toutes les pages du site", "zamer-table.csv": "Mesure : ce que répond l'IA", "semantics.csv": "Ce que les gens recherchent (mots-clés)",
           "page-map.md": "Plan des pages : quelle requête sur quelle page", "changes.md": "Modifications : avant et après", "gate-log.txt": "Journal des contrôles"},
    "it": {"seo-geo-project.md": "File del progetto: dove siamo, cosa abbiamo deciso, cosa viene dopo", "audit-report.md": "Diagnosi del sito: punteggio e cosa lo frena",
           "pages.csv": "Tutte le pagine del sito", "zamer-table.csv": "Misurazione: cosa risponde l'IA", "semantics.csv": "Cosa cercano le persone (parole chiave)",
           "page-map.md": "Mappa delle pagine: quale ricerca su quale pagina", "changes.md": "Modifiche: prima e dopo", "gate-log.txt": "Registro dei controlli"},
    "pt": {"seo-geo-project.md": "Arquivo do projeto: onde estamos, o que decidimos, o que vem a seguir", "audit-report.md": "Diagnóstico do site: pontuação e o que atrapalha",
           "pages.csv": "Todas as páginas do site", "zamer-table.csv": "Medição: o que a IA responde", "semantics.csv": "O que as pessoas procuram (palavras-chave)",
           "page-map.md": "Mapa de páginas: qual busca em qual página", "changes.md": "Alterações: antes e depois", "gate-log.txt": "Registro de verificações"},
    "nl": {"seo-geo-project.md": "Projectbestand: waar we staan, wat besloten is, wat volgt", "audit-report.md": "Diagnose van de site: score en wat in de weg zit",
           "pages.csv": "Alle pagina's van de site", "zamer-table.csv": "Meting: wat AI antwoordt", "semantics.csv": "Waar mensen naar zoeken (zoekwoorden)",
           "page-map.md": "Paginakaart: welke zoekopdracht op welke pagina", "changes.md": "Wijzigingen: voor en na", "gate-log.txt": "Logboek van controles"},
    "tr": {"seo-geo-project.md": "Proje dosyası: neredeyiz, ne karar verdik, sırada ne var", "audit-report.md": "Site teşhisi: puan ve engeller",
           "pages.csv": "Sitenin tüm sayfaları", "zamer-table.csv": "Ölçüm: yapay zeka ne cevaplıyor", "semantics.csv": "İnsanlar ne arıyor (anahtar kelimeler)",
           "page-map.md": "Sayfa haritası: hangi sorgu hangi sayfada", "changes.md": "Değişiklikler: önce ve sonra", "gate-log.txt": "Kontrol kaydı"},
}
LANG = "ru"


# Служебные слова файла проекта и таблиц: в файле они остаются по-русски (по ним проверяют скрипты),
# в отчёте человек видит их на своём языке. Языки без своей колонки видят английский.
TERMS_I18N = {
    # разделы и колонки
    "Паспорт": ("Passport", "Steckbrief", "Паспорт"), "Статус шагов": ("Step status", "Status der Schritte", "Статус кроків"),
    "Текущий шаг": ("Current step", "Aktueller Schritt", "Поточний крок"), "Цифры": ("Numbers", "Zahlen", "Цифри"),
    "Карта страниц": ("Page map", "Seitenplan", "Карта сторінок"), "Решения": ("Decisions", "Entscheidungen", "Рішення"),
    "Файлы проекта": ("Project files", "Projektdateien", "Файли проєкту"), "Открытые вопросы": ("Open questions", "Offene Fragen", "Відкриті питання"),
    "Журнал сессий": ("Session log", "Sitzungsprotokoll", "Журнал сесій"),
    "Шаг": ("Step", "Schritt", "Крок"), "Название": ("Name", "Name", "Назва"), "Статус": ("Status", "Status", "Статус"),
    "Дата": ("Date", "Datum", "Дата"), "Доказательство": ("Proof", "Nachweis", "Доказ"), "Итог": ("Result", "Ergebnis", "Підсумок"),
    # шаги
    "Подключение и проект": ("Connection and project", "Verbindung und Projekt", "Підключення і проєкт"), "Диагноз": ("Diagnosis", "Diagnose", "Діагноз"),
    "Замер «до» (короткий)": ("\"Before\" measurement (short)", "Messung \"vorher\" (kurz)", "Замір «до» (короткий)"),
    "Семантика и карта страниц": ("Keywords and page map", "Suchbegriffe und Seitenplan", "Семантика і карта сторінок"),
    "Правки": ("Fixes", "Korrekturen", "Правки"), "Пробная версия и выкладка": ("Preview and publishing", "Vorschau und Veröffentlichung", "Пробна версія і викладка"),
    "Юридический минимум": ("Legal minimum", "Rechtliches Minimum", "Юридичний мінімум"), "Итог и что дальше": ("Summary and next steps", "Fazit und nächste Schritte", "Підсумок і що далі"),
    "Панели": ("Dashboards", "Dashboards", "Панелі"), "Бизнес и портрет клиента": ("Business and customer profile", "Unternehmen und Kundenprofil", "Бізнес і портрет клієнта"),
    "Голос бренда": ("Brand voice", "Markenstimme", "Голос бренду"), "Полный замер и конкуренты": ("Full measurement and competitors", "Volle Messung und Wettbewerber", "Повний замір і конкуренти"),
    "Полная семантика": ("Full keyword research", "Volle Keyword-Recherche", "Повна семантика"), "Статьи и страницы": ("Articles and pages", "Artikel und Seiten", "Статті і сторінки"),
    "Замер «после»": ("\"After\" measurement", "Messung \"nachher\"", "Замір «після»"), "План на 3 месяца": ("3-month plan", "3-Monats-Plan", "План на 3 місяці"),
    # опись страниц
    "Адрес": ("URL", "Adresse", "Адреса"), "Код": ("Code", "Code", "Код"), "Тип": ("Type", "Typ", "Тип"), "С главной": ("Linked from home", "Von Startseite verlinkt", "З головної"),
    "В карте сайта": ("In sitemap", "In Sitemap", "У карті сайту"), "canonical на себя": ("Self canonical", "Canonical auf sich", "canonical на себе"),
    "title знаков": ("Title length", "Title-Länge", "Довжина title"), "description знаков": ("Description length", "Description-Länge", "Довжина description"),
    "H1 сколько": ("H1 count", "Anzahl H1", "Скільки H1"), "Слов текста": ("Words", "Wörter", "Слів тексту"), "Главный запрос": ("Main query", "Hauptsuchanfrage", "Головний запит"),
    "Пачка": ("Batch", "Paket", "Пачка"), "Дата выкладки": ("Published", "Veröffentlicht", "Дата викладки"), "Заметка": ("Note", "Notiz", "Нотатка"),
    "главная": ("home", "Startseite", "головна"), "главная (язык)": ("home (language)", "Startseite (Sprache)", "головна (мова)"), "услуга": ("service", "Leistung", "послуга"),
    "статья": ("article", "Artikel", "стаття"), "карточка/каталог": ("product/catalog", "Produkt/Katalog", "картка/каталог"), "город/район": ("city/area", "Stadt/Bezirk", "місто/район"),
    "служебная": ("utility page", "Hilfsseite", "службова"), "юридическая": ("legal", "Rechtliches", "юридична"),
    "да": ("yes", "ja", "так"), "нет": ("no", "nein", "ні"), "не начата": ("not started", "nicht begonnen", "не почата"), "в работе": ("in progress", "in Arbeit", "в роботі"),
    "выложена": ("published", "veröffentlicht", "викладена"), "не трогаем": ("left as is", "bleibt unverändert", "не чіпаємо"),
}
STEP_CODE = re.compile(r"^(Б|П)(\d)$|^ПГ$")


def tr(s):
    """Служебное слово файла проекта на язык отчёта (только для показа)."""
    if LANG == "ru":
        return s
    k = s.strip()
    m = STEP_CODE.match(k)
    if m:
        return ("PV" if k == "ПГ" else (m.group(2) if m.group(1) == "Б" else "P" + m.group(2)))
    v = TERMS_I18N.get(k)
    if not v:
        return s
    return v[{"en": 0, "de": 1, "uk": 2}.get(LANG, 0)]


def ui(i):
    return UI.get(LANG, UI["en"])[i]


def title_of(name):
    if LANG == "ru":
        return TITLES.get(name, name)
    return TITLES_I18N.get(LANG, {}).get(name) or TITLES_I18N["en"].get(name, name)


def detect_lang(proj_txt, argv):
    for a in argv:
        if a.startswith("--lang="):
            return a.split("=", 1)[1].strip().lower()[:2] or "ru"
    m = re.search(r"(?im)^\W*(?:язык пользователя|user language)\W*\s*([a-z]{2})\b", proj_txt or "")
    return m.group(1).lower() if m else "ru"


def index_name():
    return "ОТЧЁТ.html" if LANG in ("ru", "uk") else "REPORT.html"
SKIP_FILES = {"autocomplete.err"}
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
# понятные названия для оглавления
TITLES = {
    "seo-geo-project.md": "Файл проекта: где мы, что решили, что дальше",
    "audit-report.md": "Диагноз сайта: балл и что мешает",
    "pages.csv": "Все страницы сайта",
    "zamer-table.csv": "Замер: что отвечают ИИ",
    "semantics.csv": "Что ищут люди (семантика)",
    "page-map.md": "Карта страниц: какой запрос на какой странице",
    "changes.md": "Правки: было и стало",
    "gate-log.txt": "Журнал проверок кодом",
    "business-dna.md": "Бизнес и портрет клиента",
    "client-research.md": "Голос клиента: что говорят в разговорах и отзывах",
    "topics-table.csv": "Темы для статей",
    "plan-3-months.md": "План на 3 месяца",
    "recommendations.md": "Рекомендации: что делать дальше этому сайту",
    "article-plans.md": "Планы статей",
    "semantics-paid.csv": "Запросы из платных сервисов",
    "link-candidates.csv": "Площадки для ссылок и упоминаний",
    "paid-spend.csv": "Расход на платные сервисы",
    "skeptic.md": "Проверка скептиком",
    "content-check.md": "Проверка статей",
}

CSS = """
:root{--bg:#f6f7f4;--card:#fff;--fg:#1d2420;--muted:#5d6862;--line:#d9dfda;--accent:#1f6f5c;--soft:#e3f0ea;
--warn:#a8580c;--warnbg:#fbeedd;--ok:#2e7d4f;--okbg:#e5f3ea;--bad:#b23a3a;--badbg:#f8e4e2}
@media (prefers-color-scheme:dark){:root{--bg:#141917;--card:#1c2320;--fg:#e6ece8;--muted:#9aa8a1;--line:#2f3a35;
--accent:#5cc4a5;--soft:#1d3a31;--warn:#f0a65a;--warnbg:#3a2a17;--ok:#7fd3a0;--okbg:#17301f;--bad:#ef8a84;--badbg:#3d2120;color-scheme:dark}}
*{box-sizing:border-box}
.made{margin:40px 0 0;padding-top:12px;border-top:1px solid var(--line);font-size:12px;color:var(--muted)}
.made a{color:var(--muted)}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.6 "Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:28px max(16px,env(safe-area-inset-left)) 64px}
h1{font-size:clamp(24px,4vw,32px);line-height:1.2;margin:0 0 8px}
h2{font-size:22px;margin:32px 0 10px;padding-top:8px;border-top:1px solid var(--line)}
h3{font-size:18px;margin:22px 0 8px}h4{font-size:16px;margin:18px 0 6px}
p,li{max-width:75ch}a{color:var(--accent)}
.sub{color:var(--muted);margin:0 0 20px}
code{font-family:Consolas,ui-monospace,monospace;font-size:.88em;background:var(--soft);padding:1px 5px;border-radius:4px;overflow-wrap:anywhere}
pre{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;overflow-x:auto;font-size:14px;white-space:pre-wrap}
pre code{background:none;padding:0}
blockquote{margin:12px 0;padding:8px 14px;border-left:3px solid var(--accent);background:var(--card);border-radius:0 8px 8px 0}
.tbl{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--card);margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:14.5px}
th,td{text-align:left;padding:8px 11px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--soft);font-weight:600;position:sticky;top:0}
tr:last-child td{border-bottom:0}
ul.check{list-style:none;padding-left:4px}
.box{display:inline-block;width:1.2em;text-align:center;margin-right:6px;font-weight:700}
.done{color:var(--ok)}.todo{color:var(--warn)}
.st-ok,.st-wip,.st-no{white-space:nowrap}
.st-ok{background:var(--okbg);color:var(--ok);padding:1px 8px;border-radius:999px;font-size:13px;font-weight:600}
.st-wip{background:var(--warnbg);color:var(--warn);padding:1px 8px;border-radius:999px;font-size:13px;font-weight:600}
.st-no{background:var(--line);color:var(--muted);padding:1px 8px;border-radius:999px;font-size:13px}
.flag{background:var(--badbg);color:var(--bad);font-weight:600}
.toc{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px;margin:16px 0}
.toc a{display:block;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;text-decoration:none;color:var(--fg)}
.toc a b{display:block;color:var(--accent)}.toc a span{font-size:13px;color:var(--muted)}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.gal figure{margin:0;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.gal img{width:100%;display:block}.gal figcaption{font-size:13px;padding:6px 10px;color:var(--muted);overflow-wrap:anywhere}
.back{font-size:14px;margin-bottom:14px;display:inline-block}
"""


def esc(s):
    return html.escape(s, quote=False)


def inline(s):
    s = esc(s)
    codes = []
    s = re.sub(r"`([^`]+)`", lambda m: codes.append(m.group(1)) or "\x00%d\x00" % (len(codes) - 1), s)
    s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" style="max-width:100%">', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r'(?<!["=>])(https?://[^\s<)»"]+)', r'<a href="\1">\1</a>', s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?!\w)", r"<i>\1</i>", s)
    s = re.sub(r"\x00(\d+)\x00", lambda m: "<code>%s</code>" % codes[int(m.group(1))], s)
    return s


def status_cell(c):
    low = c.strip().lower()
    if low == "сделан":
        return '<span class="st-ok">%s</span>' % ui(7)
    if low == "в работе":
        return '<span class="st-wip">%s</span>' % ui(8)
    if low == "не начат":
        return '<span class="st-no">%s</span>' % ui(9)
    return inline(c)


def table_html(rows):
    if not rows:
        return ""
    head, body = rows[0], rows[1:]
    out = ['<div class="tbl"><table><thead><tr>']
    out += ["<th>%s</th>" % inline(tr(c)) for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join("<td>%s</td>" % (status_cell(c) if c.strip().lower() in ("сделан", "в работе", "не начат") else inline(tr(c))) for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def md_to_html(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)  # служебные комментарии шаблона человеку не показываем
    lines = text.replace("\r\n", "\n").split("\n")
    out, i = [], 0
    para = []

    def flush():
        if para:
            out.append("<p>%s</p>" % inline(" ".join(para)))
            para.clear()

    while i < len(lines):
        ln = lines[i]
        st = ln.strip()
        if st.startswith("```"):
            flush()
            j = i + 1
            buf = []
            while j < len(lines) and not lines[j].strip().startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append("<pre><code>%s</code></pre>" % esc("\n".join(buf)))
            i = j + 1
            continue
        if not st:
            flush()
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", st)
        if m:
            flush()
            lvl = len(m.group(1))
            out.append("<h%d>%s</h%d>" % (lvl, inline(tr(m.group(2))), lvl))
            i += 1
            continue
        if re.match(r"^(-{3,}|\*{3,})$", st):
            flush()
            out.append("<hr>")
            i += 1
            continue
        if st.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells):
                    rows.append(cells)
                i += 1
            out.append(table_html(rows))
            continue
        if st.startswith(">"):
            flush()
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>%s</blockquote>" % inline(" ".join(buf)))
            continue
        if re.match(r"^([-*+]|\d+[.)])\s+", st):
            flush()
            ordered = bool(re.match(r"^\d", st))
            items, check = [], False
            while i < len(lines) and re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i]):
                it = re.sub(r"^\s*([-*+]|\d+[.)])\s+", "", lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith(("  ", "\t")) and lines[i].strip() \
                        and not re.match(r"^\s*([-*+]|\d+[.)])\s+", lines[i]):
                    it += " " + lines[i].strip()
                    i += 1
                cm = re.match(r"^\[( |x|X)\]\s*(.*)", it)
                if cm:
                    check = True
                    done = cm.group(1).lower() == "x"
                    items.append('<li><span class="box %s">%s</span>%s</li>'
                                 % ("done" if done else "todo", "✓" if done else "○", inline(cm.group(2))))
                else:
                    items.append("<li>%s</li>" % inline(it))
            tag = "ol" if ordered and not check else "ul"
            out.append('<%s%s>%s</%s>' % (tag, ' class="check"' if check else "", "".join(items), tag))
            continue
        para.append(st)
        i += 1
    flush()
    return "\n".join(out)


def csv_to_html(text):
    sample = text[:4000]
    delim = ";" if sample.count(";") > sample.count(",") else ","
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim) if any(c.strip() for c in r)]
    return table_html(rows) if rows else "<p>%s</p>" % ui(1)


def page(title, body, back=None):
    nav = '<a class="back" href="%s">%s</a>' % (back, ui(0)) if back else ""
    return ("<!doctype html><html lang=\"" + LANG + "\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%s</title><style>%s</style></head><body><div class=\"wrap\">%s%s%s</div></body></html>"
            % (esc(title), CSS, nav, body, credit()))


def read(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def render_file(path, back=None):
    """Один файл → рядом .html. Возвращает путь к html."""
    name = os.path.basename(path)
    title = title_of(name)
    txt = read(path)
    low = name.lower()
    if low.endswith(".md"):
        body = md_to_html(txt)
        if not re.match(r"\s*#\s", txt):
            body = "<h1>%s</h1>" % esc(title) + body
    elif low.endswith(".csv"):
        body = "<h1>%s</h1><p class=\"sub\">%s</p>%s" % (esc(title), esc(name), csv_to_html(txt))
    else:
        body = "<h1>%s</h1><p class=\"sub\">%s</p><pre>%s</pre>" % (esc(title), esc(name), esc(txt))
    out = path + ".html" if not low.endswith(".md") else path[:-3] + ".html"
    rel_back = os.path.relpath(back, os.path.dirname(out)).replace("\\", "/") if back else None
    with open(out, "w", encoding="utf-8") as f:
        f.write(page(title, body, rel_back))
    return out


def collect(base):
    files, images = [], []
    proj = os.path.join(base, "seo-geo-project.md")
    if os.path.isfile(proj):
        files.append(proj)
    for sub in ("files", "zamer"):
        root = os.path.join(base, sub)
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in ("skill", "samples", "backup")]
            for n in sorted(fn):
                p = os.path.join(dp, n)
                low = n.lower()
                if n in SKIP_FILES or low.startswith(("seeds", "autocomplete")):
                    continue
                if low.endswith(IMG_EXT):
                    images.append(p)
                elif low.endswith((".md", ".csv", ".txt")):
                    files.append(p)
    return files, images


def build_all(base):
    base = os.path.abspath(base)
    files, images = collect(base)
    proj_txt = read(os.path.join(base, "seo-geo-project.md")) if os.path.isfile(os.path.join(base, "seo-geo-project.md")) else ""
    global LANG
    LANG = detect_lang(proj_txt, sys.argv)
    index = os.path.join(base, index_name())
    for other in INDEX_NAMES:  # язык сменился: старая главная другого языка не висит рядом
        if other != index_name() and os.path.isfile(os.path.join(base, other)):
            os.remove(os.path.join(base, other))
    dom = re.search(r"Домен:\s*(\S+)", proj_txt)
    domain = dom.group(1).strip("<>") if dom else os.path.basename(base)
    cards = []
    for p in files:
        out = render_file(p, back=index)
        name = os.path.basename(p)
        rel = os.path.relpath(out, base).replace("\\", "/")
        cards.append('<a href="%s"><b>%s</b><span>%s</span></a>'
                     % (html.escape(rel), esc(title_of(name)), esc(os.path.relpath(p, base).replace("\\", "/"))))
    # статус шагов прямо на главной странице отчёта
    status = ""
    m = re.search(r"##\s*Статус шагов\s*\n(.*?)(?=\n##\s|\Z)", proj_txt, re.S)
    if m:
        status = "<h2>%s</h2>" % ui(2) + md_to_html(m.group(1))
    gal = ""
    if images:
        figs = "".join('<figure><a href="%s"><img src="%s" loading="lazy" alt="%s"></a><figcaption>%s</figcaption></figure>'
                       % ((html.escape(os.path.relpath(p, base).replace("\\", "/")),) * 2
                          + (esc(os.path.basename(p)), esc(os.path.relpath(p, base).replace("\\", "/"))))
                       for p in images)
        gal = "<h2>%s (%d)</h2><div class=\"gal\">%s</div>" % (ui(4), len(images), figs)
    body = ("<h1>SEO/GEO: %s</h1><p class=\"sub\">%s</p>"
            "%s<h2>%s</h2><div class=\"toc\">%s</div>%s"
            % (esc(domain), esc(ui(5) % time.strftime("%d.%m.%Y %H:%M")), status, ui(3), "".join(cards), gal))
    with open(index, "w", encoding="utf-8") as f:
        f.write(page("%s · %s" % (ui(6), domain), body))
    return index, len(files), len(images)


def open_in_browser(path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa
        elif sys.platform == "darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
    except Exception as e:  # нет графической оболочки
        print("Открыть не вышло (%s). Откройте файл вручную: %s" % (e, path))


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    target = args[0]
    if "--all" in argv:
        if not os.path.isdir(target):
            print("Нет такой папки: %s" % target)
            return 2
        index, n, k = build_all(target)
        print("Готово: %d отчётов, %d скринов." % (n, k))
        print("ОТЧЁТ ДЛЯ ЧЕЛОВЕКА: %s" % index)
        out = index
    else:
        if not os.path.isfile(target):
            print("Нет такого файла: %s" % target)
            return 2
        global LANG
        LANG = detect_lang("", argv)
        out = render_file(target)
        print("Готово: %s" % out)
    if "--open" in argv:
        open_in_browser(out)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
