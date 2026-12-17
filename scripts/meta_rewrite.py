#!/usr/bin/env python3
"""Гейт переписывания title, description и H1 (SEO/GEO агент, шаг Б5, правки «было → стало»).

Одно правило на весь агент: его вызывает text_gate.py (рабочая копия + --before), и его же
запускают отдельно по таблице «было → стало», когда правки отдаются пакетом для админки
или конструктора (рабочей копии нет).

Три БЛОКА (почему: страница уже работала и приносила трафик, правка вслепую его роняет):
  1. Один ключ на три поля. Новые title, description и H1 повторяют одну и ту же фразу
     слово в слово (от 3 слов и не меньше 70% слов H1). Три поля должны закрывать разные
     формулировки запроса, а не трижды одну.
  2. Выкинуты коммерческие слова. В старом title было «купить / цена / от производителя /
     заказать / недорого / доставка / в наличии / опт / скидка» (на 11 языках), в новом нет,
     и в files/changes.md нет причины (строка с адресом страницы и словом «коммерческие» +
     объяснение от 5 слов). В таблице: колонка «причина» строки title со словом «коммерческие».
  3. Страница с кликами в Search Console. title, description или H1 изменены, а в задании
     (files/page-map.md, раздел этой страницы) нет строки «GSC:» с её запросами, которые дают
     клики, и строки «Кластер:» с полным кластером (от 10 фраз, с главным запросом).
     Порог кликов: --min-clicks (по умолчанию 1).
     Данных Search Console нет совсем, а переписан РАБОЧИЙ title (был нормальный, от 2 слов,
     не «Главная / Home / Untitled»): тоже БЛОК, пока не передано --no-gsc "<причина>" (сайт новый,
     ресурса нет): тогда ВНИМАНИЕ с причиной в журнале. Пустой или пустышка-title на новом сайте
     пишется с нуля без Search Console: молча.

Изменения, которых не было (поле не трогали), агенту не вменяются: старый повтор ключа идёт
во ВНИМАНИЕ.

Запуск по таблице:
  py -X utf8 meta_rewrite.py --table files/meta-changes.csv [--page-map files/page-map.md]
      [--changes files/changes.md] [--gsc files/gsc-api-ГГГГ-ММ-ДД | выгрузка.zip] [--no-gsc "причина"]
      [--brand "MANEZH,Манеж"] [--log files/gate-log.txt]
Таблица (CSV, UTF-8): адрес,поле,было,стало,причина   поле = title | description | h1
Без --page-map, --changes, --gsc ищет их в files/ папки проекта (рядом с таблицей или в текущей).
Выход: 0 пройдено, 1 есть БЛОК, 2 ошибка запуска. Только стандартная библиотека Python.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import argparse
import csv
import datetime as dt
import glob
import io
import os
import re
import sys
import urllib.parse
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

FIELDS = ("title", "description", "h1")
SAME_RUN_MIN = 3        # общая фраза от стольких слов
SAME_RUN_SHARE = 0.7    # и не меньше этой доли слов H1 (модель + слово «окна» в трёх полях это норма)
CLUSTER_MIN = 10        # «полный кластер» в задании: не меньше стольких фраз
GSC_MIN_CLICKS = 1      # с какого числа кликов страница считается рабочей (--min-clicks)
GSC_MIN_IMPR = 50       # или с какого числа показов за период выгрузки (--min-impr; выгрузка gsc_api.py = 28 дней)
QUERY_MIN_IMPR = 10     # запрос без кликов идёт в «GSC:» и в проверку слов, если у него столько показов
GSC_TOP = 15            # сколько запросов страницы с кликами должно быть в строке «GSC:»
REASON_MIN_WORDS = 5    # «так лучше», «не нужно» причиной не считаются

# Коммерческие слова: группа -> шаблон (начала слов, 11 языков агента: ru uk en de pl es fr it pt nl tr)
COMMERCIAL = {
    "купить": r"куп(?:и|у|і|ля)\w*|придба\w*|buy\w*|purchas\w*|kauf\w*|kup(?:i|u|n|o)\w*|compr(?:a|e|ar)\w*|achet\w*|acquist\w*|koop\w*|satın",
    "цена": r"цен(?:а|ы|у|е|ой|ам|ами|ах)?|ціна|ціни|ціну|цін|стоимост\w*|вартіст\w*|вартост\w*|прайс\w*|price\w*|cost|costs|preis\w*|"
            r"cen(?:a|y|ie|ę|ami)|cennik\w*|precio\w*|prix|prezz\w*|preço\w*|prijs\w*|fiyat\w*",
    "от производителя": r"производител\w*|виробник\w*|завод\w*|manufactur\w*|factory|hersteller\w*|fabrik\w*|producent\w*|"
                        r"fabricant\w*|fabricante\w*|produttor\w*|fabrikant\w*|üretici\w*",
    "заказать": r"заказ\w*|замов\w*|order\w*|bestell\w*|zamów\w*|zamow\w*|pedid\w*|encomend\w*|commander|ordin\w*|sipariş\w*",
    "недорого": r"недорог\w*|дешев\w*|дешёв\w*|cheap\w*|affordabl\w*|günstig\w*|preiswert\w*|tani\w*|tanio|barat\w*|"
                r"pas cher|econom\w*|goedkop\w*|ucuz\w*",
    "доставка": r"доставк\w*|доставл\w*|deliver\w*|shipping|liefer\w*|versand\w*|dostaw\w*|envío|envio|livraison|consegn\w*|bezorg\w*|teslimat\w*",
    "в наличии": r"наличи\w*|наявн\w*|in stock|lager\w*|dostępn\w*|disponib\w*|op voorraad|stokta",
    "опт": r"опт|оптом|оптов\w*|wholesale|großhandel\w*|hurt\w*|mayoreo|mayorista\w*|ingrosso|atacado|groothandel\w*|toptan",
    "скидка": r"скидк\w*|знижк\w*|акци\w*|акці\w*|распродаж\w*|розпродаж\w*|sale|discount\w*|rabatt\w*|angebot\w*|promocj\w*|"
              r"zniżk\w*|descuento\w*|oferta\w*|promo\w*|sconto\w*|korting\w*|indirim\w*",
}
COMMERCIAL_RE = {k: re.compile(r"(?<![\w-])(?:" + v + r")(?![\w-])", re.I) for k, v in COMMERCIAL.items()}
REASON_MARK = re.compile(r"коммерч|комерц|commercial|kommerz|komercyj|comercial|commercia", re.I)
# причина, почему из title ушли слова запросов: строка «слова запросов: <почему, по данным>»
QUERY_MARK = re.compile(r"слова\s+запрос\w*|слова\s+запит\w*|query\s+words|запрос\w*\s*:|запит\w*\s*:|queries\s*:|suchanfrage\w*\s*:", re.I)
# «влезть в 60 знаков» причиной не считается: длину добирают другими словами, а не запросами страницы
LENGTH_EXCUSE = re.compile(r"длин|символ|знак|довжин|length|characters|chars|zeichen|znak|\b60\b|\b65\b|\b70\b", re.I)
# город или район в старом title: «… in Uluwatu», «… в Киеве», «… у Львові», «… in Berlin»
LOC_RE = re.compile(r"(?<![\w-])(?:in|в|во|у|im|w|en|à|em|na|da|di|near|біля|около)\s+((?:[A-ZА-ЯЁІЇЄҐÄÖÜŁŚŻŹ][\w'’-]+)(?:\s+[A-ZА-ЯЁІЇЄҐÄÖÜŁŚŻŹ][\w'’-]+)?)")
WORD = re.compile(r"\w+(?:[-'’ʼ]\w+)*", re.U)
STOP = {"и", "в", "на", "с", "со", "для", "по", "от", "из", "і", "й", "та", "у", "з", "зі", "із", "від", "до",
        "the", "a", "an", "and", "of", "for", "in", "with", "to", "und", "der", "die", "das", "mit", "für", "von"}


# Пустышки вместо title: их переписывание не трогает рабочее, БЛОКа «нет Search Console» не даёт
JUNK_TITLE = re.compile(r"^(?:главная|главная страница|головна|головна сторінка|home|homepage|home page|startseite|start|"
                        r"strona g[łl]ówna|inicio|accueil|untitled|untitled document|без названия|без назви|новая страница|"
                        r"нова сторінка|new page|page|страница|сторінка|document|документ|index|welcome|добро пожаловать|"
                        r"ласкаво просимо|willkommen|my site|мой сайт|site|сайт|test|тест)$", re.I)


# ---------- общие куски ----------

def npath(p):
    """адрес или полный URL -> путь без хвостового / в нижнем регистре"""
    p = (p or "").strip()
    if "://" in p:
        p = urllib.parse.urlparse(p).path
    p = urllib.parse.unquote(p).split("#")[0].split("?")[0]
    p = re.sub(r"/index\.html?$", "/", p)
    if not p.startswith("/"):
        p = "/" + p
    return (p.rstrip("/") or "/").lower()


def toks(s, brands=()):
    s = (s or "").lower().replace("’", "'").replace("ʼ", "'").replace("ё", "е")
    out = WORD.findall(s)
    bl = {b.lower() for b in brands}
    return [w for w in out if w not in bl]


def longest_common_run(lists):
    """самая длинная фраза (подряд идущие слова), которая есть во всех списках"""
    if not lists or any(not x for x in lists):
        return []
    base = min(lists, key=len)
    others = [" " + " ".join(x) + " " for x in lists if x is not base]
    best = []
    for i in range(len(base)):
        for j in range(len(base), i + len(best), -1):
            cand = base[i:j]
            needle = " " + " ".join(cand) + " "
            if all(needle in o for o in others):
                best = cand
                break
    return best


def _cut(lst, run):
    """список слов без первого вхождения фразы run"""
    n = len(run)
    for i in range(len(lst) - n + 1):
        if lst[i:i + n] == run:
            return lst[:i] + lst[i + n:]
    return lst


def is_entity_name(run, old, new, brands=()):
    """общая фраза = название места, бренда, модели: оно же стояло в старом title или H1
       (название не меняли, ключ не вписывали), или в новом H1 слова фразы с заглавной и коммерческих слов в ней нет
       (новое или переименованное место). «Тентова пергола … зі зсувним дахом» строчными остаётся ключом."""
    needle = " " + " ".join(run) + " "
    for k in ("title", "h1"):
        if old.get(k, "").strip() and needle in " " + " ".join(toks(old[k], brands)) + " ":
            return True
    if commercial_groups(" ".join(run)):
        return False
    orig = WORD.findall(new.get("h1", "") or "")
    low = [w.lower().replace("ё", "е") for w in orig]
    sig = [w for w in run if w not in STOP]
    caps = 0
    for w in sig:
        if w in low:
            o = orig[low.index(w)]
            caps += 1 if (o[:1].isupper() or o[:1].isdigit()) else 0
    return bool(sig) and caps >= 0.7 * len(sig)


def commercial_groups(s):
    return {k for k, rx in COMMERCIAL_RE.items() if rx.search(s or "")}


def split_list(s):
    return [x.strip().strip("«»\"'").lower() for x in re.split(r"[,;|\n]", s or "") if x.strip().strip("«»\"'")]


# ---------- задание (page-map), причины (changes), Search Console ----------

def parse_page_map(text):
    """files/page-map.md -> путь -> {"main": str, "gsc": [..], "cluster": [..]}"""
    out, cur = {}, None
    for line in (text or "").splitlines():
        h = re.match(r"^#{2,4}\s+(\S+)", line)
        if h:
            cur = npath(h.group(1)) if h.group(1).startswith(("/", "http")) else None
            if cur:
                out.setdefault(cur, {"main": "", "gsc": [], "cluster": []})
            continue
        if not cur:
            continue
        m = re.match(r"^\s*[-*]?\s*([^:]{2,40}):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).strip().lower(), m.group(2)
        if key in ("главный", "головний", "main", "haupt", "hauptkeyword", "главный запрос", "головний запит"):
            out[cur]["main"] = val.strip().lower()
        elif key in ("gsc", "gsc-запросы", "gsc-запити", "запросы gsc", "запити gsc", "search console"):
            out[cur]["gsc"] += split_list(val)
        elif key in ("кластер", "кластер семантики", "cluster", "semantik-cluster", "keyword cluster"):
            out[cur]["cluster"] += split_list(val)
    return out


def reasons_from_changes(text):
    """files/changes.md -> путь -> [строки с причиной про коммерческие слова]"""
    out, cur = {}, None
    for line in (text or "").splitlines():
        h = re.match(r"^#{1,4}\s+(.*)$", line)
        if h:
            pm = re.search(r"(/[^\s)»\"]*|https?://\S+)", h.group(1))
            cur = npath(pm.group(1)) if pm else None
            continue
        if not (REASON_MARK.search(line) or QUERY_MARK.search(line)):
            continue
        # раздел страницы (## /адрес) главнее: в строке причины может стоять ссылка на другую страницу
        targets = {cur} if cur else {npath(x) for x in re.findall(r"(?<![\w/])(/[\w\-./%]*)", line)}
        for t in targets:
            out.setdefault(t, []).append(line.strip())
    return out


def reason_ok(lines, mark=REASON_MARK, no_length=False):
    for l in lines or []:
        if mark.search(l):
            rest = mark.split(l, 1)[-1]
        elif REASON_MARK.search(l) or QUERY_MARK.search(l):
            continue  # причина про другое правило
        else:
            rest = l  # колонка «причина» таблицы без пометки: общая причина
        if no_length and LENGTH_EXCUSE.search(rest):
            continue
        rest = re.sub(r"^\w*\s*(?:слова|слів|words|wörter|słowa|palabras|mots|parole|palavras|woorden|kelimeler)?\s*[:\-–—]?", "", rest, flags=re.I)
        if re.fullmatch(r"\W*(?:так\s+лучше|так\s+краще|не\s+нужн\w*|не\s+потрібн\w*|better|sounds better)\W*", rest, re.I):
            continue
        if len(WORD.findall(rest)) >= REASON_MIN_WORDS:
            return True
    return False


def _csv_rows(text):
    return list(csv.reader(io.StringIO(text.lstrip("﻿"))))


def _num(s):
    s = (s or "").replace(" ", "").replace("\xa0", "").replace("%", "")
    s = s.replace(",", ".") if ("," in s and "." not in s) else s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def load_gsc(path):
    """папка gsc_api.py, распакованная выгрузка или ZIP «Экспорт» ->
       ({путь: клики}, {путь: [(запрос, клики, показы)]}) или (None, None), если страниц нет"""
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
    elif os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            files[os.path.basename(path)] = f.read()
    clicks, pq = None, {}
    for n, t in files.items():
        low = n.lower()
        rows = _csv_rows(t)
        if not rows:
            continue
        head = " ".join(rows[0]).lower()
        if "pagequer" in low:
            for r in rows[1:]:
                if len(r) >= 4 and r[0].strip():
                    pq.setdefault(npath(r[0]), []).append((r[1].strip().lower(), _num(r[2]), _num(r[3])))
        elif any(x in low for x in ("page", "страниц", "сторін", "seite")) or any(x in head for x in ("top pages", "страниц", "сторін", "seite")):
            clicks = clicks or {}
            for r in rows[1:]:
                if len(r) >= 2 and r[0].strip():
                    clicks[npath(r[0])] = clicks.get(npath(r[0]), 0) + _num(r[1])
    if clicks is None and pq:
        clicks = {}
        for p_, qs in pq.items():
            clicks[p_] = sum(c for _, c, _ in qs)
    return clicks, pq


def load_gsc_impr(path):
    """показы по страницам из Pages.csv (колонка Impressions / Показы); нет файла: сумма показов из PageQueries.csv"""
    clicks, pq = load_gsc(path)
    impr = {}
    files = []
    if os.path.isdir(path):
        files = [os.path.join(path, n) for n in os.listdir(path) if n.lower().endswith(".csv")]
    for fn in files:
        low = os.path.basename(fn).lower()
        if "pagequer" in low or not any(x in low for x in ("page", "страниц", "сторін", "seite")):
            continue
        with open(fn, encoding="utf-8", errors="replace") as f:
            rows = _csv_rows(f.read())
        if not rows:
            continue
        head = [h.strip().lower() for h in rows[0]]
        ii = next((i for i, h in enumerate(head) if h in ("impressions", "показы", "покази", "impressionen", "wyświetlenia")), None)
        if ii is None:
            continue
        for r in rows[1:]:
            if len(r) > ii and r[0].strip():
                impr[npath(r[0])] = impr.get(npath(r[0]), 0) + _num(r[ii])
    if not impr and pq:
        impr = {p_: sum(im for _, _, im in qs) for p_, qs in pq.items()}
    return impr


def same_word(a, b):
    """слово то же: совпало или общее начало от 5 букв (prices/price, київ/києві не ловим, это ок)"""
    if a == b:
        return True
    s, l = sorted((a, b), key=len)
    if len(s) >= 4 and l.startswith(s) and len(l) - len(s) <= 2:
        return True  # окончание: киев / киеве, price / prices
    n = min(len(a), len(b))
    return n >= 5 and a[:max(5, n - 2)] == b[:max(5, n - 2)]


def lost_words(old_title, new_title, queries, brands=()):
    """слова запросов страницы и город/район, которые были в старом title и пропали из нового"""
    new_w = toks(new_title, brands)
    old_w = set(toks(old_title, brands))
    qw = set()
    for q in queries:
        qw.update(w for w in toks(q, brands) if w not in STOP and not w.isdigit())
    lost = []
    for w in sorted(old_w):
        if w in STOP or w.isdigit() or commercial_groups(w):
            continue  # коммерческие слова ловит правило 2
        if any(same_word(w, x) for x in qw) and not any(same_word(w, x) for x in new_w):
            lost.append(w)
    for m in LOC_RE.finditer(old_title or ""):
        for w in toks(m.group(1), brands):
            if w not in lost and w not in STOP and not any(same_word(w, x) for x in new_w):
                lost.append(w)
    return lost


def find_project_files(start):
    """files/page-map.md, files/changes.md и свежая выгрузка Search Console рядом с проектом"""
    d = os.path.abspath(start or ".")
    for _ in range(4):
        if os.path.isdir(os.path.join(d, "files")) and (os.path.isfile(os.path.join(d, "seo-geo-project.md"))
                                                        or os.path.isfile(os.path.join(d, "files", "page-map.md"))):
            break
        if os.path.basename(d) == "files":
            d = os.path.dirname(d)
            break
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    f = os.path.join(d, "files")
    pm = os.path.join(f, "page-map.md")
    ch = os.path.join(f, "changes.md")
    gsc = sorted(glob.glob(os.path.join(f, "gsc-api-*")), reverse=True)
    if not gsc:
        gsc = sorted([x for x in glob.glob(os.path.join(f, "*.zip"))
                      if re.search(r"gsc|search|console|performance|perf", os.path.basename(x), re.I)], reverse=True)
    return (pm if os.path.isfile(pm) else ""), (ch if os.path.isfile(ch) else ""), (gsc[0] if gsc else "")


# ---------- само правило ----------

def working_title(t, brands=()):
    """был нормальный title: от 2 слов без бренда и не пустышка («Главная», «Home», «Untitled»)"""
    w = toks(t, brands)
    core = " ".join(w)
    return len(w) >= 2 and not JUNK_TITLE.match(core) and not JUNK_TITLE.match((t or "").strip().lower())


TAIL_SEP = re.compile(r"\s+[|/·—–-]\s+|\s*\|\s*")


def guess_brands(pairs):
    """бренд без --brand: хвост title после разделителя («… | ОкнаДом»), если он стоит у 2+ страниц"""
    seen = {}
    for path, pr in pairs.items():
        for side in ("before", "after"):
            t = ((pr.get(side) or {}).get("title") or "").strip()
            parts = [x.strip() for x in TAIL_SEP.split(t) if x.strip()]
            if len(parts) < 2:
                continue
            tail = parts[-1]
            if 1 <= len(WORD.findall(tail.lower())) <= 3:
                seen.setdefault(tail.lower(), set()).add(npath(path))
    out = []
    for tail, paths in seen.items():
        if len(paths) >= 2:
            out += WORD.findall(tail)
    return out


def check(pairs, page_map=None, reasons=None, gsc_clicks=None, gsc_pq=None, no_gsc="", brands=(), min_clicks=GSC_MIN_CLICKS,
          gsc_impr=None, min_impr=GSC_MIN_IMPR):
    """pairs: путь -> {"before": {title, description, h1}, "after": {...}}  (h1 строкой)
       Возвращает (БЛОК[], ВНИМАНИЕ[])."""
    B, W = [], []
    brands = list(brands) + guess_brands(pairs)
    if gsc_impr is None and gsc_pq:
        gsc_impr = {p_: sum(im for _, _, im in qs) for p_, qs in gsc_pq.items()}
    gsc_impr = gsc_impr or {}
    page_map = page_map or {}
    reasons = reasons or {}
    rewritten = []  # страницы, где переписан рабочий title (был нормальный, не пустышка)
    for path in sorted(pairs):
        p = npath(path)
        old = {k: (pairs[path].get("before") or {}).get(k, "") or "" for k in FIELDS}
        new = {k: (pairs[path].get("after") or {}).get(k, "") or "" for k in FIELDS}
        changed = {k for k in FIELDS if new[k].strip() and new[k].strip() != old[k].strip()}
        if not changed:
            continue
        if "title" in changed and working_title(old["title"], brands):
            rewritten.append(p)

        # 1. один ключ на три поля
        t3 = [toks(new[k], brands) for k in FIELDS]
        run = longest_common_run(t3)
        meaningful = [w for w in run if w not in STOP]
        if len(run) >= SAME_RUN_MIN and len(meaningful) >= 2 and len(run) >= SAME_RUN_SHARE * max(1, len(t3[2])):
            if is_entity_name(run, old, new, brands):
                # название места, бренда, модели стоит во всех полях законно; БЛОК, только если и после него поля одинаковы
                rest = [_cut(x, run) for x in t3]
                lists = rest[:2] + ([rest[2]] if len(rest[2]) >= 2 else [])
                run2 = longest_common_run(lists)
                # город вокруг названия («in Cape Town») в трёх полях это норма локальной страницы: БЛОК от 3 значимых слов
                if len([w for w in run2 if w not in STOP]) >= 3:
                    B.append(f"{path}: после названия «{' '.join(run)}» поля повторяют и остальное слово в слово: «{' '.join(run2)}». "
                             "Название может стоять везде, а вокруг него title, description и H1 закрывают разные формулировки запроса")
            else:
                msg = (f"{path}: title, description и H1 повторяют один ключ слово в слово: «{' '.join(run)}». "
                       "Три поля закрывают разные формулировки запроса из кластера (title: главный + коммерческое слово, "
                       "description: факт и сопутствующие, H1: живая форма)")
                B.append(msg)

        # 2. выкинуты коммерческие слова из title
        if "title" in changed and old["title"].strip():
            lost = sorted(commercial_groups(old["title"]) - commercial_groups(new["title"]))
            if lost and not reason_ok(reasons.get(p)):
                B.append(f"{path}: из title убраны коммерческие слова ({', '.join(lost)}): «{old['title'][:80]}» → «{new['title'][:80]}». "
                         "Верни их в title или запиши причину в files/changes.md строкой с адресом страницы: "
                         "«коммерческие слова: <почему убрали, по данным>»")

        # 3. рабочая страница в Search Console: клики от --min-clicks или показы от --min-impr
        if gsc_clicks is not None and any(old[k].strip() for k in changed):
            c = gsc_clicks.get(p, 0)
            im = gsc_impr.get(p, 0)
            if c >= min_clicks or im >= min_impr:
                task = page_map.get(p)
                need = []
                top = [q for q, cl, qi in sorted(gsc_pq.get(p, []) if gsc_pq else [], key=lambda x: (-x[1], -x[2]))
                       if cl > 0 or qi >= QUERY_MIN_IMPR][:GSC_TOP]
                if not task:
                    need.append("раздела этой страницы в files/page-map.md")
                else:
                    got_q = set(task["gsc"])
                    if top:
                        miss = [q for q in top if q not in got_q]
                        if miss:
                            need.append(f"в строке «GSC:» запросов страницы с кликами и показами ({len(miss)} из {len(top)}: «{'», «'.join(miss[:5])}»)")
                    elif len(got_q) < 3:
                        need.append("строки «GSC:» с запросами страницы (нет PageQueries.csv: впиши хотя бы 3 запроса с кликами или показами из отчёта страницы)")
                    if len(task["cluster"]) < CLUSTER_MIN:
                        need.append(f"строки «Кластер:» с полным кластером (сейчас {len(task['cluster'])}, нужно от {CLUSTER_MIN} фраз)")
                    elif task["main"] and task["main"] not in task["cluster"] and task["main"] not in got_q:
                        need.append("главного запроса в кластере")
                # 4. слова запросов страницы и город, которые были в старом title, пропали из нового
                if "title" in changed and old["title"].strip():
                    gone = lost_words(old["title"], new["title"], top, brands)
                    if not gone:
                        lnew = (new["title"] or "").lower()
                        for m in LOC_RE.finditer(old["title"]):
                            if m.group(0).lower() not in lnew:
                                W.append(f"{path}: город в title остался, но связка «{m.group(0)}» ушла "
                                         f"(«{old['title'][:70]}» → «{new['title'][:70]}»). Если запросы страницы вида «название + город» "
                                         "дают показы, проверь их через 2-4 недели после выкладки")
                                break
                    if gone and not reason_ok(reasons.get(p), QUERY_MARK, no_length=True):
                        B.append(f"{path}: из title пропали слова, по которым страницу находят ({', '.join(gone)}): "
                                 f"«{old['title'][:90]}» → «{new['title'][:90]}». Запросы страницы в Search Console их содержат, "
                                 "город и район тоже держат страницу в поиске. Верни их или запиши причину по данным в files/changes.md "
                                 "строкой с адресом страницы: «слова запросов: <почему убрали>». «Влезть в 60 знаков» причиной не считается")
                if need:
                    B.append(f"{path}: страница рабочая в Search Console (кликов: {int(c)}, показов: {int(im)}), а title/description/H1 переписаны "
                             f"({', '.join(k for k in FIELDS if k in changed)}). Рабочую страницу не трогаем без её запросов и полной семантики: нет "
                             + "; нет ".join(need) + ". Иначе верни как было")
    if gsc_clicks is None and rewritten:
        shown = ", ".join(rewritten[:6]) + (f" и ещё {len(rewritten) - 6}" if len(rewritten) > 6 else "")
        if no_gsc.strip():
            W.append(f"данных Search Console нет ({no_gsc.strip()}); переписан рабочий title: {shown}")
        else:
            B.append(f"переписан рабочий title ({shown}), а данных Search Console нет: "
                     "не видно, какие из этих страниц уже приносят клики. Выгрузи Search Console (references/gsc-data.md) "
                     "и передай --gsc, или, если ресурса правда нет (сайт новый), --no-gsc \"<причина>\"")
    return B, W


# ---------- запуск по таблице ----------

def load_table(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.reader(f))
    if not rows:
        return {}, {}
    head = [h.strip().lower() for h in rows[0]]

    def col(*names):
        for n in names:
            if n in head:
                return head.index(n)
        return None
    ia, ifl = col("адрес", "url", "path", "страница", "сторінка"), col("поле", "field")
    ib, ie, ir = col("было", "було", "before", "old"), col("стало", "after", "new"), col("причина", "reason")
    if None in (ia, ifl, ib, ie):
        sys.exit("В таблице нужны колонки: адрес,поле,было,стало[,причина]")
    pairs, reasons = {}, {}
    for r in rows[1:]:
        if len(r) <= max(ia, ifl, ib, ie) or not r[ia].strip():
            continue
        fl = r[ifl].strip().lower()
        fl = {"заголовок": "title", "опис": "description", "описание": "description", "desc": "description",
              "h1": "h1", "title": "title", "description": "description"}.get(fl, fl)
        if fl not in FIELDS:
            continue
        p = r[ia].strip()
        d = pairs.setdefault(p, {"before": {}, "after": {}})
        d["before"][fl] = r[ib].strip()
        d["after"][fl] = r[ie].strip()
        if ir is not None and len(r) > ir and r[ir].strip():
            reasons.setdefault(npath(p), []).append(r[ir].strip())
    return pairs, reasons


def main():
    ap = argparse.ArgumentParser(description="Гейт переписывания title, description, H1 (таблица «было → стало»)")
    ap.add_argument("--table", required=True, help="CSV: адрес,поле,было,стало,причина")
    ap.add_argument("--page-map", default="")
    ap.add_argument("--changes", default="")
    ap.add_argument("--gsc", default="", help="папка gsc_api.py или ZIP «Экспорт» Search Console")
    ap.add_argument("--no-gsc", default="", help="причина, почему данных Search Console нет (сайт новый)")
    ap.add_argument("--min-clicks", type=int, default=GSC_MIN_CLICKS, help="с какого числа кликов страница рабочая (по умолчанию 1)")
    ap.add_argument("--min-impr", type=int, default=GSC_MIN_IMPR, help="или с какого числа показов (по умолчанию 50 за период выгрузки)")
    ap.add_argument("--brand", default="")
    ap.add_argument("--log", default="")
    a = ap.parse_args()
    if not os.path.isfile(a.table):
        print(f"Нет таблицы: {a.table}")
        return 2
    pairs, reasons = load_table(a.table)
    pm_f, ch_f, gsc_f = find_project_files(os.path.dirname(os.path.abspath(a.table)))
    pm_f, ch_f, gsc_f = a.page_map or pm_f, a.changes or ch_f, a.gsc or gsc_f
    page_map = parse_page_map(open(pm_f, encoding="utf-8", errors="replace").read()) if pm_f else {}
    if ch_f:
        for k, v in reasons_from_changes(open(ch_f, encoding="utf-8", errors="replace").read()).items():
            reasons.setdefault(k, []).extend(v)
    clicks, pq = load_gsc(gsc_f) if gsc_f else (None, None)
    impr = load_gsc_impr(gsc_f) if gsc_f else None
    brands = [b.strip() for b in a.brand.split(",") if b.strip()]
    B, W = check(pairs, page_map, reasons, clicks, pq, a.no_gsc, brands, a.min_clicks, impr, a.min_impr)
    print(f"Гейт «было → стало» · {a.table} · страниц {len(pairs)}"
          + (f" · Search Console: {gsc_f}" if gsc_f else " · Search Console: нет")
          + (f" · задание: {pm_f}" if pm_f else " · задание: нет"))
    for x in B:
        print("   БЛОК      " + x)
    for x in W:
        print("   внимание  " + x)
    ok = not B
    verdict = "ПРОЙДЕНО" if ok else "НЕ ПРОЙДЕНО"
    print(f"\nИТОГ: {verdict} · БЛОК {len(B)} · внимание {len(W)}")
    if not ok:
        print("Пока есть БЛОК: пакет правок не показывать и не отдавать. Чинить и запускать снова.")
    log = a.log or ("files/gate-log.txt" if os.path.isfile("seo-geo-project.md") else "")
    if log:
        os.makedirs(os.path.dirname(log) or ".", exist_ok=True)
        with open(log, "a", encoding="utf-8") as f:
            # отдельная метка: строка этой проверки не закрывает Б5 вместо text_gate.py
            f.write(f"--- {dt.datetime.now():%Y-%m-%d %H:%M} · было→стало: {a.table} · {verdict} · блок {len(B)} · внимание {len(W)}"
                    + (f" · без Search Console: {a.no_gsc}" if a.no_gsc else "") + "\n")
        print(f"Записано в журнал: {log}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
