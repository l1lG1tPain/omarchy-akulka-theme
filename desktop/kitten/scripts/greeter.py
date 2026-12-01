"""Экран входа с выбором пользователя: отдельная тема SDDM, штатную не меняет.
Всё с правами администратора идёт через sudo в терминале: пароль вводит только человек."""
import os, shutil, subprocess, tempfile

HOME = os.path.expanduser("~")
SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "sddm")
AKULKA = os.path.join(HOME, ".config/omarchy/themes/akulka")
LOGO = os.path.join(AKULKA, "unlock.png")
THEME = "/usr/share/sddm/themes/akulka"
CONF = "/etc/sddm.conf.d/zz-akulka-theme.conf"  # читается после штатных
MAIN_CONF = "/etc/sddm.conf"
FILES = ("Main.qml", "metadata.desktop", "shark-tile.png", "logo.png", "background.jpg")
# Пути передаются аргументами ($1…). Настройка пишется последней: без неё действует штатный экран.
# Заодно убираются остатки прежнего разового входа.
INSTALL = f"""set -e
install -d -m755 {THEME}
for f in {' '.join(FILES)}; do
  if [ -f "$1/$f" ]; then install -m644 "$1/$f" {THEME}/"$f"; fi
done
printf '[Theme]\\nCurrent=akulka\\n' > {CONF}
chmod 644 {CONF}
systemctl disable akulka-next-user.service 2>/dev/null || true
rm -f /etc/sddm.conf.d/zz-akulka-next-user.conf /etc/systemd/system/akulka-next-user.service
systemctl daemon-reload
"""
REMOVE = f"rm -f {CONF} && rm -rf {THEME}"


def installed():
    return os.path.isfile(CONF) and os.path.isfile(os.path.join(THEME, "Main.qml"))


def current():
    """Установленный экран совпадает с исходным."""
    try:
        with open(os.path.join(SOURCE, "Main.qml"), "rb") as a, open(os.path.join(THEME, "Main.qml"), "rb") as b:
            return installed() and a.read() == b.read()
    except OSError:
        return False


def stage(folder):
    for name in FILES:
        src = LOGO if name == "logo.png" else os.path.join(SOURCE, name)
        if name != "background.jpg" and os.path.isfile(src):
            shutil.copy2(src, os.path.join(folder, name))
    blur(os.path.join(folder, "background.jpg"))


def blur(target):
    """Размытые обои темы. Без обоев или ImageMagick фон остаётся однотонным."""
    folder = os.path.join(AKULKA, "backgrounds")
    try:
        pictures = [n for n in sorted(os.listdir(folder)) if n.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
        # уменьшить, размыть и растянуть обратно: быстро и мягко
        subprocess.run(["magick", os.path.join(folder, pictures[0]), "-resize", "480x270^", "-gravity", "center",
                        "-extent", "480x270", "-blur", "0x6", "-resize", "1920x1080", "-fill", "#17161b",
                        "-colorize", "30%", "-quality", "92", target], check=True, timeout=60)
    except (OSError, IndexError, subprocess.SubprocessError):
        pass


def yes(ask, question):
    try:
        return ask(question).strip().lower() in ("y", "yes", "д", "да")
    except (EOFError, KeyboardInterrupt):
        return False


def test(tr):
    """Окно с экраном входа поверх обычного рабочего стола. Ничего не меняет и никуда не входит."""
    exe = shutil.which("sddm-greeter-qt6")
    if not exe:
        print("✖ " + tr("нет sddm-greeter-qt6", "sddm-greeter-qt6 is missing"))
        return 1
    print(tr("Открываю пробное окно. Закрыть: Super+W.", "Opening a preview window. Close it with Super+W."))
    with tempfile.TemporaryDirectory() as tmp:
        stage(tmp)
        return subprocess.call([exe, "--test-mode", "--theme", tmp])


def install(tr, ask=input):
    if not shutil.which("sddm"):
        print("✖ " + tr("здесь нет SDDM", "SDDM is not installed here"))
        return 1
    try:
        with open(MAIN_CONF, encoding="utf-8", errors="replace") as f:
            if any(line.strip().startswith("Current=") for line in f):
                print("✖ " + tr(f"тема экрана входа задана в {MAIN_CONF}, не меняю",
                                f"the login theme is set in {MAIN_CONF}, leaving it alone"))
                return 1
    except OSError:
        pass
    print(tr(f"""Поставлю экран входа с выбором пользователя:
  • файлы темы в {THEME}
  • настройка {CONF}
  • уберу остатки прежнего разового входа
Откат: kitten greeter remove. Если экран входа сломается: Ctrl+Alt+F3, войди и выполни
  sudo rm {CONF} && sudo reboot""",
             f"""This installs a login screen with a user picker:
  • theme files in {THEME}
  • the setting {CONF}
  • removes leftovers of the old one-time login
Undo: kitten greeter remove. If the login screen breaks: Ctrl+Alt+F3, log in and run
  sudo rm {CONF} && sudo reboot"""))
    if not yes(ask, tr("Продолжить? Спросит пароль администратора. [y/N] ",
                       "Continue? sudo asks for your password. [y/N] ")):
        print(tr("Ничего не изменено.", "Nothing was changed."))
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        stage(tmp)
        if subprocess.call(["sudo", "sh", "-c", INSTALL, "sh", tmp]) or not installed():
            print("✖ " + tr("не поставилось", "not installed"))
            return 1
    print("✔ " + tr("Готово. Новый экран появится после выхода из системы.",
                    "Done. The new screen appears after you log out."))
    return 0


def remove(tr, ask=input):
    if not os.path.exists(CONF) and not os.path.exists(THEME):
        print(tr("Экран входа штатный.", "The login screen is the stock one."))
        return 0
    if not yes(ask, tr("Вернуть штатный экран входа? [y/N] ", "Restore the stock login screen? [y/N] ")):
        return 1
    if subprocess.call(["sudo", "sh", "-c", REMOVE]):
        print("✖ " + tr("не получилось", "failed"))
        return 1
    print("✔ " + tr("Штатный экран входа вернётся после выхода из системы.",
                    "The stock login screen returns after you log out."))
    return 0
