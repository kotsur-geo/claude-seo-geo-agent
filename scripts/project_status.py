# -*- coding: utf-8 -*-
"""
project_status.py: сверка файла проекта seo-geo-project.md (начало каждой сессии).

Печатает текущий шаг, последнюю запись журнала, хвосты и нарушения формата:
  - статус не из трёх разрешённых («не начат», «в работе», «сделан»);
  - шаг «сделан» без даты или без доказательства;
  - шаг «сделан» или «в работе», когда предыдущий по маршруту ещё не сделан;
  - больше одного шага «в работе»;
  - строки маршрута пропущены или переставлены;
  - шаг «сделан», а файла-доказательства нет на диске, он пустой или в нём остались
    заглушки шаблона (<...>, <__>, ГГГГ-ММ-ДД);
  - Б5, Б6, П5 «сделан» без строки «ПРОЙДЕНО» в files/gate-log.txt (scripts/text_gate.py):
    Б5 рабочая копия или пробная, Б6 живой сайт, П5 живой сайт со статьями.
  - ПГ (голос бренда) «сделан»: в files/voice/samples/ от 2 файлов и 1500 слов, в ab-test.md ответы
    на 8 пар и 2 задания «своими словами», скилл files/voice/skill/<имя>-write/SKILL.md с разделами
    «Запреты» (от 10 фраз), «Правки владельца», «Примеры», без заглушек и длинных тире, в check.md
    вердикт владельца и нейтральный текст не выбран как «свой». П5 после ПГ: «ПРОЙДЕНО» с «голос:».
  - П2 «сделан»: в files/business-dna.md один реальный человек (не сегмент «25-45», «все, кому»),
    заполнены боль, страхи, триггер и ещё 2 строки ДНК, от 10 фраз клиента и от 5 частых вопросов.
  - П4 «сделан»: у тем «пишем» в files/topics-table.csv заполнены «Для кого» и «Боль, страх или вопрос».
  - П5: в листе каждой статьи пункты 22-24 (читатель, боль, страх из портрета) «да» с цитатой из текста.
  - П5, П6, П7 «сделан» без раздела скептика в files/skeptic.md (все пункты [x] с доказательством
    после «→», строка «Поправлено:»), references/skeptic.md.
  - режим «весь сайт» (в «Паспорте» строка «Масштаб: весь сайт»), таблица files/pages.csv:
    Б2 без описи; Б4 без главного запроса у страниц услуг и районов; Б6 без выложенного пилота;
    страница «выложена» без «ПРОЙДЕНО» живого сайта, где она проверена; две пачки в работе сразу;
    пачка больше 10 страниц (пилот больше 5). Печатает прогресс по страницам.
  - продающие страницы (шаг ПП, references/pp-sales-pages.md), любой масштаб, если есть files/pages.csv:
    страница пачки «ПП-…» «выложена» без «ПРОЙДЕНО» живого сайта, где она проверена с --sales (строка «[продающая]»);
    две пачки в работе сразу; пачка больше 10 страниц. Печатает прогресс продающих страниц.

Запуск:
    py project_status.py путь/к/seo-geo-project.md [--open]
    Каждый запуск заодно собирает ОТЧЁТ.html в папке проекта (scripts/report_html.py); --open открывает его.
Выход: 0 порядок, 1 есть нарушения, 2 файл не найден или не читается.
Только стандартная библиотека Python.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import csv
import os
import re
import sys

ORDER = ["Б1", "Б2", "Б3", "Б4", "Б5", "Б6", "Б7", "Б8", "П1", "П2", "ПГ", "П3", "П4", "П5", "П6", "П7"]
# Набор шагов агента: файл EDITION в корне скилла.
_ED_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "EDITION")
EDITION = (open(_ED_FILE, encoding="utf-8").read().strip().lower() if os.path.isfile(_ED_FILE) else "full") or "full"
ORDERS = {
    "start": ORDER[:8],
    "full": ORDER,
}
ORDER = ORDERS.get(EDITION, ORDERS["full"])
VOICE_MIN_WORDS = 1500
VOICE_MIN_SAMPLES = 2
VOICE_MIN_BANS = 10
VOICE_PAIRS = 8
VOICE_RETELL = 2
STATUSES = {"не начат", "в работе", "сделан"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# Файлы, без которых шаг не считается сделанным (пути от папки проекта). Список = «хотя бы один из».
EVIDENCE = {
    "Б2": [["files/audit-report.md"]],
    "Б3": [["zamer/zamer-table.csv"]],
    "Б4": [["files/semantics.csv"], ["files/page-map.md"]],
    "Б5": [["files/changes.md"]],
    "П2": [["files/business-dna.md"]],
    "П3": [["zamer/zamer-table.csv"]],
    "П4": [["files/topics-table.csv"]],
    "П7": [["files/plan-3-months.md", "files/client-report.html"]],
}
SKIP_OK = {"Б3", "Б7"}  # можно пропустить по решению пользователя: в «Доказательстве» слово «пропущен»
GATE = {"Б5": ("рабочая копия", "пробная"), "Б6": ("живой",), "П5": ("живой",)}
TEMPLATE_LEFT = re.compile(r"<\.\.\.>|<__|ГГГГ-ММ-ДД|<ДОМЕН>")
# Платные сервисы и API, которых нет в агенте и нет у пользователя. Нашлись в данных шага: шаг не засчитан.
FOREIGN = re.compile(r"dataforseo|semrush|ahrefs|serpstat|similarweb|keyword ?planner|планировщик ключевых|"
                     r"\bsonar\b|api\.perplexity|perplexity api|openai api|chat/completions|api[- ]?(ключ|key)|"
                     r"mcp__", re.I)
FOREIGN_STEPS = {"Б3": ("zamer",), "П3": ("zamer",), "П6": ("zamer",), "Б4": ("files",), "П4": ("files",)}



def voice_problems(base):
    """Шаг ПГ (голос бренда): материалы, опрос, скилл, проверка вслепую."""
    out = []
    vdir = os.path.join(base, "files", "voice")
    sdir = os.path.join(vdir, "samples")
    samples = [f for f in (os.listdir(sdir) if os.path.isdir(sdir) else []) if f.lower().endswith((".txt", ".md"))]
    nwords = 0
    for f in samples:
        try:
            nwords += len(re.findall(r"\w+", open(os.path.join(sdir, f), encoding="utf-8-sig", errors="replace").read()))
        except OSError:
            pass
    if len(samples) < VOICE_MIN_SAMPLES or nwords < VOICE_MIN_WORDS:
        out.append("шаг ПГ: в files/voice/samples/ %d файлов и %d слов, нужно от %d файлов и %d слов речи владельца"
                   % (len(samples), nwords, VOICE_MIN_SAMPLES, VOICE_MIN_WORDS))
    ab = os.path.join(vdir, "ab-test.md")
    abt = open(ab, encoding="utf-8-sig", errors="replace").read() if os.path.isfile(ab) else ""
    picks = re.findall(r"^Выбор:[ \t]*(А|Б|A|B|оба|ни один)\b", abt, re.M | re.I)
    retell = [x for x in re.findall(r"^Как сказал пользователь:[ \t]*(.*)$", abt, re.M) if x.strip() and "<" not in x]
    if len(picks) < VOICE_PAIRS or len(retell) < VOICE_RETELL:
        out.append("шаг ПГ: в files/voice/ab-test.md ответов на пары %d из %d, заданий «своими словами» %d из %d"
                   % (len(picks), VOICE_PAIRS, len(retell), VOICE_RETELL))
    skills = []
    kdir = os.path.join(vdir, "skill")
    for d in (os.listdir(kdir) if os.path.isdir(kdir) else []):
        if os.path.isfile(os.path.join(kdir, d, "SKILL.md")):
            skills.append(os.path.join(kdir, d, "SKILL.md"))
    if not skills:
        out.append("шаг ПГ: нет скилла голоса files/voice/skill/<имя>-write/SKILL.md")
    for sk in skills[:1]:
        t = open(sk, encoding="utf-8-sig", errors="replace").read()
        name = re.search(r"^name:\s*(\S+)", t, re.M)
        if not name or not name.group(1).endswith("-write") or "<" in name.group(1):
            out.append("шаг ПГ: у скилла голоса нет имени вида <имя>-write")
        for sec in ("## Запреты", "## Правки владельца", "## Примеры"):
            if not re.search("^" + re.escape(sec) + r"\s*$", t, re.M):
                out.append("шаг ПГ: в скилле голоса нет раздела «%s»" % sec)
        body = re.sub(r"<!--.*?-->", "", t, flags=re.S)
        if re.search(r"<[^<>\n]{1,40}>", body):
            out.append("шаг ПГ: в скилле голоса остались заглушки шаблона <...>")
        m = re.search(r"^## Запреты\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
        bans = re.findall(r"«([^»]+)»", "\n".join(l for l in (m.group(1) if m else "").splitlines() if l.strip().startswith("-")))
        if len(bans) < VOICE_MIN_BANS:
            out.append("шаг ПГ: в «Запретах» скилла голоса %d фраз, нужно от %d" % (len(bans), VOICE_MIN_BANS))
        if "—" in body:
            out.append("шаг ПГ: в скилле голоса длинное тире")
    ck = os.path.join(vdir, "check.md")
    ckt = open(ck, encoding="utf-8-sig", errors="replace").read() if os.path.isfile(ck) else ""
    verdict = re.search(r"^Вердикт:[ \t]*(.+)$", ckt, re.M)
    neutral = re.search(r"^Нейтральный[^:\n]*:[ \t]*(\d)", ckt, re.M)
    chosen = re.search(r"^Выбрал[^:\n]*:[ \t]*(.+)$", ckt, re.M)
    if not verdict or "<" in verdict.group(1) or len(verdict.group(1).split()) < 3:
        out.append("шаг ПГ: в files/voice/check.md нет вердикта владельца его словами (строка «Вердикт:»)")
    if not neutral or not chosen:
        out.append("шаг ПГ: в files/voice/check.md нет номера нейтрального текста или выбора владельца")
    elif neutral.group(1) in re.findall(r"\d", chosen.group(1)):
        out.append("шаг ПГ: владелец выбрал нейтральный текст как «свой»: голос не снят, нужен ещё круг")
    return out


SKEPTIC_ITEMS = {"П5": 6, "П6": 6, "П7": 5} if EDITION == "full" else {}


# Строки ДНК по началу названия: шаблон пишет «Боль, его словами», живые портреты бывают «Боль, её словами», «Триггер», «Мифы»
DNA_ROWS = [("боль", r"бол"), ("страхи", r"страх"), ("триггер", r"триггер"), ("барьеры", r"что чуть не|барьер"),
            ("где искал и что сравнивал", r"где иска"), ("мифы", r"миф"), ("что изменилось после", r"что измени")]
DNA_MUST = ("боль", "страхи", "триггер")
DNA_MIN_PHRASES = 10
DNA_MIN_QUESTIONS = 5
# Сегмент вместо человека: «женщины 25-45», «все, кому нужны…», «целевая аудитория»
DNA_SEGMENT = re.compile(r"\b\d{2}\s*[-–]\s*\d{2}\b|\bвсе,? (кому|кто)\b|целев\w+ аудитори|\bмалый бизнес\b|\bвсе желающие\b", re.I)


def numbered_items(sec):
    return [m.group(1).strip() for m in re.finditer(r"^\s*\d+[.)]\s*(.*)$", sec, re.M) if len(m.group(1).strip()) > 3]


def dna_problems(base):
    """П2: портрет клиента по-настоящему заполнен: один реальный человек, его боль, страхи, триггер,
    10-15 его фраз, 5-8 вопросов. Тексты П5 пишутся из этого файла, пустой портрет = тексты мимо боли."""
    p = os.path.join(base, "files", "business-dna.md")
    if not os.path.isfile(p):
        return []  # отсутствие файла ловит EVIDENCE
    t = re.sub(r"<!--.*?-->", "", open(p, encoding="utf-8-sig", errors="replace").read(), flags=re.S)
    out = []
    who = re.search(r"\*\*Кто (?:он|она|они)[^*]*\*\*\s*(.+)", t)
    who_txt = who.group(1).strip() if who else ""
    if not who_txt or "<" in who_txt or len(who_txt) < 40:
        out.append("шаг П2: в business-dna.md не описан один реальный клиент («Кто он.»: кто, чем живёт, в какой ситуации начал искать)")
    elif DNA_SEGMENT.search(who_txt):
        out.append("шаг П2: «Кто он.» описывает сегмент («%s»), а нужен один реальный человек и его ситуация"
                   % DNA_SEGMENT.search(who_txt).group(0))
    filled, empty_must = 0, []
    cells = {}
    for m in re.finditer(r"^\|\s*([^|\n]+?)\s*\|([^|\n]*)\|", t, re.M):
        cells.setdefault(m.group(1).strip().lower(), m.group(2).strip())
    for name, rx in DNA_ROWS:
        val = next((v for k, v in cells.items() if re.match(rx, k)), "")
        if len(val) > 3 and "<" not in val:
            filled += 1
        elif name in DNA_MUST:
            empty_must.append(name)
    if empty_must:
        out.append("шаг П2: в ДНК клиента пусто: " + "; ".join(empty_must))
    if filled < 5:
        out.append("шаг П2: в ДНК клиента заполнено %d строк из %d, нужно от 5" % (filled, len(DNA_ROWS)))
    phrases = numbered_items(t.split("## Фразы клиента", 1)[1].split("\n## ", 1)[0]) if "## Фразы клиента" in t else []
    if len(phrases) < DNA_MIN_PHRASES:
        out.append("шаг П2: фраз клиента его словами %d, нужно от %d" % (len(phrases), DNA_MIN_PHRASES))
    qs = t.split("## Частые вопросы клиентов", 1)[1].split("\n## ", 1)[0] if "## Частые вопросы клиентов" in t else ""
    if len(numbered_items(qs)) < DNA_MIN_QUESTIONS:
        out.append("шаг П2: частых вопросов клиентов %d, нужно от %d" % (len(numbered_items(qs)), DNA_MIN_QUESTIONS))
    return out


TOPIC_WHO = "Для кого (кто из портрета)"
TOPIC_PAIN = "Боль, страх или вопрос его словами"


def topics_problems(base):
    """П4: у каждой темы «пишем» записано, для кого она и какую боль клиента закрывает (из business-dna.md)."""
    p = os.path.join(base, "files", "topics-table.csv")
    if not os.path.isfile(p):
        return []
    with open(p, encoding="utf-8-sig", errors="replace", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=";"))
    if not rows:
        return []
    head = [h.strip() for h in rows[0]]
    iw = next((i for i, h in enumerate(head) if h.startswith("Для кого")), None)
    ip = next((i for i, h in enumerate(head) if h.startswith("Боль")), None)
    ist = next((i for i, h in enumerate(head) if h.startswith("Статус")), None)
    if iw is None or ip is None:
        return ["шаг П4: в files/topics-table.csv нет колонок «%s» и «%s» (шаблон templates/topics-table.csv): "
                "добавь их и заполни для тем «пишем» из files/business-dna.md" % (TOPIC_WHO, TOPIC_PAIN)]
    miss = []
    for r in rows[1:]:
        st = r[ist].strip().lower() if ist is not None and ist < len(r) else ""
        if not st.startswith("пишем"):
            continue
        who = r[iw].strip() if iw < len(r) else ""
        pain = r[ip].strip() if ip < len(r) else ""
        if len(who) < 3 or len(pain) < 5:
            miss.append(r[0].strip() if r else "?")
    if miss:
        return ["шаг П4: у тем «пишем» не записано, для кого и какую боль закрывают: № " + ", ".join(miss)]
    return []


PAIN_ITEMS = (22, 23, 24)


def article_problems(base):
    """Каждая статья в files/content/<язык>/<адрес>.json (новые пачки тоже, а не только первые 2):
    свой проверочный лист files/content-check/<язык>-<адрес>.md без «нет» и упоминание в files/skeptic.md.
    Иначе вторая и дальнейшие пачки проходят мимо замка, потому что П5 уже «сделан»."""
    cdir = os.path.join(base, "files", "content")
    if not os.path.isdir(cdir):
        return []
    sk = os.path.join(base, "files", "skeptic.md")
    skt = open(sk, encoding="utf-8-sig", errors="replace").read() if os.path.isfile(sk) else ""
    out, nocheck, bad, nosk, nopain = [], [], [], [], []
    for lang in sorted(os.listdir(cdir)):
        ld = os.path.join(cdir, lang)
        if not os.path.isdir(ld):
            continue
        for fn in sorted(os.listdir(ld)):
            if not fn.endswith(".json"):
                continue
            slug = fn[:-5]
            cc = os.path.join(base, "files", "content-check", "%s-%s.md" % (lang, slug))
            if not os.path.isfile(cc):
                nocheck.append("%s/%s" % (lang, slug))
            else:
                ct = open(cc, encoding="utf-8-sig", errors="replace").read()
                if re.search(r"\|\s*нет\s*\|", ct, re.I) or re.search(r"\|\s*\|\s*(первая фраза: «\.\.\.»)?\s*\|\s*$", ct, re.M):
                    bad.append("%s/%s" % (lang, slug))
                # Боль клиента (пункты 22-24 листа): «да» и цитата из текста в доказательстве
                for n in PAIN_ITEMS:
                    m = re.search(r"^\|\s*%d\s*\|[^|\n]*\|\s*([^|\n]*)\|\s*([^|\n]*)\|" % n, ct, re.M)
                    if not m or not m.group(1).strip().lower().startswith("да") or "«" not in m.group(2) \
                            or re.search(r"«\s*\.\.\.\s*»|цитата из текста", m.group(2)):
                        nopain.append("%s/%s (п. %d)" % (lang, slug, n))
            if slug not in skt:
                nosk.append("%s/%s" % (lang, slug))
    if nocheck:
        out.append("П5: у статей нет проверочного листа files/content-check/<язык>-<адрес>.md: " + ", ".join(nocheck))
    if bad:
        out.append("П5: в проверочном листе есть «нет» или пустые пункты: " + ", ".join(bad))
    if nosk:
        out.append("П5: скептик не проверял статьи (адреса нет в files/skeptic.md): " + ", ".join(nosk))
    if nopain:
        out.append("П5: не доказано, что текст бьёт в боль клиента из портрета (пункты 22-24 проверочного листа: "
                   "«да» и цитата из текста): " + ", ".join(nopain))
    return out


def skeptic_problems(base, step):
    """Чек-лист скептика (references/skeptic.md) для П5, П6, П7 в files/skeptic.md."""
    f = os.path.join(base, "files", "skeptic.md")
    t = open(f, encoding="utf-8-sig", errors="replace").read() if os.path.isfile(f) else ""
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    m = re.search(r"^## " + re.escape(step) + r"\s*$(.*?)(?=^## |\Z)", t, re.M | re.S)
    if not m:
        return ["шаг %s «сделан», а в files/skeptic.md нет раздела «## %s» (скептик, references/skeptic.md)" % (step, step)]
    sec = m.group(1)
    items = re.findall(r"^\s*-\s*\[([ xXхХ])\]\s*(.*)$", sec, re.M)
    bad = []
    for mark, text in items:
        ev = text.split("→", 1)[1].strip() if "→" in text else ""
        if mark == " " or len(ev) < 3 or re.search(r"<[^>]*>", ev) or ev.lower() in ("да", "ок", "ok", "проверил", "всё ок", "все ок"):
            bad.append(text.split("→")[0].strip()[:50])
    out = []
    if len(items) < SKEPTIC_ITEMS[step]:
        out.append("скептик %s: пунктов %d из %d" % (step, len(items), SKEPTIC_ITEMS[step]))
    if bad:
        out.append("скептик %s: без [x] или без доказательства после «→»: %s" % (step, "; ".join(bad[:4])))
    fix = re.search(r"^Поправлено:[ \t]*(.+)$", sec, re.M)
    if not fix or "<" in fix.group(1):
        out.append("скептик %s: нет строки «Поправлено:»" % step)
    return out


def foreign_problems(base, step):
    """Замер и семантика только тем, что есть в агенте: свой браузер без входа, скрипты скилла.
    Платные API, ключи и данные из других папок компьютера пользователь не повторит."""
    out = []
    for sub in FOREIGN_STEPS.get(step, ()):
        root = os.path.join(base, sub)
        for dp, dn, fn in os.walk(root):
            for n in fn:
                p = os.path.join(dp, n)
                rel = os.path.relpath(p, base).replace("\\", "/")
                low = n.lower()
                if sub == "zamer" and low.endswith(".json"):
                    out.append("шаг %s: %s похож на ответ API, а замер делается в браузере без входа "
                               "(references/measure-run.md)" % (step, rel))
                    continue
                if not low.endswith((".md", ".csv", ".txt")) or low.endswith(".html"):
                    continue
                try:
                    m = FOREIGN.search(open(p, encoding="utf-8-sig", errors="replace").read())
                except OSError:
                    m = None
                if m:
                    out.append("шаг %s: в %s «%s»: платный сервис или API, которого нет в агенте. "
                               "Пересобери шаг только средствами агента (SKILL.md раздел 6а)" % (step, rel, m.group(0)))
    if step in ("Б3", "П3", "П6"):
        answers = [os.path.join(dp, n) for dp, dn, fn in os.walk(os.path.join(base, "zamer"))
                   for n in fn if n.lower().startswith("answers") and n.lower().endswith(".md")]
        txt = " ".join(open(a, encoding="utf-8-sig", errors="replace").read()[:3000] for a in answers).lower()
        if answers and "без входа" not in txt:
            out.append("шаг %s: в файле ответов замера нет строки «без входа» в шапке (references/measure-run.md, п. 2.7)" % step)
    return out


KEY_STEPS = {"Б6", "П1", "П5"}  # шаги, где агент подключает Search Console, Bing и автоотправку


def key_problems(base):
    """Ключи только свои: созданы пользователем в этом проекте и лежат в <проект>/keys/ (scripts/keys_place.py)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import keys_place
    texts = []
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if d.lower() not in ("keys", "zamer")]
        for n in fn:
            if n.lower().endswith((".md", ".txt", ".csv")):
                p = os.path.join(dp, n)
                try:
                    texts.append((os.path.relpath(p, base).replace("\\", "/"),
                                  open(p, encoding="utf-8-sig", errors="replace").read()))
                except OSError:
                    pass
    return keys_place.project_problems(base, texts)


