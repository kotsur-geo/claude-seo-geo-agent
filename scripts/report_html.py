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
        return '<span class="st-ok">сделан</span>'
    if low == "в работе":
        return '<span class="st-wip">в работе</span>'
    if low == "не начат":
        return '<span class="st-no">не начат</span>'
    return inline(c)


def table_html(rows):
    if not rows:
        return ""
    head, body = rows[0], rows[1:]
    out = ['<div class="tbl"><table><thead><tr>']
    out += ["<th>%s</th>" % inline(c) for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join("<td>%s</td>" % status_cell(c) for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def md_to_html(text):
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
            out.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2)), lvl))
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
    return table_html(rows) if rows else "<p>Файл пустой.</p>"


def page(title, body, back=None):
    nav = '<a class="back" href="%s">← Весь отчёт</a>' % back if back else ""
    return ("<!doctype html><html lang=\"ru\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%s</title><style>%s</style></head><body><div class=\"wrap\">%s%s</div></body></html>"
            % (esc(title), CSS, nav, body))


def read(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def render_file(path, back=None):
    """Один файл → рядом .html. Возвращает путь к html."""
    name = os.path.basename(path)
    title = TITLES.get(name, name)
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
    index = os.path.join(base, INDEX_NAME)
    files, images = collect(base)
    proj_txt = read(os.path.join(base, "seo-geo-project.md")) if os.path.isfile(os.path.join(base, "seo-geo-project.md")) else ""
    dom = re.search(r"Домен:\s*(\S+)", proj_txt)
    domain = dom.group(1).strip("<>") if dom else os.path.basename(base)
    cards = []
    for p in files:
        out = render_file(p, back=index)
        name = os.path.basename(p)
        rel = os.path.relpath(out, base).replace("\\", "/")
        cards.append('<a href="%s"><b>%s</b><span>%s</span></a>'
                     % (html.escape(rel), esc(TITLES.get(name, name)), esc(os.path.relpath(p, base).replace("\\", "/"))))
    # статус шагов прямо на главной странице отчёта
    status = ""
    m = re.search(r"##\s*Статус шагов\s*\n(.*?)(?=\n##\s|\Z)", proj_txt, re.S)
    if m:
        status = "<h2>Где мы сейчас</h2>" + md_to_html(m.group(1))
    gal = ""
    if images:
        figs = "".join('<figure><a href="%s"><img src="%s" loading="lazy" alt="%s"></a><figcaption>%s</figcaption></figure>'
                       % ((html.escape(os.path.relpath(p, base).replace("\\", "/")),) * 2
                          + (esc(os.path.basename(p)), esc(os.path.relpath(p, base).replace("\\", "/"))))
                       for p in images)
        gal = "<h2>Скрины замеров (%d)</h2><div class=\"gal\">%s</div>" % (len(images), figs)
    body = ("<h1>SEO/GEO: %s</h1><p class=\"sub\">Собрано %s. Нажмите на любой раздел, чтобы открыть.</p>"
            "%s<h2>Все отчёты</h2><div class=\"toc\">%s</div>%s"
            % (esc(domain), time.strftime("%d.%m.%Y %H:%M"), status, "".join(cards), gal))
    with open(index, "w", encoding="utf-8") as f:
        f.write(page("SEO/GEO отчёт · %s" % domain, body))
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
        out = render_file(target)
        print("Готово: %s" % out)
    if "--open" in argv:
        open_in_browser(out)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
