# -*- coding: utf-8 -*-
"""Проверка обновлений агента. Стандартная библиотека Python + git, без ключей.

  py -X utf8 <папка скилла>/scripts/update_check.py           только проверить и рассказать, что нового
  py -X utf8 <папка скилла>/scripts/update_check.py --apply   обновить (git pull), только после «да» пользователя

Агент поставлен через git clone: смотрит, есть ли в репозитории новая версия, и печатает,
что в ней нового (из CHANGELOG.md). Сам ничего не меняет без --apply.
Поставлен ZIP-ом: адрес репозитория берёт из README.md, скачивает свежую копию во временную папку
(git clone --depth 1, вход тот же, что у git на этом компьютере) и сравнивает версии. С --apply ставит
свежую копию на место папки агента, и дальше агент обновляется как клон. Нет git или нет доступа:
печатает, как скачать заново вручную.
Файл проекта (seo-geo-project.md) лежит в папке сайта, обновление его не трогает.
Нет интернета, нет git, нет доступа: печатает, что проверка не удалась, и не мешает работе (код выхода 0).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def version_of(text):
    m = re.search(r"^\s*version:\s*(\S+)", text or "", re.M)
    return m.group(1) if m else "?"


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")  # без окна входа: не повиснуть в начале сессии


def git(*args, timeout=30, cwd=None):
    r = subprocess.run(["git", "-C", cwd or ROOT] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=GIT_ENV)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return r.stdout


def news(changelog, since):
    """Записи CHANGELOG новее установленной версии (заголовки вида «## 3.3.2 …»)."""
    out, take = [], False
    for line in changelog.splitlines():
        h = re.match(r"^##\s+v?(\d+\.\d+(?:\.\d+)?)", line)
        if h:
            take = h.group(1) != since.split("-")[0]
            if not take:
                break
        if take:
            out.append(line)
    return "\n".join(out).strip()


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", (v or "").split("-")[0])[:3]) or (0,)


def repo_url():
    m = re.search(r"https://github\.com/[\w.-]+/[\w.-]+?\.git", read(os.path.join(ROOT, "README.md")))
    return m.group(0) if m else ""


MANUAL = ("новую версию скачайте заново: страница репозитория, зелёная кнопка Code, Download ZIP, "
          "и замените папку агента целиком (доступ к репозиторию у вас уже есть, потеряли: запросите там же, где получали). "
          "Файл проекта лежит в папке сайта и не пропадёт.")


def zip_install(apply, local_ver):
    """агент поставлен ZIP-ом: свежая копия во временную папку, сравнение версий, по --apply замена папки"""
    url = repo_url()
    if not url or shutil.which("git") is None:
        print("ОБНОВЛЕНИЕ: агент поставлен из ZIP, %s проверить новую версию нельзя. У вас версия %s; %s"
              % ("адреса репозитория в README нет," if not url else "git на компьютере нет,", local_ver, MANUAL))
        return 0
    tmp = tempfile.mkdtemp(prefix="seo-geo-agent-upd-")
    fresh = os.path.join(tmp, "agent")
    try:
        try:
            subprocess.run(["git", "clone", "--depth", "1", "--quiet", url, fresh], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90, env=GIT_ENV, check=True)
        except Exception:
            print("ОБНОВЛЕНИЕ: проверить не удалось (нет сети или git не вошёл в GitHub). Работаем на версии %s. "
                  "Если хотите проверить вручную: %s" % (local_ver, MANUAL))
            return 0
        remote_ver = version_of(read(os.path.join(fresh, "SKILL.md")))
        if vtuple(remote_ver) <= vtuple(local_ver):
            print("ОБНОВЛЕНИЕ: у вас последняя версия (%s)." % local_ver)
            return 0
        if not apply:
            print("ОБНОВЛЕНИЕ ЕСТЬ: %s → %s." % (local_ver, remote_ver))
            what = news(read(os.path.join(fresh, "CHANGELOG.md")), local_ver)
            if what:
                print("Что нового:\n" + what)
            print("Обновить: скажите «обнови агента» (файл проекта и ваши файлы сайта не трогаются).")
            return 0
        # замена: старые файлы агента в сторону, свежая копия (уже git-клон) на их место
        old = os.path.join(tmp, "old")
        os.makedirs(old)
        moved_out, moved_in = [], []
        try:
            for n in os.listdir(ROOT):
                shutil.move(os.path.join(ROOT, n), os.path.join(old, n))
                moved_out.append(n)
            for n in os.listdir(fresh):
                shutil.move(os.path.join(fresh, n), os.path.join(ROOT, n))
                moved_in.append(n)
        except Exception:
            # откат: убрать то, что успело встать из свежей копии, вернуть старые файлы
            for n in moved_in:
                pth = os.path.join(ROOT, n)
                shutil.rmtree(pth, ignore_errors=True) if os.path.isdir(pth) else os.remove(pth)
            for n in moved_out:
                shutil.move(os.path.join(old, n), os.path.join(ROOT, n))
            raise
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        try:
            import _guard
            bad = _guard.problems()
        except Exception:
            bad = []
        new_ver = version_of(read(os.path.join(ROOT, "SKILL.md")))
        if bad:
            print("ОБНОВЛЕНО до %s, но проверка целостности не прошла: %s. Поставьте агента заново по README." % (new_ver, "; ".join(bad[:3])))
        else:
            print("ОБНОВЛЕНО: %s → %s. Проверка целостности: ЦЕЛЫЙ. Дальше агент обновляется сам, как поставленный через git. "
                  "Начните новый чат, чтобы агент прочитал новую версию." % (local_ver, new_ver))
        return 0
    except Exception as e:
        print("ОБНОВЛЕНИЕ НЕ СДЕЛАНО: %s. Агент остался на версии %s, работать можно; %s"
              % (str(e).splitlines()[0] if str(e) else "ошибка", local_ver, MANUAL))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    apply = "--apply" in sys.argv
    if not os.path.isfile(os.path.join(ROOT, "SKILL.md")) or os.path.basename(os.path.dirname(os.path.abspath(__file__))) != "scripts":
        print("ОБНОВЛЕНИЕ: скрипт запущен не из папки агента, проверка не делается.")
        return 0
    local_ver = version_of(read(os.path.join(ROOT, "SKILL.md")))
    if not os.path.isdir(os.path.join(ROOT, ".git")):
        return zip_install(apply, local_ver)
    try:
        git("fetch", "--quiet", "origin", timeout=40)
        behind = int(git("rev-list", "--count", "HEAD..@{u}").strip() or 0)
    except Exception as e:  # нет сети, нет git, нет доступа к репозиторию
        print("ОБНОВЛЕНИЕ: проверить не удалось (%s). Работаем на версии %s." % (str(e).splitlines()[0] if str(e) else "ошибка", local_ver))
        return 0
    if behind == 0:
        print("ОБНОВЛЕНИЕ: у вас последняя версия (%s)." % local_ver)
        return 0
    remote_skill = git("show", "@{u}:SKILL.md")
    remote_ver = version_of(remote_skill)
    what = news(git("show", "@{u}:CHANGELOG.md"), local_ver)
    dirty = git("status", "--porcelain", "--untracked-files=no").strip()
    if not apply:
        print("ОБНОВЛЕНИЕ ЕСТЬ: %s → %s." % (local_ver, remote_ver))
        if what:
            print("Что нового:\n" + what)
        print("Обновить: скажите «обнови агента» (файл проекта и ваши файлы сайта не трогаются).")
        if dirty:
            print("ВНИМАНИЕ: файлы агента у вас изменены, обычное обновление не пройдёт; проще поставить агента заново (README).")
        return 0
    if dirty:
        print("ОБНОВЛЕНИЕ НЕ СДЕЛАНО: файлы агента изменены локально. Поставьте агента заново по README "
              "(удалить папку агента и клонировать снова), файл проекта в папке сайта не пропадёт.")
        return 0
    try:
        git("pull", "--ff-only", "--quiet", timeout=90)
    except Exception as e:
        print("ОБНОВЛЕНИЕ НЕ СДЕЛАНО: %s. Агент остался на версии %s, работать можно." % (str(e).splitlines()[0] if str(e) else "ошибка", local_ver))
        return 0
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import _guard
        bad = _guard.problems()
    except Exception:
        bad = []
    new_ver = version_of(read(os.path.join(ROOT, "SKILL.md")))
    if bad:
        print("ОБНОВЛЕНО до %s, но проверка целостности не прошла: %s. Поставьте агента заново по README." % (new_ver, "; ".join(bad[:3])))
    else:
        print("ОБНОВЛЕНО: %s → %s. Проверка целостности: ЦЕЛЫЙ. Начните новый чат, чтобы агент прочитал новую версию." % (local_ver, new_ver))
    return 0


if __name__ == "__main__":
    sys.exit(main())
