"""Оформление для другого пользователя этого компьютера: тема, виджеты и (новому) личные настройки стола.
Файлы кладутся от имени самого пользователя (sudo -u), а ставится всё при его первом входе.
Ключи, токены, настройки Claude и git, браузер и проекты не переносятся."""
import os, shutil, subprocess, sys, tarfile, tempfile

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
# Только эти личные настройки: язык, раскладка и клавиатура, вид окон, экраны, клавиши, меню.
PREFS = (".config/omarchy/language", ".config/hypr/input.lua", ".config/hypr/looknfeel.lua",
         ".config/hypr/monitors.lua", ".config/hypr/bindings.lua", ".config/omarchy/extensions/omarchy-menu.jsonc")
HOOK = ".config/omarchy/hooks/post-boot.d/10-akulka-setup.sh"
PACKAGE = ".local/share/akulka-setup/theme"
SCRIPT = """#!/bin/bash
# Разовая установка оформления при первом входе. После успеха удаляет себя.
dir="$HOME/.local/share/akulka-setup"
self="$HOME/.config/omarchy/hooks/post-boot.d/10-akulka-setup.sh"
[[ -f $dir/theme/install.sh ]] || exit 0
(
  # ждём, пока Omarchy закончит свою настройку и поднимется панель
  for _ in {1..90}; do
    omarchy-done check first-run-user && omarchy-shell lock status >/dev/null 2>&1 && break
    sleep 2
  done
  notify-send "Оформление akulka" "Настраиваю стол, подожди пару минут и не выходи из системы." || true
  if sh "$dir/theme/install.sh" --yes </dev/null >"$dir/setup.log" 2>&1; then
    rm -f "$self"
    omarchy restart shell >>"$dir/setup.log" 2>&1
    notify-send "Оформление akulka" "Готово. Если чего-то не видно, выйди и войди снова." || true
  else
    notify-send -u critical "Оформление akulka" "Не получилось, повторю при следующем входе. Журнал: $dir/setup.log" || true
  fi
) >/dev/null 2>&1 &
"""


def package(folder):
    """Свежий пакет темы в folder или уже скачанный. Путь или None."""
    builder = os.path.join(HERE, "scripts/package.py")
    if os.path.isfile(builder) and os.path.isdir(os.path.join(HOME, "kit")):
        out = os.path.join(folder, "built")
        if subprocess.call([sys.executable, "-B", builder, out]) == 0:
            return out
    for path in (".config/omarchy/themes/akulka", "omarchy-akulka-theme"):
        found = os.path.join(HOME, path)
        if os.path.isfile(os.path.join(found, "install.sh")):
            return found
    return None


def stage(root, source, home, prefs):
    """Собирает в root то, что должно оказаться в домашней папке home."""
    shutil.copytree(source, os.path.join(root, PACKAGE), ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
    if prefs:
        for rel in PREFS:
            try:
                with open(os.path.join(HOME, rel), encoding="utf-8") as f:
                    text = f.read()
            except (OSError, UnicodeError):
                continue
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
                f.write(text.replace(HOME + "/", home + "/"))  # пути ведут в папку нового пользователя
    hook = os.path.join(root, HOOK)
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    with open(hook, "w", encoding="utf-8") as f:
        f.write(SCRIPT)
    os.chmod(hook, 0o755)


def pack(root, archive):
    def clean(info):
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        return info
    with tarfile.open(archive, "w") as tar:
        for name in sorted(os.listdir(root)):
            tar.add(os.path.join(root, name), arcname=name, filter=clean)


def transfer(tr, name, home, prefs):
    """Переносит оформление пользователю name. True, если получилось."""
    print(tr("Готовлю оформление…", "Preparing the desktop setup…"))
    with tempfile.TemporaryDirectory() as tmp:
        source = package(tmp)
        if not source:
            print("✖ " + tr("не нашёл пакет темы", "theme package not found"))
            return False
        root = os.path.join(tmp, "home")
        stage(root, source, home, prefs)
        archive = os.path.join(tmp, "home.tar")
        pack(root, archive)
        with open(archive, "rb") as f:
            code = subprocess.call(["sudo", "-u", name, "-H", "tar", "-C", home, "--no-overwrite-dir", "-xf", "-"], stdin=f)
    if code:
        print("✖ " + tr("оформление не перенеслось", "the setup was not copied"))
        return False
    print("✔ " + tr(f"Оформление передано «{name}» и установится само при следующем входе.",
                    f"The setup was handed to \"{name}\" and installs itself at their next login."))
    return True