def evidence_problems(step, base, proof, voice_done=False):
    out = []
    if step in SKIP_OK and "пропущен" in proof.lower():
        return out
    out.extend(foreign_problems(base, step))
    if step in KEY_STEPS:
        out.extend("шаг %s: %s. Подключи заново ключом, который пользователь создаст по шагам "
                   "(SKILL.md раздел 6а), а старую строку из проекта убери" % (step, x) for x in key_problems(base))
    if step == "ПГ":
        return voice_problems(base)
    if step in SKEPTIC_ITEMS:
        out.extend(skeptic_problems(base, step))
    if step == "П2":
        out.extend(dna_problems(base))
    if step == "П4":
        out.extend(topics_problems(base))
    if step == "П5":
        out.extend(article_problems(base))
    if step == "П6" and EDITION != "full":
        # П6 доказывается строками «после» в таблице замера Б3
        zt = os.path.join(base, "zamer", "zamer-table.csv")
        rows_after = 0
        if os.path.isfile(zt):
            with open(zt, encoding="utf-8-sig", errors="replace", newline="") as fh:
                rows_after = sum(1 for r in csv.reader(fh, delimiter=";")
                                 if len(r) > 1 and r[0].strip().lower() == "после" and DATE_RE.match(r[1].strip()))
        if rows_after < 5:
            out.append("шаг П6: в zamer/zamer-table.csv строк «после» с датой %d, нужно от 5 (те же вопросы, что в Б3)" % rows_after)
    for group in EVIDENCE.get(step, []):
        ok = False
        for rel in group:
            f = os.path.join(base, rel)
            if os.path.isfile(f) and os.path.getsize(f) > 20:
                try:
                    txt = open(f, encoding="utf-8-sig", errors="replace").read()
                except OSError:
                    txt = ""
                if TEMPLATE_LEFT.search(txt):
                    out.append("шаг %s: в %s остались заглушки шаблона" % (step, rel))
                ok = True
                break
        if not ok:
            out.append("шаг %s «сделан», но нет файла %s" % (step, " или ".join(group)))
    if step in GATE:
        log = os.path.join(base, "files", "gate-log.txt")
        passed = []
        if os.path.isfile(log):
            for line in open(log, encoding="utf-8", errors="replace"):
                if line.startswith("===") and "итог: ПРОЙДЕНО" in line:
                    mode = re.search(r"режим: ([^·]+)", line)
                    arts = re.search(r"статей (\d+)", line)
                    passed.append(((mode.group(1).strip() if mode else ""), int(arts.group(1)) if arts else 0,
                                   "· голос: " in line))
        modes = GATE[step]
        need_voice = step == "П5" and voice_done
        good = [x for x in passed if x[0] in modes and (step != "П5" or x[1] >= 2) and (not need_voice or x[2])]
        if not good:
            need = {"Б5": "проверка рабочей копии или пробной версии",
                    "Б6": "проверка живого сайта (--live)",
                    "П5": "проверка живого сайта со статьями (--articles, минимум 2)"
                          + (" и голосом бренда (--voice, шаг ПГ сделан)" if need_voice else "")}[step]
            out.append("шаг %s «сделан», а в files/gate-log.txt нет «ПРОЙДЕНО»: %s. "
                       "Запусти scripts/text_gate.py" % (step, need))
    return out


