#!/usr/bin/env python3
"""Разбор выгрузки Google Search Console (SEO/GEO агент, шаги П1 и П6).

Понимает:
- ZIP, который Search Console скачивает по кнопке «Экспорт» → «Скачать CSV»;
- папку с распакованными файлами (Queries.csv / Запросы.csv, Pages.csv / Страницы.csv);
- папку, которую сделал scripts/gsc_api.py.

Колонки читаются по порядку (запрос, клики, показы, CTR, позиция), поэтому язык
интерфейса Search Console не важен.

Запуск:  py -X utf8 gsc_read.py <zip или папка> [--brand "окнадом,oknadom"] [--top 15]
Только стандартная библиотека Python.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import csv
import io
import os
import re
import sys
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

QUESTION = re.compile(
    r"^(как|что|где|сколько|какой|какая|какие|почему|зачем|когда|можно ли|нужно ли|чем|кто|"
    r"як|що|де|скільки|який|яка|які|чому|навіщо|коли|чи|"
    r"how|what|where|which|why|when|who|can|is|are|does|do|"
    r"wie|was|wo|welche|welcher|warum|wann|wer|kann)\b",
    re.I,
)


def num(s):
    s = (s or "").strip().replace(" ", "").replace(" ", "").replace("%", "")
    if not s:
        return 0.0
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def read_csv_text(text):
    text = text.lstrip("﻿")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return None, []
    head, data = rows[0], rows[1:]
    out = []
    for r in data:
        if len(r) < 5 or not r[0].strip():
            continue
        out.append({"key": r[0].strip(), "clicks": num(r[1]), "impr": num(r[2]),
                    "ctr": num(r[3]), "pos": num(r[4])})
    return head, out


def kind_of(name, head):
    n = name.lower()
    h = (head[0] if head else "").lower()
    if "pagequer" in n or n.startswith(("inspect", "triage")):
        return None  # PageQueries.csv и Inspect.csv из gsc_api.py читает gsc_triage.py
    if "quer" in n or "запрос" in n or "запит" in n or "quer" in h or "запрос" in h or "запит" in h or "suchanfrag" in h:
        return "queries"
    if "page" in n or "страниц" in n or "сторін" in n or "page" in h or "страниц" in h or "сторін" in h or "seite" in h:
        return "pages"
    return None


def load(path):
    files = {}
    if os.path.isfile(path) and path.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.lower().endswith(".csv"):
                    files[os.path.basename(n)] = z.read(n).decode("utf-8", "replace")
    elif os.path.isdir(path):
        for n in os.listdir(path):
            if n.lower().endswith(".csv"):
                with open(os.path.join(path, n), encoding="utf-8", errors="replace") as f:
                    files[n] = f.read()
    elif os.path.isfile(path) and path.lower().endswith(".csv"):
        with open(path, encoding="utf-8", errors="replace") as f:
            files[os.path.basename(path)] = f.read()
    else:
        sys.exit(f"Не нашла файл или папку: {path}")
    got = {}
    for n, t in files.items():
        head, rows = read_csv_text(t)
        k = kind_of(n, head)
        if k and rows:
            got[k] = rows
    return got


def fmt(r):
    return f"{r['key'][:70]:70}  клики {int(r['clicks']):>5}  показы {int(r['impr']):>6}  поз. {r['pos']:.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--brand", default="", help="слова бренда через запятую, чтобы отделить брендовые запросы")
    ap.add_argument("--top", type=int, default=15)
    a = ap.parse_args()

    got = load(a.path)
    q = got.get("queries", [])
    p = got.get("pages", [])
    if not q and not p:
        sys.exit("В выгрузке нет таблиц запросов и страниц. Нужен ZIP из «Эффективность» → «Экспорт» → «Скачать CSV».")

    print("Search Console: разбор выгрузки")
    if "gsc-api-" in a.path:
        print("Период: тот, что напечатал gsc_api.py (по умолчанию 90 дней).")
    else:
        print("Период: тот, что был выбран в Search Console при выгрузке (по умолчанию 3 месяца).")
    print()
    if q:
        clicks = sum(r["clicks"] for r in q)
        impr = sum(r["impr"] for r in q)
        print(f"Запросов в выгрузке: {len(q)}. Клики по ним: {int(clicks)}, показы: {int(impr)}.")
        print("(Search Console прячет редкие запросы, поэтому сумма меньше, чем в шапке отчёта. Это нормально.)")

        brand = [w.strip().lower() for w in a.brand.split(",") if w.strip()]
        if brand:
            b = [r for r in q if any(w in r["key"].lower() for w in brand)]
            nb_clicks = clicks - sum(r["clicks"] for r in b)
            print(f"Брендовых запросов: {len(b)}, клики без бренда: {int(nb_clicks)}.")

        print(f"\nТоп-{a.top} запросов по показам:")
        for r in sorted(q, key=lambda r: -r["impr"])[: a.top]:
            print("  " + fmt(r))

        near = [r for r in q if 8 <= r["pos"] <= 20 and r["impr"] >= 10]
        print(f"\nПочти в топе (позиция 8-20, от 10 показов): {len(near)}. Эти страницы проще всего поднять.")
        for r in sorted(near, key=lambda r: -r["impr"])[: a.top]:
            print("  " + fmt(r))

        qs = [r for r in q if QUESTION.search(r["key"])]
        print(f"\nЗапросы-вопросы: {len(qs)}. Кандидаты в частые вопросы и статьи.")
        for r in sorted(qs, key=lambda r: -r["impr"])[: a.top]:
            print("  " + fmt(r))

        zero = [r for r in q if r["clicks"] == 0 and r["impr"] >= 50]
        if zero:
            print(f"\nМного показов, ноль кликов (от 50 показов): {len(zero)}. Проверить title и description.")
            for r in sorted(zero, key=lambda r: -r["impr"])[: a.top]:
                print("  " + fmt(r))

    if p:
        print(f"\nСтраниц в выгрузке: {len(p)}. Топ по кликам:")
        for r in sorted(p, key=lambda r: (-r["clicks"], -r["impr"]))[: a.top]:
            print("  " + fmt(r))

    print("\nЭто цифры, а не выводы. Мало данных (новый сайт, первые недели): так и пиши, «н/д», не «ноль спроса».")


if __name__ == "__main__":
    main()
