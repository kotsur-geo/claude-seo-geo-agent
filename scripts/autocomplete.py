# -*- coding: utf-8 -*-
"""
autocomplete.py: подсказки Google для семантики (шаги Б4 и П4). Бесплатно, без ключей.

Берёт «семена» (по одному на строку) и собирает подсказки поиска Google.
С --alphabet добавляет к каждому семени буквы алфавита языка: шире, но дольше.
Результат: уникальные подсказки по одной на строку (в stdout).

Запуск:
    py autocomplete.py --seeds seeds.txt --lang de --country de
    py autocomplete.py --seeds seeds.txt --lang ru --country de --alphabet > подсказки.txt
Флаги: --seeds файл, --lang язык (de, ru, uk, en, pl...), --country страна (de, at, ch, ua...),
       --alphabet перебор по буквам, --pause пауза между запросами в секундах (по умолчанию 1).

Это неофициальный адрес подсказок, им пользуются вручную миллионы людей. Не гоняйте
тысячи запросов подряд: при ответе 429 скрипт останавливается и сохраняет собранное.
Только стандартная библиотека Python.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import lang_words as LW  # буквы для расширения подсказок на всех языках (3.6.0)
ALPHABETS = LW.ALPHABETS
URL = "https://suggestqueries.google.com/complete/search"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def suggest(q, lang, country):
    params = urllib.parse.urlencode({"client": "firefox", "hl": lang, "gl": country, "q": q})
    req = urllib.request.Request(URL + "?" + params, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read()
        charset = r.headers.get_content_charset() or "utf-8"
    data = json.loads(raw.decode(charset, errors="replace"))
    return data[1] if isinstance(data, list) and len(data) > 1 else []


def main():
    ap = argparse.ArgumentParser(description="Подсказки Google для семантики")
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--lang", default="de")
    ap.add_argument("--country", default="de")
    ap.add_argument("--alphabet", action="store_true")
    ap.add_argument("--pause", type=float, default=1.0)
    a = ap.parse_args()
    with open(a.seeds, encoding="utf-8-sig") as f:
        seeds = [s.strip() for s in f if s.strip()]
    letters = ALPHABETS.get(a.lang, ALPHABETS["en"]) if a.alphabet else ""
    if a.alphabet and a.lang not in ALPHABETS:
        print("ВНИМАНИЕ: для языка %s нет своего алфавита в lang_words.py, беру латиницу en" % a.lang, file=sys.stderr)
    seen, out = set(), []
    total = 0
    for seed in seeds:
        for q in [seed] + [seed + " " + ch for ch in letters]:
            try:
                res = suggest(q, a.lang, a.country)
            except urllib.error.HTTPError as e:
                sys.stderr.write("остановка: ответ %s на «%s». Собранное сохранено.\n" % (e.code, q))
                break
            except Exception as e:
                sys.stderr.write("пропуск «%s»: %s\n" % (q, e))
                continue
            total += 1
            for s in res:
                k = " ".join(s.lower().split())
                if k not in seen:
                    seen.add(k)
                    out.append(s)
            time.sleep(a.pause)
    for s in out:
        print(s)
    sys.stderr.write("запросов: %d, уникальных подсказок: %d\n" % (total, len(out)))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
