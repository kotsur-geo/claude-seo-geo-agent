# -*- coding: utf-8 -*-
"""Где можно лежать ключам агента. Одно правило для gsc_api.py, bing_submit.py и project_status.py.

Ключ годится только из папки keys/ внутри папки проекта (там, где seo-geo-project.md).
Его создаёт пользователь по шагам агента в этом проекте: новый служебный аккаунт Google,
новый API-ключ Bing. Ключи, найденные на компьютере (.claude/keys, Документы, другие проекты),
агент не берёт, даже если они того же человека: пользователь такого пути не повторит.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import json
import os
import re

PROJECT_FILE = "seo-geo-project.md"
SA_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.iam\.gserviceaccount\.com", re.I)
KEY_PATH = re.compile(r"""--key(?:-file)?\s+["']?([^"'\s]+(?:\s[^"'\s-][^"'\s]*)*?\.(?:json|txt))""", re.I)
RAW_SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\"private_key\"\s*:|\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.")
FOREIGN_PLACES = re.compile(r"\.claude[\\/]+keys|seo-geo-keys", re.I)


def project_of(path):
    """Папка проекта, если путь лежит в <проект>/keys/. Иначе None."""
    p = os.path.abspath(path)
    keys = os.path.dirname(p)
    if os.path.basename(keys).lower() != "keys":
        return None
    proj = os.path.dirname(keys)
    return proj if os.path.isfile(os.path.join(proj, PROJECT_FILE)) else None


def check_key(path):
    """Пустая строка, если ключ на своём месте, иначе текст отказа."""
    if not os.path.isfile(path):
        return "Файла ключа нет: %s" % path
    if project_of(path):
        return ""
    return ("Ключ не из папки проекта: %s\n"
            "Агент работает только с ключами, которые пользователь создал по шагам в этом проекте "
            "и положил в <папка проекта>/keys/ (рядом с %s). Чужие и старые ключи с компьютера не берём, "
            "даже если они есть. Веди пользователя по шагам: references/gsc-data.md (путь 2) для Google, "
            "references/b6-publish.md («Автоотправка») для Bing." % (path, PROJECT_FILE))


def own_sa_emails(base):
    """Почты служебных аккаунтов из ключей в <проект>/keys/. Сам ключ наружу не выводим."""
    out = set()
    kd = os.path.join(base, "keys")
    if os.path.isdir(kd):
        for n in os.listdir(kd):
            if n.lower().endswith(".json"):
                try:
                    with open(os.path.join(kd, n), encoding="utf-8-sig") as f:
                        e = json.load(f).get("client_email", "")
                    if e:
                        out.add(e.lower())
                except (OSError, ValueError):
                    pass
    return out


def project_problems(base, texts):
    """Следы чужих ключей в тексте проекта: путь к ключу не из keys/, почта служебного аккаунта,
    которого нет среди ключей проекта, старые места хранения ключей."""
    out = []
    own = own_sa_emails(base)
    keys_dir = os.path.normcase(os.path.abspath(os.path.join(base, "keys")))
    for name, txt in texts:
        for m in KEY_PATH.finditer(txt):
            raw = m.group(1).strip()
            if raw.startswith("<"):
                continue
            p = raw if os.path.isabs(raw) else os.path.join(base, raw)
            if os.path.normcase(os.path.dirname(os.path.abspath(p))) != keys_dir:
                out.append("%s: ключ «%s» не из папки проекта keys/: чужой ключ, агент его не берёт" % (name, raw))
        for e in set(x.lower() for x in SA_EMAIL.findall(txt)):
            if e not in own:
                out.append("%s: служебный аккаунт %s не создан в этом проекте (нет его ключа в keys/)" % (name, e))
        if RAW_SECRET.search(txt):
            out.append("%s: в тексте сам секрет (закрытый ключ или токен). Убери, в проекте только путь к файлу в keys/" % name)
        m = FOREIGN_PLACES.search(txt)
        if m:
            out.append("%s: «%s»: ключ из другого проекта или старого места на компьютере" % (name, m.group(0)))
    return out
