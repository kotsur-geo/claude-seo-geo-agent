#!/usr/bin/env python3
"""Выгрузка Google Search Console через API (SEO/GEO агент, необязательный путь).

Нужен файл-ключ служебного аккаунта Google, у которого есть доступ к сайту в
Search Console (инструкция: references/gsc-data.md). Ключ лежит ВНЕ папки сайта.

Сохраняет Queries.csv и Pages.csv в том же виде, что кнопка «Экспорт», в папку
<out>/gsc-api-ГГГГ-ММ-ДД/, и PageQueries.csv (страница + запрос: кто по какому запросу
показывается, нужно для разбора «в индексе, но без позиций»). Дальше разбор тем же gsc_read.py
и gsc_triage.py.
С --inspect <sitemap.xml> ещё Inspect.csv: статус индексации каждой страницы из карты сайта
(инструмент «Проверка URL», до 2000 адресов в день у Google, скрипт берёт до --max-inspect).

Нужны библиотеки:  py -m pip install google-auth requests
Запуск:
  py -X utf8 gsc_api.py --key <путь к ключу.json> --list
  py -X utf8 gsc_api.py --key <путь к ключу.json> --site https://домен/ --out files [--days 90]
  py -X utf8 gsc_api.py --key <путь к ключу.json> --site https://домен/ --out files --inspect https://домен/sitemap.xml
  py -X utf8 gsc_api.py --key <путь к ключу.json> --site https://домен/ --submit-sitemap https://домен/sitemap.xml
Сайт в формате Search Console: «https://домен/» (ресурс с префиксом URL)
или «sc-domain:домен» (доменный ресурс).
Выгрузка только читает. --submit-sitemap переотправляет карту сайта (нужно право «Полный доступ» у служебного аккаунта).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import csv
import datetime as dt
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from keys_place import check_key  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
BASE = "https://searchconsole.googleapis.com/webmasters/v3"


def session(key, scope=SCOPE):
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
    except ImportError:
        sys.exit("Нет библиотек. Один раз выполните:  py -m pip install google-auth requests")
    if not os.path.isfile(key):
        sys.exit(f"Не нашла файл ключа: {key}")
    creds = service_account.Credentials.from_service_account_file(key, scopes=[scope])
    return AuthorizedSession(creds), creds.service_account_email


def explain(r, email):
    if r.status_code == 403:
        sys.exit("Нет доступа (403). Проверьте адрес сайта командой --list: он должен совпадать символ в символ "
                 "(«https://домен/» и «sc-domain:домен» это разные ресурсы). Если сайта нет в списке, добавьте в Search Console → Настройки → Пользователи и разрешения "
                 f"пользователя {email} с правом «Ограниченный», подождите минуту и повторите. "
                 "Если API не включён в Google Cloud, текст ошибки ниже скажет об этом:\n" + r.text[:400])
    if r.status_code >= 400:
        sys.exit(f"Ошибка {r.status_code}: {r.text[:400]}")


def list_sites(s, email):
    r = s.get(f"{BASE}/sites")
    explain(r, email)
    sites = r.json().get("siteEntry", [])
    if not sites:
        print(f"Служебному аккаунту {email} пока не видно ни одного сайта. Добавьте его пользователем в Search Console.")
    for x in sites:
        print(f"{x['siteUrl']}   ({x.get('permissionLevel', '')})")


def query(s, email, site, start, end, dim):
    url = f"{BASE}/sites/{urllib.parse.quote(site, safe='')}/searchAnalytics/query"
    rows, start_row = [], 0
    dims = dim if isinstance(dim, list) else [dim]
    while True:
        body = {"startDate": start, "endDate": end, "dimensions": dims,
                "rowLimit": 5000, "startRow": start_row, "dataState": "final"}
        r = s.post(url, data=json.dumps(body), headers={"Content-Type": "application/json"})
        explain(r, email)
        part = r.json().get("rows", [])
        rows += part
        if len(part) < 5000 or start_row >= 20000:
            return rows
        start_row += 5000


def save(rows, path, head):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([head, "Clicks", "Impressions", "CTR", "Position"])
        for x in sorted(rows, key=lambda x: -x["impressions"]):
            w.writerow([x["keys"][0], int(x["clicks"]), int(x["impressions"]),
                        f"{x['ctr'] * 100:.2f}%", f"{x['position']:.1f}"])


def sitemap_urls(url, depth=0):
    """Адреса страниц из карты сайта (понимает оглавление карт)."""
    import re
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seo-geo-agent gsc_api)"})
    try:
        body = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
    except Exception as e:
        print(f"Карта сайта не открылась: {url} ({e})")
        return []
    locs = [x.strip() for x in re.findall(r"<loc>(.*?)</loc>", body, re.S)]
    if "<sitemapindex" in body and depth < 2:
        out = []
        for child in locs[:30]:
            out += sitemap_urls(child, depth + 1)
        return out
    return locs


def inspect(s, email, site, urls, path):
    """Проверка URL по каждому адресу: в индексе или нет и почему. Только чтение."""
    api = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["URL", "Verdict", "Coverage", "LastCrawl", "GoogleCanonical", "UserCanonical", "Robots", "Indexing"])
        for i, u in enumerate(urls, 1):
            r = s.post(api, data=json.dumps({"inspectionUrl": u, "siteUrl": site}),
                       headers={"Content-Type": "application/json"})
            if r.status_code == 429:
                print(f"Лимит Google на проверку адресов исчерпан на {i - 1}-м адресе. Остальные завтра.")
                break
            explain(r, email)
            x = r.json().get("inspectionResult", {}).get("indexStatusResult", {})
            w.writerow([u, x.get("verdict", ""), x.get("coverageState", ""), x.get("lastCrawlTime", ""),
                        x.get("googleCanonical", ""), x.get("userCanonical", ""), x.get("robotsTxtState", ""),
                        x.get("indexingState", "")])
    print(f"Проверено адресов: {i if urls else 0}. Сохранено: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--site")
    ap.add_argument("--out", default="files")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--list", action="store_true", help="показать сайты, к которым есть доступ")
    ap.add_argument("--submit-sitemap", metavar="URL", help="переотправить карту сайта в Search Console")
    ap.add_argument("--inspect", metavar="SITEMAP", help="статус индексации каждой страницы из этой карты сайта (Inspect.csv)")
    ap.add_argument("--max-inspect", type=int, default=200, help="сколько адресов проверять за запуск (лимит Google 2000 в день)")
    a = ap.parse_args()
    bad = check_key(a.key)
    if bad:
        sys.exit(bad)

    if a.submit_sitemap:
        if not a.site:
            sys.exit("Нужен --site")
        s, email = session(a.key, "https://www.googleapis.com/auth/webmasters")
        r = s.put(f"{BASE}/sites/{urllib.parse.quote(a.site, safe='')}/sitemaps/{urllib.parse.quote(a.submit_sitemap, safe='')}")
        if r.status_code == 403:
            sys.exit(f"Нет права отправлять карту (403). В Search Console → Настройки → Пользователи и разрешения дайте {email} право «Полный доступ».\n" + r.text[:300])
        explain(r, email)
        print(f"Карта сайта отправлена в Search Console: {a.submit_sitemap} (ответ {r.status_code})")
        return

    s, email = session(a.key)
    if a.list or not a.site:
        list_sites(s, email)
        return

    end = dt.date.today() - dt.timedelta(days=3)  # свежие дни у Google ещё не досчитаны
    start = end - dt.timedelta(days=a.days - 1)
    folder = os.path.join(a.out, f"gsc-api-{dt.date.today():%Y-%m-%d}")
    os.makedirs(folder, exist_ok=True)

    q = query(s, email, a.site, f"{start}", f"{end}", "query")
    p = query(s, email, a.site, f"{start}", f"{end}", "page")
    save(q, os.path.join(folder, "Queries.csv"), "Top queries")
    save(p, os.path.join(folder, "Pages.csv"), "Top pages")
    pq = query(s, email, a.site, f"{start}", f"{end}", ["page", "query"])
    with open(os.path.join(folder, "PageQueries.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Page", "Query", "Clicks", "Impressions", "Position"])
        for x in sorted(pq, key=lambda x: -x["impressions"]):
            w.writerow([x["keys"][0], x["keys"][1], int(x["clicks"]), int(x["impressions"]), f"{x['position']:.1f}"])
    if a.inspect:
        urls = sitemap_urls(a.inspect)[:a.max_inspect]
        inspect(s, email, a.site, urls, os.path.join(folder, "Inspect.csv"))
    print(f"Сайт: {a.site}. Период: {start} - {end}.")
    print(f"Запросов: {len(q)}, страниц: {len(p)}. Сохранено в {folder}")
    print(f"Разбор:  py -X utf8 <папка скилла>/scripts/gsc_read.py \"{folder}\"")
    print(f"В индексе, но без позиций:  py -X utf8 <папка скилла>/scripts/gsc_triage.py \"{folder}\" --site {a.site} --fetch")


if __name__ == "__main__":
    main()