WORK_TYPES = ("услуга", "город/район")


def live_checked_paths(base, sales=False):
    """Адреса, проверенные text_gate.py на живом сайте с итогом ПРОЙДЕНО (sales: только строки страниц с отметкой «[продающая]», шаг ПП)."""
    out, cur = set(), False
    log = os.path.join(base, "files", "gate-log.txt")
    if not os.path.isfile(log):
        return out
    for line in open(log, encoding="utf-8", errors="replace"):
        if line.startswith("==="):
            cur = "режим: живой" in line and "итог: ПРОЙДЕНО" in line
        elif cur and line.strip() and (not sales or "[продающая]" in line):
            out.add(norm_path(line.split()[0]))
    return out


def norm_path(x):
    x = x.strip()
    if x.endswith("index.html"):
        x = x[:-len("index.html")]
    if x.endswith(".html"):
        x = x[:-5]
    return x.rstrip("/") or "/"


def is_pp(r):
    return r.get("Пачка", "").strip().upper().startswith("ПП")


def sales_pages(base):
    """Шаг ПП: проверки и прогресс продающих страниц по files/pages.csv (пачки «ПП-1», «ПП-2», ...)."""
    problems, info = [], []
    f = os.path.join(base, "files", "pages.csv")
    if not os.path.isfile(f):
        return problems, info
    with open(f, encoding="utf-8-sig", newline="") as fh:
        pages = [r for r in csv.DictReader(fh, delimiter=";") if is_pp(r)]
    if not pages:
        return problems, info
    checked = live_checked_paths(base, sales=True)
    unchecked = [r["Адрес"] for r in pages if r.get("Статус") == "выложена" and norm_path(r["Адрес"]) not in checked]
    if unchecked:
        problems.append("продающие страницы «выложена» без «ПРОЙДЕНО» живого сайта с --sales в files/gate-log.txt: %s. "
                        "Запусти text_gate.py --url ... --live --sales ... --paths ..." % ", ".join(unchecked[:8]))
    open_b = sorted({r.get("Пачка", "").strip() for r in pages if r.get("Статус") in ("в работе", "на пробной")})
    if len(open_b) > 1:
        problems.append("продающие страницы: в работе сразу несколько пачек (%s), сначала доведи одну до «выложена»" % ", ".join(open_b))
    sizes = {}
    for r in pages:
        sizes[r["Пачка"].strip()] = sizes.get(r["Пачка"].strip(), 0) + 1
    for b, n in sizes.items():
        if n > 10:
            problems.append("пачка продающих страниц «%s»: %d страниц, предел 10" % (b, n))
    cnt = lambda st: sum(1 for r in pages if r.get("Статус") == st)
    info.append("Продающие страницы (ПП): %d · выложено %d · на пробной %d · в работе %d"
                % (len(pages), cnt("выложена"), cnt("на пробной"), cnt("в работе")))
    return problems, info


