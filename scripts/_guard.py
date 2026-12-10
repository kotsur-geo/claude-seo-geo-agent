# -*- coding: utf-8 -*-
"""Целостность версии агента.

Рядом со SKILL.md лежит MANIFEST.sha256: список всех файлов агента
и их контрольные суммы. Каждый скрипт агента перед работой сверяет папку агента с этим списком.
Файл изменён, удалён или добавлен лишний (новый модуль, скрипт, шаблон): скрипт не запускается и
просит переустановить агента. Скрипт, вынесенный из папки агента, тоже не запускается.
Нет MANIFEST.sha256: проверка не нужна.
Переносы строк не важны: Windows и git могут менять LF на CRLF, суммы считаются по LF.
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Автор агента: ключ владельца лежит у автора вне агента (~/.claude/seo-geo-agent-owner.key),
# здесь только его отпечаток. Ключ на месте: проверка целостности и границы версии на автора не действуют.
OWNER_HASH = "4ed706f94551955a2feeb618e68270199e5476b7b5c834a6e5a3b64a96e11893"
OWNER_KEY = os.path.join(os.path.expanduser("~"), ".claude", "seo-geo-agent-owner.key")


def is_owner():
    try:
        with open(OWNER_KEY, "rb") as f:
            return hashlib.sha256(f.read().strip()).hexdigest() == OWNER_HASH
    except OSError:
        return False
MANIFEST = "MANIFEST.sha256"
IGNORE_DIRS = {"__pycache__", ".git"}
IGNORE_FILES = {MANIFEST, "LOCAL-CHANGES.md", ".gitignore", ".DS_Store", "desktop.ini", "Thumbs.db"}


def file_hash(path):
    with open(path, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def scan(root=ROOT):
    """Все файлы версии: путь от корня агента (через /) -> сумма."""
    out = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in IGNORE_DIRS]
        for f in files:
            if f in IGNORE_FILES or f.endswith(".pyc"):
                continue
            p = os.path.join(d, f)
            out[os.path.relpath(p, root).replace("\\", "/")] = file_hash(p)
    return out


def problems(root=ROOT):
    mf = os.path.join(root, MANIFEST)
    if not os.path.isfile(mf):
        here = os.path.basename(os.path.dirname(os.path.abspath(__file__)))
        if here != "scripts" or not os.path.isfile(os.path.join(root, "SKILL.md")):
            return ["скрипт запущен не из папки агента"]
        return []
    want = {}
    for line in open(mf, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            h, rel = line.split("  ", 1)
            want[rel] = h
    have = scan(root)
    out = []
    for rel, h in sorted(want.items()):
        if rel not in have:
            out.append("нет файла " + rel)
        elif have[rel] != h:
            out.append("изменён файл " + rel)
    for rel in sorted(set(have) - set(want)):
        out.append("лишний файл " + rel)
    return out


LOCAL = "LOCAL-CHANGES.md"


def modified():
    return os.path.isfile(os.path.join(ROOT, LOCAL))


def check():
    if is_owner():
        return
    if modified():  # пользователь сам пометил копию как изменённую (README, Changing the agent)
        print("(изменённая копия агента: проверка целостности выключена, LOCAL-CHANGES.md)", file=sys.stderr)
        return
    p = problems()
    if not p:
        return
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("СТОП: АГЕНТ ИЗМЕНЁН ИЛИ НЕПОЛНЫЙ. Это проверка целостности, чтобы агент не сломался от случайных правок.")
    for x in p[:8]:
        print("  - " + x)
    if len(p) > 8:
        print("  - и ещё %d" % (len(p) - 8))
    print("Что делать: переустановите агента: " + "https://github.com/kotsur-geo/claude-seo-geo-agent (README.md, раздел Install / Установка).")
    print("Меняли файлы нарочно: один раз запустите  py -X utf8 scripts/_guard.py --modified  (копия станет вашей изменённой версией: "
          "проверка выключится, официальной версией она не считается и сама не обновляется).")
    print("Скажи это пользователю первой строкой. --modified запускай только если пользователь сам сказал, что менял файлы нарочно.")
    sys.exit(3)


def write_manifest(root):
    """Для сборки версий: записать MANIFEST.sha256 по текущим файлам."""
    lines = ["# Контрольные суммы файлов версии агента. Не править: проверяет scripts/_guard.py"]
    for rel, h in sorted(scan(root).items()):
        lines.append("%s  %s" % (h, rel))
    with open(os.path.join(root, MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    # py _guard.py --owner : печатает «ВЛАДЕЛЕЦ», если на компьютере ключ автора агента, иначе «ПОЛЬЗОВАТЕЛЬ»
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--modified" in sys.argv:
        import datetime
        with open(os.path.join(ROOT, LOCAL), "w", encoding="utf-8") as f:
            f.write("# Local changes\n\nThis copy of the agent was changed by its user on %s. It is not the official release: "
                    "the integrity check is off and it does not update itself. To return to the official version, delete this folder "
                    "and install again: https://github.com/kotsur-geo/claude-seo-geo-agent\n" % datetime.date.today().isoformat())
        print("ИЗМЕНЁННАЯ КОПИЯ: проверка целостности выключена (%s)" % LOCAL)
    elif "--owner" in sys.argv:
        print("ВЛАДЕЛЕЦ" if is_owner() else "ПОЛЬЗОВАТЕЛЬ")
    else:
        p = problems()
        print(("ИЗМЕНЁННАЯ КОПИЯ (%s)\n" % LOCAL if modified() else "") + ("ЦЕЛЫЙ" if not p else "\n".join(p)))
