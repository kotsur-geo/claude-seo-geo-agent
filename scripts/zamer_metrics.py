# -*- coding: utf-8 -*-
"""
zamer_metrics.py: подсчёт ручного замера (П3 / П6) из таблицы zamer-table.csv.

Считает по каждому прогону («до», «после», «повтор-3»...):
  - доля упоминаний = «Упомянут = да» / (да + нет); «нет ответа» не входит
  - доля цитат      = «Процитирован = да» / строки с ответом
  - то же по движкам и по типам вопросов
  - лидеры «кто вместо нас» и источники-лидеры (домены из «Источники в ответе»)
  - «было / стало» между первым и последним прогоном

Запуск:
    py zamer_metrics.py zamer/zamer-table.csv
    py zamer_metrics.py zamer/zamer-table.csv --out zamer/zamer-metrics-result.csv
Только стандартная библиотека. CSV с разделителем «;» или «,», UTF-8 (с BOM или без).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import collections
import csv
import io
import re
import sys
import urllib.parse

YES = {"да", "yes", "ja", "так", "1", "+", "y", "true"}
NO = {"нет", "no", "nein", "ні", "0", "-", "n", "false"}
NOANS = {"нет ответа", "no answer", "н/о", "нет ai-обзора", "keine antwort", "немає відповіді"}


def norm(v):
    return " ".join((v or "").strip().lower().split())


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        data = f.read()
    delim = ";" if data.split("\n", 1)[0].count(";") >= data.split("\n", 1)[0].count(",") else ","
    return list(csv.DictReader(io.StringIO(data), delimiter=delim))


def share(a, b):
    return "н/д" if b == 0 else "%d%%" % round(100.0 * a / b)


def domain(u):
    u = u.strip().strip(",;")
    if not u:
        return ""
    if not u.startswith("http"):
        u = "https://" + u
    host = urllib.parse.urlsplit(u).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def stats(rows):
    s = {"ans": 0, "men": 0, "cit": 0, "noans": 0, "empty": 0}
    for r in rows:
        m = norm(r.get("Упомянут"))
        if m in NOANS:
            s["noans"] += 1
            continue
        if m not in YES and m not in NO:
            s["empty"] += 1
            continue
        s["ans"] += 1
        s["men"] += m in YES
        s["cit"] += norm(r.get("Процитирован")) in YES
    return s


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1] if i + 1 < len(argv) else None
        args = [a for a in args if a != out]
    rows = read_rows(args[0])
    runs = []
    for r in rows:
        k = (r.get("Прогон") or "").strip()
        if k and k not in runs:
            runs.append(k)
    by_run = {k: [r for r in rows if (r.get("Прогон") or "").strip() == k] for k in runs}
    result = [["Раздел", "Показатель", "Срез"] + runs]

    def line(section, name, slice_, values):
        result.append([section, name, slice_] + values)

    print("Файл: %s · прогонов: %d (%s)" % (args[0], len(runs), ", ".join(runs)))
    for k in runs:
        s = stats(by_run[k])
        dates = sorted(set((r.get("Дата") or "").strip() for r in by_run[k]) - {""})
        print()
        print("=== Прогон «%s» · даты: %s" % (k, ", ".join(dates) or "не указаны"))
        print("строк: %d · с ответом: %d · нет ответа: %d · не заполнено: %d"
              % (len(by_run[k]), s["ans"], s["noans"], s["empty"]))
        print("доля упоминаний: %s (%d из %d) · доля цитат: %s (%d из %d)"
              % (share(s["men"], s["ans"]), s["men"], s["ans"], share(s["cit"], s["ans"]), s["cit"], s["ans"]))
        if s["empty"]:
            print("ВНИМАНИЕ: %d строк без отметки «Упомянут». Прогон не закончен или таблица не заполнена."
                  % s["empty"])
        for col, title in (("Движок", "по движкам"), ("Тип вопроса", "по типам вопросов")):
            print("  %s:" % title)
            groups = collections.OrderedDict()
            for r in by_run[k]:
                groups.setdefault((r.get(col) or "?").strip(), []).append(r)
            for g, rs in groups.items():
                gs = stats(rs)
                print("    %-20s упоминания %-5s цитаты %-5s (ответов %d)"
                      % (g, share(gs["men"], gs["ans"]), share(gs["cit"], gs["ans"]), gs["ans"]))
        lead = collections.Counter()
        src = collections.Counter()
        for r in by_run[k]:
            for name in re.split(r"[,;\n]", r.get("Кто вместо нас") or ""):
                n = " ".join(name.split())
                if n and norm(n) not in ("-", "нет", "никого"):
                    lead[n] += 1
            for u in re.split(r"\s+", r.get("Источники в ответе") or ""):
                d = domain(u)
                if d:
                    src[d] += 1
        print("  лидеры вместо нас: " + (", ".join("%s (%d)" % x for x in lead.most_common(7)) or "нет данных"))
        print("  источники-лидеры: " + (", ".join("%s (%d)" % x for x in src.most_common(7)) or "нет данных"))

    # сводная таблица по всем прогонам
    engines = []
    types = []
    for r in rows:
        e, t = (r.get("Движок") or "").strip(), (r.get("Тип вопроса") or "").strip()
        if e and e not in engines:
            engines.append(e)
        if t and t not in types:
            types.append(t)
    for sl in ["все движки"] + engines:
        vals_m, vals_c, vals_a = [], [], []
        for k in runs:
            rs = by_run[k] if sl == "все движки" else [r for r in by_run[k] if (r.get("Движок") or "").strip() == sl]
            s = stats(rs)
            vals_a.append(str(s["ans"]))
            vals_m.append(share(s["men"], s["ans"]))
            vals_c.append(share(s["cit"], s["ans"]))
        line("Замер", "Ответов получено", sl, vals_a)
        line("Замер", "Доля упоминаний", sl, vals_m)
        line("Замер", "Доля цитат", sl, vals_c)
    for t in types:
        line("По типу вопроса", "Доля упоминаний", t,
             [share(stats([r for r in by_run[k] if (r.get("Тип вопроса") or "").strip() == t])["men"],
                    stats([r for r in by_run[k] if (r.get("Тип вопроса") or "").strip() == t])["ans"])
              for k in runs])

    if len(runs) >= 2:
        a, b = runs[0], runs[-1]
        sa, sb = stats(by_run[a]), stats(by_run[b])
        print()
        print("=== Было / стало: «%s» → «%s»" % (a, b))
        print("доля упоминаний: %s → %s" % (share(sa["men"], sa["ans"]), share(sb["men"], sb["ans"])))
        print("доля цитат:      %s → %s" % (share(sa["cit"], sa["ans"]), share(sb["cit"], sb["ans"])))
        qa = {(r.get("№"), (r.get("Движок") or "").strip()): norm(r.get("Упомянут")) for r in by_run[a]}
        changed = [(r.get("№"), (r.get("Движок") or "").strip(), qa.get((r.get("№"), (r.get("Движок") or "").strip())),
                    norm(r.get("Упомянут"))) for r in by_run[b]]
        changed = [c for c in changed if c[2] is not None and c[2] != c[3]]
        print("изменилось по вопросам: %d" % len(changed))
        for q, e, x, y in changed[:30]:
            print("    вопрос %s, %s: %s → %s" % (q, e, x or "пусто", y or "пусто"))
        print("Выводы не громче данных: один прогон это оценка, ответы ИИ плавают.")

    if out:
        with open(out, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter=";").writerows(result)
        print("\nСводка записана: %s" % out)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
