"""Свежее оформление из открытого репозитория темы. Вход в GitHub и ключи не нужны."""
import json, os, pwd, subprocess, tempfile, time

import users

HOME = os.path.expanduser("~")
MARK = os.path.join(HOME, "kitten/.installed-by-hub")
SOURCE = os.path.join(HOME, ".config/akulka/source.json")  # пишет установщик темы
THEME = os.path.join(HOME, ".config/omarchy/themes/akulka")
LOG = "/tmp/omarchy-update.log"  # общий для всех пользователей: чужой файл не даёт обновить систему
CACHE = os.path.join(HOME, ".cache/akulka/update.json")  # последняя проверка
DAY = 24 * 3600
ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}  # открытому репозиторию пароль не нужен


def source():
    """Откуда обновляться. None там, где Кэт поставлена не из пакета темы (у автора)."""
    if not os.path.isfile(MARK):
        return None
    try:
        with open(SOURCE, encoding="utf-8") as f:
            data = json.load(f)
        return data if data["url"].startswith("https://") else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def latest(url):
    """Последняя опубликованная версия или пустая строка, если узнать не вышло."""
    try:
        r = subprocess.run(["git", "ls-remote", "--", url, "HEAD"], capture_output=True, text=True, timeout=20, env=ENV)
    except (OSError, subprocess.SubprocessError):
        return ""
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else ""


def available(now=None):
    """Есть ли свежая версия. В сеть ходит не чаще раза в день; после неудачи пробует снова."""
    have = source()
    if not have or not have.get("commit"):
        return False  # ставили не из git: сравнивать не с чем
    now = time.time() if now is None else now
    try:
        with open(CACHE, encoding="utf-8") as f:
            seen = json.load(f)
        if seen["have"] == have["commit"] and 0 <= now - seen["checked"] < DAY:
            return seen["latest"] != have["commit"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    new = latest(have["url"])
    if not new:
        return False
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        tmp = f"{CACHE}.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"checked": now, "have": have["commit"], "latest": new}, f)
        os.replace(tmp, CACHE)
    except OSError:
        pass
    return new != have["commit"]


def system(tr):
    """Обновление Omarchy и пакетов; убирает журнал, оставшийся от другого пользователя."""
    if not users.admin(pwd.getpwuid(os.getuid()).pw_name):
        print("✖ " + tr("пакеты системы обновляет только администратор",
                        "only an administrator updates the system packages"))
        return 1
    try:
        foreign = os.lstat(LOG).st_uid != os.getuid()
    except OSError:
        foreign = False
    if foreign:
        print(tr("Мешает журнал обновления другого пользователя. Уберу его: sudo спросит твой пароль.",
                 "Another user's update log is in the way. Removing it: sudo asks for your password."))
        if users.sudo("rm", "-f", "--", LOG):
            print("✖ " + tr("не получилось убрать, обновление не запущено", "could not remove it, update not started"))
            return 1
    return subprocess.call(["omarchy-update"])


def run(tr, ask=input):
    """Спрашивает и ставит свежую версию. Возвращает код выхода."""
    have = source()
    if not have:
        print(tr("Здесь обновление из пакета не нужно: Кэт поставлена не из него.",
                 "No package updates here: Cat was not installed from the package."))
        return 0
    new = latest(have["url"])
    if not new:
        print("▲ " + tr("не смог узнать про обновления, проверь интернет", "could not check for updates, check the network"))
        return 1
    if new == have.get("commit"):
        print("✔ " + tr("Кэт и тема свежие.", "Cat and the theme are up to date."))
        return 0
    if not users.confirm(ask, tr("Есть свежее оформление. Поставить сейчас? Включится тема akulka. [y/N] ",
                                 "A newer setup is available. Install it now? The akulka theme gets selected. [y/N] ")):
        print(tr("Ничего не изменено.", "Nothing was changed."))
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        folder = os.path.join(tmp, "theme")
        if subprocess.call(["git", "clone", "--quiet", "--depth", "1", "--", have["url"], folder], env=ENV):
            print("✖ " + tr("не скачалось", "download failed"))
            return 1
        # тема, поставленная командой omarchy theme install, обновляется своим git
        if os.path.isdir(os.path.join(THEME, ".git")) and \
                subprocess.call(["git", "-C", THEME, "pull", "--quiet", "--ff-only"], env=ENV):
            print("▲ " + tr("цвета и обои не обновились", "colors and wallpaper were not updated"))
        if subprocess.call(["sh", os.path.join(folder, "install.sh"), "--yes"], stdin=subprocess.DEVNULL):
            print("✖ " + tr("не установилось", "installation failed"))
            return 1
    subprocess.call(["omarchy", "restart", "shell"])
    print("✔ " + tr("Обновлено. Строки ▲ выше, если есть, — это замечания.", "Updated. Any ▲ lines above are warnings."))
    return 0
