#!/usr/bin/env python3
"""Разбор «сайт в индексе, но без позиций» (SEO/GEO агент, references/r-no-positions.md).

Раскладывает страницы сайта по группам и называет вероятные причины по каждой:
  A. не в индексе (по Inspect.csv из gsc_api.py --inspect);
  B. в индексе или в карте сайта, но ноль показов;
  C. показы есть, позиция ниже 20 (глубоко);
  D. почти в топе, позиция 8-20;
  E. показы есть, кликов нет при позиции до 10;
  F. две и больше страниц делят один запрос (каннибализация, нужен PageQueries.csv).
С --fetch открывает страницы сайта и добавляет причины: title не про главный запрос,
тонкий текст, на страницу не ссылается ни одна другая страница, noindex, canonical на другой адрес.

Данные: папка из gsc_api.py (Pages.csv, PageQueries.csv, Inspect.csv) или ZIP «Экспорт» из
Search Console (там только страницы и запросы отдельно: без групп F и без главного запроса страницы).

Запуск:
  py -X utf8 gsc_triage.py <папка gsc-api-... или ZIP> --site https://домен/ [--fetch] [--brand "бренд"] [--out files/triage.csv]
Только стандартная библиотека Python. Ничего на сайте и в Search Console не меняет.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import csv
import datetime as dt
import html
import os
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gsc_read import load, num  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

UA = {"User-Agent": "Mozilla/5.0 (seo-geo-agent gsc_triage)"}
THIN_WORDS = 300
STOP = set("и в на с по для о от до из к у за не что как это the a an of to in for on and or is are with your you der die das und mit für von zu in ein eine на та і з у до від для як що це".split())


def norm_url(u, base_host=""):
    p = urllib.parse.urlparse(u)
    path = urllib.parse.unquote(p.path or "/")
    if path.endswith("index.html"):
        path = path[:-10]
    return (path.rstrip("/") or "/")


def host_of(u):
    h = urllib.parse.urlparse(u).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            return r.status, r.geturl(), r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except Exception as e:
        return 0, url, str(e)


def sitemap_urls(url, depth=0):
    c, _, body = get(url)
    if c != 200:
        return []
    locs = [html.unescape(x.strip()) for x in re.findall(r"<loc>(.*?)</loc>", body, re.S)]
    if "<sitemapindex" in body and depth < 2:
        out = []
        for ch in locs[:30]:
            out += sitemap_urls(ch, depth + 1)
        return out
    return locs


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.h1, self.links, self.text = "", [], [], []
        self.noindex, self.canonical = False, ""
        self._t, self._h, self._skip = False, False, 0

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta" and a.get("name", "").lower() == "robots" and "noindex" in a.get("content", "").lower():
            self.noindex = True
        elif tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href", "")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "title":
            self._t = True
        elif tag == "h1":
            self._h = True
            self.h1.append("")
        elif tag in ("script", "style", "noscript", "template"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = False
        elif tag == "h1":
            self._h = False
        elif tag in ("script", "style", "noscript", "template") and self._skip:
            self._skip -= 1

    def handle_data(self, d):
        if self._t:
            self.title += d
        if self._h and self.h1:
            self.h1[-1] += d
        if not self._skip:
            self.text.append(d)


def words(s):
    return [w for w in re.findall(r"[\w'-]+", (s or "").lower()) if len(w) > 2 and w not in STOP]


def covers(query, text):
    """Сколько значимых слов запроса есть в тексте (по началу слова, грубо под падежи)."""
    q = words(query)
    t = words(text)
    if not q:
        return 1.0
    hit = sum(1 for w in q if any(x.startswith(w[:max(4, len(w) - 2)]) or w.startswith(x[:max(4, len(x) - 2)]) for x in t))
    return hit / len(q)


def read_pagequeries(folder):
    p = os.path.join(folder, "PageQueries.csv")
    if not os.path.isfile(p):
        return []
    out = []
    with open(p, encoding="utf-8", errors="replace") as f:
        for r in list(csv.reader(f))[1:]:
            if len(r) >= 5:
                out.append({"page": r[0], "query": r[1], "clicks": num(r[2]), "impr": num(r[3]), "pos": num(r[4])})
    return out


def read_inspect(folder):
    p = os.path.join(folder, "Inspect.csv")
    if not os.path.isfile(p):
        return {}
    with open(p, encoding="utf-8", errors="replace") as f:
        rows = list(csv.DictReader(f))
    return {norm_url(r["URL"]): r for r in rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="папка gsc-api-... или ZIP экспорта Search Console")
    ap.add_argument("--site", required=True, help="https://домен/")
    ap.add_argument("--sitemap", default="", help="по умолчанию <site>/sitemap.xml")
    ap.add_argument("--fetch", action="store_true", help="открыть страницы сайта: title, текст, ссылки внутри сайта")
    ap.add_argument("--max-fetch", type=int, default=150)
    ap.add_argument("--brand", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    base = a.site.rstrip("/")
    host = urllib.parse.urlparse(base).netloc
    brand = [w.strip().lower() for w in a.brand.split(",") if w.strip()]

    got = load(a.path)
    me = host_of(base)
    # доменный ресурс Search Console (sc-domain:) содержит все поддомены: разбираем только сайт из --site,
    # иначе /blog/x с geo.домен и /blog/x с домен склеятся в одну строку
    others = {}
    for r in got.get("pages", []):
        h = host_of(r["key"])
        if h and h != me:
            others[h] = others.get(h, 0) + 1
    pages = {norm_url(r["key"]): r for r in got.get("pages", []) if host_of(r["key"]) in (me, "")}
    folder = a.path if os.path.isdir(a.path) else ""
    pq = [r for r in (read_pagequeries(folder) if folder else []) if host_of(r["page"]) in (me, "")]
    insp = {k: v for k, v in (read_inspect(folder) if folder else {}).items()
            if host_of(v.get("URL", "")) in (me, "")}
    smap = [u for u in sitemap_urls(a.sitemap or base + "/sitemap.xml") if host_of(u) in (me, "")]
    allp = sorted(set(pages) | {norm_url(u) for u in smap} | set(insp))
    if not allp:
        sys.exit("Нет ни страниц в выгрузке, ни карты сайта. Проверь --site и путь к выгрузке.")

    # главный запрос страницы
    main_q = {}
    for r in sorted(pq, key=lambda r: -r["impr"]):
        if brand and any(b in r["query"].lower() for b in brand):
            continue
        main_q.setdefault(norm_url(r["page"]), r)

    # каннибализация: запрос, по которому показываются 2+ страницы, у каждой 15%+ показов запроса
    byq = {}
    for r in pq:
        byq.setdefault(r["query"], []).append(r)
    cannib = {}
    for q, rs in byq.items():
        tot = sum(x["impr"] for x in rs)
        big = [x for x in rs if x["impr"] >= 0.15 * tot]
        if tot >= 20 and len({norm_url(x["page"]) for x in big}) >= 2:
            for x in big:
                cannib.setdefault(norm_url(x["page"]), []).append((q, int(tot), sorted({norm_url(y["page"]) for y in big})))

    # страницы сайта глазами (по желанию)
    info, inbound = {}, {}
    if a.fetch:
        for pth in allp[:a.max_fetch]:
            c, final, body = get(base + pth if pth != "/" else base + "/")
            if c != 200:
                info[pth] = {"code": c}
                continue
            pr = P()
            try:
                pr.feed(body)
            except Exception:
                pass
            txt = re.sub(r"\s+", " ", " ".join(pr.text))
            info[pth] = {"code": c, "title": pr.title.strip(), "h1": " / ".join(h.strip() for h in pr.h1),
                         "words": len(re.findall(r"\w+", txt)), "noindex": pr.noindex,
                         "canonical": norm_url(pr.canonical) if pr.canonical else "", "redirect": norm_url(final) != pth}
            for href in pr.links:
                u = urllib.parse.urlparse(urllib.parse.urljoin(base + pth, href.split("#")[0]))
                if u.netloc == host:
                    t = norm_url(u.geturl())
                    if t != pth:
                        inbound.setdefault(t, set()).add(pth)

    all_fetched = a.fetch and len(allp) <= a.max_fetch
    rows = []
    for pth in allp:
        r = pages.get(pth)
        imp, clk, pos = (r["impr"], r["clicks"], r["pos"]) if r else (0, 0, 0)
        reasons, group = [], ""
        ins = insp.get(pth)
        if ins and ins.get("Verdict") and ins["Verdict"] != "PASS":
            group = "A. не в индексе"
            reasons.append(f"Google: «{ins.get('Coverage', '')}»")
            if ins.get("GoogleCanonical") and norm_url(ins["GoogleCanonical"]) != pth:
                reasons.append(f"Google выбрал главной другую страницу: {norm_url(ins['GoogleCanonical'])}")
        elif imp == 0:
            group = "B. ноль показов"
        elif pos > 20:
            group = "C. глубоко (позиция ниже 20)"
        elif pos >= 8:
            group = "D. почти в топе (8-20)"
        elif clk == 0 and imp >= 30:
            group = "E. показы без кликов"
        else:
            group = "ок"
        mq = main_q.get(pth)
        if pth in cannib:
            for q, tot, ps in cannib[pth][:2]:
                reasons.append(f"делит запрос «{q}» ({tot} показов) со страницами {', '.join(x for x in ps if x != pth)}")
        i = info.get(pth)
        if i:
            if i.get("code") != 200:
                if imp:
                    reasons.append(f"адрес с показами отдаёт {i.get('code')}: поставить 301 на страницу, которая теперь отвечает "
                                   "на этот запрос, или вернуть страницу")
                else:
                    reasons.append(f"страница отдаёт {i.get('code')}: убрать из карты сайта или вернуть")
            else:
                if i["noindex"]:
                    reasons.append("на странице noindex")
                if i["canonical"] and i["canonical"] != pth:
                    reasons.append(f"canonical ведёт на {i['canonical']}")
                if i["words"] < THIN_WORDS:
                    reasons.append(f"тонкий текст: {i['words']} слов")
                if i.get("redirect"):
                    reasons.append("адрес редиректит на другой: в карте сайта и ссылках должен стоять конечный адрес")
                if pth != "/" and all_fetched and not inbound.get(pth):
                    reasons.append("ни одна проверенная страница сайта на неё не ссылается (сирота)")
                if mq and covers(mq["query"], i["title"] + " " + i["h1"]) < 0.5:
                    reasons.append(f"title/H1 не про главный запрос «{mq['query']}»")
        if group.startswith("E"):
            reasons.append("переписать title и description под запрос, проверить сниппет в выдаче")
        if group.startswith("D") and not reasons:
            reasons.append("первыми: title и первый абзац под главный запрос, частые вопросы, ссылки на неё с главной и соседних страниц")
        if group.startswith("C") and not reasons:
            reasons.append("сверить с первой пятёркой выдачи по запросу: чего нет у нас (факты, вопросы, разметка); "
                           "или взять запрос уже")
        if group.startswith("B") and not reasons:
            reasons.append("Google не показывает: «Проверка URL» (gsc_api.py --inspect), ссылки на неё внутри сайта, есть ли спрос")
        rows.append({"page": pth, "group": group, "impr": int(imp), "clicks": int(clk), "pos": round(pos, 1),
                     "main_query": mq["query"] if mq else "", "reasons": "; ".join(reasons)})

    order = ["A", "B", "C", "D", "E", "о"]
    rows.sort(key=lambda x: (order.index(x["group"][0]) if x["group"][0] in order else 9, -x["impr"]))
    print(f"Разбор «в индексе, но без позиций» · {base} · страниц {len(rows)}"
          + (" · с проверкой страниц" if a.fetch else " · без проверки страниц (--fetch)")
          + ("" if pq else " · нет PageQueries.csv: без каннибализации и главных запросов")
          + ("" if not others else " · в ресурсе есть и другие сайты, их не трогаю: "
             + ", ".join(f"{h} ({n} стр.)" for h, n in sorted(others.items())) + ", разбор отдельно с --site https://<сайт>/")
          + ("" if insp else " · нет Inspect.csv: группу «не в индексе» не видно")
          + (f" · проверено страниц {min(len(allp), a.max_fetch)} из {len(allp)}, сирот не ищу" if a.fetch and not (len(allp) <= a.max_fetch) else ""))
    cur = None
    for x in rows:
        if x["group"] != cur:
            cur = x["group"]
            n = sum(1 for y in rows if y["group"] == cur)
            print(f"\n{cur}: {n}")
        if cur == "ок" and not x["reasons"]:
            continue
        print(f"  {x['page']}  показы {x['impr']}  клики {x['clicks']}  поз. {x['pos']}"
              + (f"  запрос «{x['main_query']}»" if x["main_query"] else ""))
        if x["reasons"]:
            print(f"     причины: {x['reasons']}")
    if cannib:
        print(f"\nКаннибализация: страниц, которые делят запросы с другими страницами сайта: {len(cannib)}. "
              "Решение по каждой паре: одна страница главная под запрос, вторая другой угол или ссылка на первую.")
    out = a.out or os.path.join("files" if os.path.isdir("files") else ".", f"triage-{dt.date.today():%Y-%m-%d}.csv")
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nТаблица: {out}")
    print("Это вероятные причины по данным, не приговор. Каждую проверь глазами до правки (references/r-no-positions.md).")


if __name__ == "__main__":
    main()
