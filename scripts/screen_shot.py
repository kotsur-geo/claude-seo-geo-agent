# -*- coding: utf-8 -*-
"""
screen_shot.py: снимок экрана в файл (для замеров в ИИ: доказательство ответа со ссылками).

Агент задаёт вопрос в своём браузере (встроенный браузер Claude или Chrome), ждёт ответ,
прокручивает к источникам и снимает экран этим скриптом. Окно браузера должно быть видно
на экране (не свёрнуто).

Запуск:
    py -X utf8 screen_shot.py "<папка проекта>/zamer/screens/2026-11-21_chatgpt_q1.png"
    python3 screen_shot.py ".../zamer/screens/2026-11-21_perplexity_q3.png"

Способы по очереди: Pillow (если стоит), Windows PowerShell, macOS screencapture,
Linux gnome-screenshot / import. Ничего не отправляет в интернет.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import _guard; _guard.check()  # целостность версии агента
import os
import shutil
import subprocess
import sys

PS = r"""
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Left, $b.Top, 0, 0, $bmp.Size)
$bmp.Save($env:SHOT_OUT, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
"""


def shot(out):
    try:
        from PIL import ImageGrab  # noqa
        ImageGrab.grab(all_screens=True).save(out)
        return "Pillow"
    except Exception:
        pass
    if sys.platform.startswith("win"):
        env = dict(os.environ, SHOT_OUT=out)
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS],
                       env=env, check=False, capture_output=True)
        if os.path.isfile(out):
            return "PowerShell"
    elif sys.platform == "darwin":
        subprocess.run(["screencapture", "-x", out], check=False)
        if os.path.isfile(out):
            return "screencapture"
    else:
        for cmd in (["gnome-screenshot", "-f", out], ["import", "-window", "root", out]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, check=False)
                if os.path.isfile(out):
                    return cmd[0]
    return None


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    out = os.path.abspath(argv[1])
    if not out.lower().endswith(".png"):
        out += ".png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.isfile(out):
        os.remove(out)
    how = shot(out)
    if not how:
        print("Снимок не получился. Попроси пользователя сделать скрин сам (Win+Shift+S / Cmd+Shift+4) и сохранить в %s" % out)
        return 1
    print("Скрин сохранён (%s): %s  %d КБ" % (how, out, os.path.getsize(out) // 1024))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