def whole_site(base, rows_by_step):
    """Проверки и прогресс режима «весь сайт». Возвращает (нарушения, строки прогресса)."""
    problems, info = [], []
    f = os.path.join(base, "files", "pages.csv")
    done = lambda s: rows_by_step.get(s, {}).get("status") == "сделан"
    if not os.path.isfile(f):
        if done("Б2"):
            problems.append("режим «весь сайт»: Б2 «сделан», а описи страниц files/pages.csv нет (scripts/site_inventory.py)")
        return problems, info
    with open(f, encoding="utf-8-sig", newline="") as fh:
        pages = list(csv.DictReader(fh, delimiter=";"))
    work = [r for r in pages if r.get("Тип", "") in WORK_TYPES and str(r.get("Код", "")) == "200"
            and not r.get("Статус", "").startswith("не трогаем")]
    if done("Б4"):
        nokey = [r["Адрес"] for r in work if not r.get("Главный запрос", "").strip()]
        if nokey:
            problems.append("режим «весь сайт»: Б4 «сделан», а у %d страниц услуг и районов нет главного запроса в files/pages.csv (%s)"
                            % (len(nokey), ", ".join(nokey[:5])))
    pilot = [r for r in pages if r.get("Пачка", "").strip().lower() == "пилот"]
    if done("Б6"):
        if not pilot:
            problems.append("режим «весь сайт»: Б6 «сделан», а пилотных страниц (Пачка «пилот») в files/pages.csv нет")
        elif any(r.get("Статус") != "выложена" for r in pilot):
            problems.append("режим «весь сайт»: Б6 «сделан», а пилот выложен не весь")
    checked = live_checked_paths(base)
    unchecked = [r["Адрес"] for r in pages if r.get("Статус") == "выложена" and norm_path(r["Адрес"]) not in checked]
    if unchecked:
        problems.append("страницы «выложена» без «ПРОЙДЕНО» живого сайта в files/gate-log.txt: %s. Запусти text_gate.py --url ... --live --paths ..."
                        % ", ".join(unchecked[:8]))
    open_batches = sorted({r.get("Пачка", "").strip() for r in pages if r.get("Статус") in ("в работе", "на пробной")})
    if len(open_batches) > 1:
        problems.append("в работе сразу несколько пачек (%s): сначала доведи одну до «выложена»" % ", ".join(x or "без номера" for x in open_batches))
    sizes = {}
    for r in pages:
        b = r.get("Пачка", "").strip()
        if b:
            sizes[b] = sizes.get(b, 0) + 1
    for b, n in sizes.items():
        if n > (5 if b.lower() == "пилот" else 10):
            problems.append("пачка «%s»: %d страниц, предел %d" % (b, n, 5 if b.lower() == "пилот" else 10))
    cnt = lambda st: sum(1 for r in work if r.get("Статус") == st)
    info.append("Страницы услуг и районов (весь сайт): %d · выложено %d · на пробной %d · в работе %d · не начато %d"
                % (len(work), cnt("выложена"), cnt("на пробной"), cnt("в работе"), cnt("не начата")))
    left = [r["Адрес"] for r in work if r.get("Статус") != "выложена"]
    if left:
        info.append("Следующие страницы: " + ", ".join(left[:10]) + (" ..." if len(left) > 10 else ""))
    return problems, info


