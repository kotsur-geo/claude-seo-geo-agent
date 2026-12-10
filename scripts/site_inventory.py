#!/usr/bin/env python3
"""Опись всех страниц сайта (Б2) и таблица прогресса режима «весь сайт».

Находит страницы не только из меню: карта сайта + обход внутренних ссылок со всех найденных страниц.
По каждой: код ответа, title и description (знаков), H1, noindex, canonical, слов текста,
есть ли в карте сайта, есть ли ссылка с главной, тип страницы (догадка, агент правит руками).

Пишет files/pages.csv (разделитель «;»). Столбцы, которые ведёт агент
(Главный запрос, Пачка, Статус, Дата выкладки, Заметка), при повторном запуске сохраняются.
Статус: не начата / в работе / на пробной / выложена / не трогаем: <причина>.

Запуск:
  py -X utf8 site_inventory.py --url https://домен --out files/pages.csv
  py -X utf8 site_inventory.py --dir "<папка сайта>" --out files/pages.csv
Выход: 0 готово, 2 ошибка запуска. Только стандартная библиотека Python.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import csv
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text_gate as g  # noqa: E402

COLS = ["Адрес", "Код", "Тип", "С главной", "В карте сайта", "noindex", "canonical на себя",
        "title", "title знаков", "description знаков", "H1 сколько", "H1", "Слов текста",
        "Главный запрос", "Пачка", "Статус", "Дата выкладки", "Заметка"]
AGENT_COLS = ["Тип", "Главный запрос", "Пачка", "Статус", "Дата выкладки", "Заметка"]
ASSET = re.compile(r"\.(css|js|mjs|json|png|jpe?g|gif|svg|webp|avif|ico|pdf|xml|txt|woff2?|ttf|otf|eot|mp4|webm|mp3|zip|webmanifest)$", re.I)

TYPE_RULES = [
    ("юридическая", g.LEGAL),
    ("статья", re.compile(r"/(blog[\w-]*|stati|statti|statt\w*|articles?|posts?|news|novosti|novyny|journal|magazin|ratgeber|wiki|insights?|guides?|porady|sovety|"
                          r"artyku\w*|articulos?|artículos?|articoli|artigos?|artikel\w*|makale\w*|noticias|actualites|actualités|notizie|nieuws|haberler|aktuelles|beitr\w*|tipps?|tips)(/|$)", re.I)),
    ("карточка/каталог", re.compile(r"/(katalog|catalog|products?|produkt\w*|tovar\w*|shop|store|cars?|fleet|items?)(/|$)", re.I)),
    ("город/район", re.compile(r"/(rajon\w*|raion\w*|district\w*|city|goroda?|mista|misto|stadt|bezirk\w*|regions?|oblast\w*|miasto|ciudad|ville|citta|cidade|stad|sehir|wijk|barrio|quartier)(/|$)", re.I)),
    ("служебная", re.compile(r"/(kontakt\w*|contacts?|o-nas|pro-nas|about\w*|ueber-uns|team|komanda|ceny|cin\w*|prices?|preise|faq|voprosy|otzyv\w*|vidguk\w*|reviews?|portfolio|raboty|gallery|galereya|vakansi\w*|jobs|karriere|akci\w*|sale|"
                          r"categor\w*|kategori\w*|tags?|schlagwort|author|autor\w*|ueber-mich|uber-mich|about-me|o-mnie|o-nas|sobre\w*|chi-siamo|qui-sommes-nous|a-propos|over-ons|hakkimizda|hakkinda|"
                          r"contacto|contatti|contato|iletisim|cennik|precios|tarifs?|prezzi|precos|prijzen|fiyat\w*|opinie|opiniones|avis|recensioni|avaliacoes|beoordelingen|yorumlar|impressum)(/|$)", re.I)),
]


def guess_type(path):
    bare = g.LANG_PREFIX.sub("", g.npath(path)) or "/"
    if g.npath(path) == "/":
        return "главная"
    if bare == "/" or re.fullmatch(r"/[a-z]{2}(?:-[a-z]{2})?/?", g.npath(path), re.I):
        return "главная (язык)"
    path = bare
    for name, rx in TYPE_RULES:
        if rx.search(path):
            return name
    return "услуга"


# Адрес не сказал, что это: смотрим разметку страницы. Article/BlogPosting ставят на записи блога
# (WordPress+Yoast так делает только для записей), Product/Car/Vehicle на карточки.
# og:type не берём: Yoast пишет "article" на всех страницах.
LD_ARTICLE = re.compile(r'"@type"\s*:\s*\[?\s*"(?:BlogPosting|NewsArticle|Article)"', re.I)
LD_LISTING = re.compile(r'"@type"\s*:\s*\[?\s*"(?:CollectionPage|ProfilePage)"', re.I)  # рубрики, метки, авторы (WordPress+Yoast)
LD_PRODUCT = re.compile(r'"@type"\s*:\s*\[?\s*"(?:Product|Car|Vehicle|IndividualProduct|ProductModel)"', re.I)


def type_by_body(kind, raw):
    if kind != "услуга" or not raw:
        return kind
    if LD_PRODUCT.search(raw):
        return "карточка/каталог"
    if LD_ARTICLE.search(raw):
        return "статья"
    if LD_LISTING.search(raw):
        return "служебная"
    return kind


def words_of(raw):
    p = g.Page()
    try:
        p.feed(raw)
    except Exception:
        pass
    return g.words(" ".join(p.visible))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--url")
    src.add_argument("--dir")
    ap.add_argument("--out", default="files/pages.csv")
    ap.add_argument("--max", type=int, default=300, help="предел страниц обхода")
    ap.add_argument("--sitemaps", type=int, default=g.SITEMAP_CHILDREN_MAX,
                    help="оглавление карт сайта: сколько дочерних карт читать")
    a = ap.parse_args()

    pages, sitemap, home_links = {}, None, set()
    sm_ok = sm_total = 0
    if a.dir:
        if not os.path.isdir(a.dir):
            print(f"Нет папки: {a.dir}")
            return 2
        pages = {p: (200, raw) for p, raw in g.load_dir(a.dir).items()}
        sp = os.path.join(a.dir, "sitemap.xml")
        sitemap = open(sp, encoding="utf-8", errors="replace").read() if os.path.isfile(sp) else None
        if sitemap:
            sitemap, sm_ok, sm_total = g.expand_sitemap(sitemap, g.dir_sitemap_reader(a.dir), a.sitemaps)
        if "/" in pages:
            home_links = {g.npath(x) for x in g.internal_targets("/", g.meta_of(pages["/"][1])["links"])}
        target = os.path.abspath(a.dir)
    else:
        base = a.url.rstrip("/")
        host = urllib.parse.urlparse(base).netloc
        target = base
        sitemap = None
        # карта сайта: строки Sitemap: из robots.txt, потом обычные адреса
        c, _, rob = g.fetch(base + "/robots.txt")
        cands = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", rob) if c == 200 else []
        for sm_url in cands + [base + "/sitemap.xml", base + "/sitemap_index.xml", base + "/wp-sitemap.xml"]:
            sm = g.fetch_sitemap_raw(sm_url)
            if sm and "<loc>" in sm:
                sitemap = sm
                break
        if sitemap:
            sitemap, sm_ok, sm_total = g.expand_sitemap(sitemap, limit=a.sitemaps)
        queue, seen = ["/"], {"/"}
        for loc in g.sitemap_locs(sitemap or ""):
            pu = urllib.parse.urlparse(loc)
            if pu.netloc in (host, "") and pu.path and not ASSET.search(pu.path) and pu.path not in seen:
                seen.add(pu.path)
                queue.append(pu.path)
        while queue and len(pages) < a.max:
            pth = queue.pop(0)
            code, hdr, body = g.fetch(base + pth)
            if code in (0, 429, 500, 502, 503, 504) or (code == 200 and "<title" not in body.lower() and len(body) < 2000):
                time.sleep(3)  # хостинг тормозит частые запросы: один повтор, иначе ложные «0 слов» и пустой title
                code, hdr, body = g.fetch(base + pth)
            if code == 200 and "noindex" in hdr.get("x-robots-tag", "").lower():
                body += '<meta name="robots" content="noindex">'
            pages[pth] = (code, body if code == 200 else "")
            if code != 200:
                continue
            links = g.internal_targets(pth, g.meta_of(body)["links"], host)
            if pth == "/":
                home_links = {g.npath(x) for x in links}
            for tgt in sorted(links):
                if tgt not in seen and not ASSET.search(tgt):
                    seen.add(tgt)
                    queue.append(tgt)
        if queue:
            print(f"Обход остановлен на {a.max} страницах (--max), не открыто ещё {len(queue)}. Это большой сайт: см. «Граница» в references/w-whole-site.md.")

    locs = {g.npath(x) for x in g.sitemap_locs(sitemap or "")}
    old = {}
    if os.path.isfile(a.out):
        with open(a.out, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f, delimiter=";"):
                old[row.get("Адрес", "")] = row

    rows = []
    for pth in sorted(pages, key=lambda x: (x != "/", x)):
        code, raw = pages[pth]
        m = g.meta_of(raw) if raw else {"title": "", "desc": "", "h1": [], "noindex": False, "canonical": ""}
        row = {
            "Адрес": pth, "Код": code, "Тип": type_by_body(guess_type(pth), raw),
            "С главной": "да" if g.npath(pth) in home_links or g.npath(pth) == "/" else "нет",
            "В карте сайта": "да" if g.npath(pth) in locs else "нет",
            "noindex": "да" if m["noindex"] else "",
            "canonical на себя": "" if not m["canonical"] else ("да" if g.npath(m["canonical"]) == g.npath(pth) else "нет: " + m["canonical"]),
            "title": m["title"], "title знаков": len(m["title"]), "description знаков": len(m["desc"]),
            "H1 сколько": len(m["h1"]), "H1": " / ".join(m["h1"])[:120], "Слов текста": words_of(raw) if raw else 0,
            "Главный запрос": "", "Пачка": "", "Статус": "не начата", "Дата выкладки": "", "Заметка": "",
        }
        if code != 200:
            row["Статус"] = "не трогаем: не открывается"
        elif m["noindex"]:
            row["Заметка"] = "закрыта от поиска (noindex): узнать, намеренно ли"
        if pth in old:
            for k in AGENT_COLS:
                if old[pth].get(k):
                    row[k] = old[pth][k]
        rows.append(row)
    for pth, r in old.items():
        if pth not in pages:
            r = {k: r.get(k, "") for k in COLS}
            r["Код"] = "нет"
            r["Заметка"] = (r["Заметка"] + " · пропала при новой описи").strip(" ·")
            rows.append(r)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter=";")
        w.writeheader()
        w.writerows(rows)

    live = [r for r in rows if str(r["Код"]) == "200" and not r["noindex"]]
    by_type = {}
    for r in live:
        by_type[r["Тип"]] = by_type.get(r["Тип"], 0) + 1
    deep = [r for r in live if r["Тип"] in ("услуга", "город/район") and r["С главной"] == "нет"]
    not_in_map = [r for r in live if r["В карте сайта"] == "нет"]
    print(f"Опись: {target}")
    print(f"Страниц найдено: {len(pages)} · для поиска (200, без noindex): {len(live)}")
    print("По типам: " + ", ".join(f"{k} {v}" for k, v in sorted(by_type.items())))
    if deep:
        print(f"Похожи на страницы услуг или районов, ссылки с главной на них нет: {len(deep)}"
              f" (например {', '.join(r['Адрес'] for r in deep[:3])})."
              " Тип угадан по адресу и разметке: если это статьи, карточки товаров или машин, так и должно быть,"
              " поправь «Тип» в таблице. Если это услуги, ссылку с главной или из меню стоит добавить.")
    if sm_total:
        print(f"Карта сайта это оглавление: прочитано дочерних карт {sm_ok} из {sm_total}"
              + ("" if sm_ok == sm_total else f" (предел --sitemaps {a.sitemaps} или часть не открылась: «нет в карте» по остальным может быть ложным)"))
    if sitemap is None:
        print("Карта сайта не найдена (robots.txt, /sitemap.xml, /sitemap_index.xml, /wp-sitemap.xml): «нет в карте» у всех страниц")
    print(f"Нет в карте сайта: {len(not_in_map)}" + (f" (например {', '.join(r['Адрес'] for r in not_in_map[:5])})" if not_in_map else ""))
    n_work = len([r for r in live if r["Тип"] not in ("юридическая",)])
    if n_work > 100:
        mode = "большой сайт (больше 100 страниц): техника по всему сайту, быстрый старт по главной и меню"
    elif n_work > 10 or deep:
        mode = "весь сайт"
    else:
        mode = "витрина"
    print(f"МАСШТАБ: {mode}")
    print(f"Записано: {a.out}. Тип у каждой строки проверь глазами: это догадка по адресу.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