def section(text, title):
    m = re.search(r"^## " + re.escape(title) + r"\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8-sig") as f:
            text = f.read()
    except OSError as e:
        print("Файл проекта не открылся: %s" % e)
        return 2

    rows = []
    for line in section(text, "Статус шагов").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or cells[0] in ("Шаг", "") or set(cells[0]) <= set("-: "):
            continue
        rows.append({"step": cells[0].upper(), "name": cells[1], "status": cells[2].lower(),
                     "date": cells[3], "proof": cells[4], "result": cells[5]})

    problems = []
    base = os.path.dirname(os.path.abspath(argv[1]))
    steps = [r["step"] for r in rows]
    if steps != ORDER:
        problems.append("строки маршрута не совпадают с порядком %s (в файле: %s)"
                        % (" ".join(ORDER), " ".join(steps) or "пусто"))
    in_work = [r for r in rows if r["status"] == "в работе"]
    not_counted = []
    open_seen = None
    for r in rows:
        if r["status"] not in STATUSES:
            problems.append("шаг %s: статус «%s» не из разрешённых (не начат / в работе / сделан)"
                            % (r["step"], r["status"]))
        if r["status"] == "сделан":
            if not DATE_RE.match(r["date"]):
                problems.append("шаг %s сделан без даты ГГГГ-ММ-ДД" % r["step"])
            if not r["proof"]:
                problems.append("шаг %s сделан без доказательства" % r["step"])
            voice_done = any(x["step"] == "ПГ" and x["status"] == "сделан" for x in rows)
            ev = evidence_problems(r["step"], base, r["proof"], voice_done)
            problems.extend(ev)
            if ev:
                not_counted.append(r["step"])
        if r["status"] in ("сделан", "в работе") and open_seen is not None:
            problems.append("шаг %s «%s», а предыдущий по маршруту шаг %s ещё «%s»"
                            % (r["step"], r["status"], open_seen["step"], open_seen["status"]))
        if r["status"] != "сделан" and open_seen is None:
            open_seen = r
    if len(in_work) > 1:
        problems.append("«в работе» сразу несколько шагов: %s" % ", ".join(r["step"] for r in in_work))

    current = next((r for r in rows if r["status"] != "сделан" or r["step"] in not_counted), None)
    passport = section(text, "Паспорт")
    scale = re.search(r"Масштаб:\s*(.+)", passport)
    ws_info = []
    if scale and not scale.group(1).strip().startswith("<") and "весь сайт" in scale.group(1).lower():
        ws_problems, ws_info = whole_site(base, {r["step"]: r for r in rows})
        problems.extend(ws_problems)
    pp_problems, pp_info = sales_pages(base)
    problems.extend(pp_problems)
    domain = re.search(r"Домен:\s*(\S+)", passport)
    track = re.search(r"Чей сайт:\s*(.+)", passport)
    journal = [l.strip("- ").strip() for l in section(text, "Журнал сессий").splitlines() if l.strip().startswith("-")]
    questions = [l for l in section(text, "Открытые вопросы").splitlines() if "[ ]" in l]

    print("Проект: %s · чей сайт: %s" % (domain.group(1) if domain else "?", track.group(1).strip() if track else "?"))
    done = sum(r["status"] == "сделан" for r in rows)
    print("Сделано шагов: %d из %d" % (done, len(ORDER)))
    if current:
        if current["step"] in not_counted:
            print("ТЕКУЩИЙ ШАГ: %s · %s · НЕ ЗАСЧИТАН (в файле «сделан», но нарушения ниже). "
                  "Скажи пользователю первой строкой, верни статус «в работе» и переделай этот шаг, "
                  "дальше не иди. Не засчитаны: %s" % (current["step"], current["name"], ", ".join(not_counted)))
        else:
            print("ТЕКУЩИЙ ШАГ: %s · %s · статус «%s»" % (current["step"], current["name"], current["status"]))
    else:
        print("Все шаги сделаны. Дальше: повторы замера по плану.")
    for line in ws_info:
        print(line)
    if ws_info and len(ws_info) > 1 and all(r["status"] == "сделан" for r in rows[:8]):
        if EDITION == "full":
            print("ДАЛЬШЕ ПО СТРАНИЦАМ: следующая пачка (references/w-whole-site.md), параллельно с полным путём, если пользователь его выбрал")
        else:
            print("ДАЛЬШЕ ПО СТРАНИЦАМ: остальные страницы владелец доделывает по образцу пилота (references/w-whole-site.md, раздел 4)")
    for line in pp_info:
        print(line)
    print("Последняя сессия: %s" % (journal[-1] if journal else "журнал пуст"))
    print("Открытых вопросов: %d" % len(questions))
    # отчёт для человека собирается при каждой сверке: .md и .csv человеку не показываем
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import report_html
        index, n_rep, n_img = report_html.build_all(base)
        print("ОТЧЁТ ДЛЯ ЧЕЛОВЕКА (показывай его, не .md): %s  (%d отчётов, %d скринов)" % (index, n_rep, n_img))
        if "--open" in argv:
            report_html.open_in_browser(index)
    except Exception as e:
        problems.append("отчёт для человека не собрался (scripts/report_html.py): %s" % e)
    if problems:
        print()
        print("НАРУШЕНИЯ ФОРМАТА ИЛИ ПОРЯДКА (исправить вместе с пользователем):")
        for p in problems:
            print("  - " + p)
        return 1
    print("Формат и порядок: в порядке.")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
