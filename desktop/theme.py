#!/usr/bin/env python3
"""Тема akulka целиком: цвета и обои, акула и Кэт, клавиши, «Скопировать как путь»,
кнопка меню, «О системе», экран блокировки, меню звука и батареи, первый хаб.
install.sh [--yes] — поставить или обновить · install.sh remove — убрать добавленное."""
import hashlib, json, os, re, shutil, subprocess, sys, time

sys.dont_write_bytecode = True
import install as base
from install import HOME, PLUGINS, SHELL, KITTEN, MARK, keep, plugin, run, say, tr

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.dirname(HERE)  # корень репозитория темы
EXTRAS = os.path.join(HERE, "extras")
THEME = os.path.join(HOME, ".config/omarchy/themes/akulka")
THEME_FILES = ("colors.toml", "icons.theme", "preview.png", "preview-unlock.png", "unlock.png", "backgrounds",
               "install.sh", "desktop")  # без двух последних не работают remove и передача новому пользователю
ABOUT = os.path.join(HOME, ".config/omarchy/branding/about.txt")
ABOUT_ORIG = os.path.join(HOME, ".config/akulka/about.txt.orig")
MENU = os.path.join(HOME, ".config/omarchy/extensions/omarchy-menu.jsonc")
HOOK = os.path.join(HOME, ".config/omarchy/hooks/post-boot.d/20-akulka-about.sh")
LOGO = "akulka.logo"
LOCK = "akulka.lock"
# клоны штатных меню: (свой id, штатный id, папка штатного в plugins/panels)
PANELS = (("akulka.audio", "omarchy.audio", "audio"), ("akulka.power", "omarchy.power", "power"))
OURS, ORIG = "// akulka-about", "// akulka-orig: "


def stock():
    return os.path.join(os.environ.get("OMARCHY_PATH") or "/usr/share/omarchy", "shell")


def ours(pid):
    return os.path.exists(os.path.join(PLUGINS, pid, MARK))


def theme():
    if os.path.realpath(SOURCE) != os.path.realpath(THEME):
        mark = os.path.join(THEME, MARK)
        if os.path.exists(THEME) and not os.path.exists(mark):
            say(False, tr("тема akulka уже есть и поставлена не отсюда — файлы не меняю",
                          "the akulka theme already exists and was not installed from here, files kept"))
        else:
            os.makedirs(THEME, exist_ok=True)
            open(mark, "w").close()
            for name in THEME_FILES:
                src, dst = os.path.join(SOURCE, name), os.path.join(THEME, name)
                if os.path.isdir(src):
                    shutil.copytree(src, dst, dirs_exist_ok=True,
                                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                elif os.path.isfile(src):
                    shutil.copy2(src, dst)
    say(run("omarchy", "theme", "set", "akulka"), tr("цвета и обои темы", "theme colors and wallpaper"))


def remember_source():
    """Откуда и какую версию поставили: по этому kitten update узнаёт про свежую."""
    try:
        with open(os.path.join(HERE, "update-url"), encoding="utf-8") as f:
            url = f.read().strip()
    except OSError:
        return
    commit = ""
    if os.path.isdir(os.path.join(SOURCE, ".git")):
        r = subprocess.run(["git", "-C", SOURCE, "rev-parse", "HEAD"], capture_output=True, text=True)
        commit = r.stdout.strip()
    path = os.path.join(HOME, ".config/akulka/source.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"url": url, "commit": commit}, f)


def bar_layout():
    try:
        with open(SHELL, encoding="utf-8") as f:
            data = json.load(f)
        return data, data["bar"]["layout"]
    except (OSError, ValueError, KeyError, TypeError):
        return None, None


def swap(old, new):
    """Меняет один значок панели на другой. True, если новый теперь в панели."""
    data, layout = bar_layout()
    if not layout:
        return False
    entries = [(s, i) for s, items in layout.items() if isinstance(items, list)
               for i, e in enumerate(items) if isinstance(e, dict) and e.get("id") in (old, new)]
    if any(layout[s][i]["id"] == new for s, i in entries):
        for s, i in reversed(entries):
            if layout[s][i]["id"] == old:
                del layout[s][i]
    elif entries:
        s, i = entries[0]
        layout[s][i] = {"id": new}
    else:
        layout.setdefault("left", []).insert(0, {"id": new})
    keep(SHELL)
    shutil.copy2(SHELL, f"{SHELL}.bak.{int(time.time())}")
    with open(os.path.realpath(SHELL), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return True


def logo():
    plugin(LOGO, "extras")
    if not ours(LOGO):
        return
    os.chmod(os.path.join(PLUGINS, LOGO, "bin/akulka-about"), 0o755)
    run("omarchy-shell", "shell", "rescanPlugins")
    time.sleep(1)
    say(swap("omarchy.menu", LOGO), tr("кнопка меню с акулой", "shark menu button"))


def menu_entry():
    """Строка «О системе» для расширения меню: значок штатный, действие своё."""
    action = os.path.join(PLUGINS, LOGO, "bin/akulka-about")
    item = {"icon": "", "label": tr("О системе", "About"), "action": action}
    try:
        with open(os.path.join(os.path.dirname(stock()), "default/omarchy/omarchy-menu.jsonc"), encoding="utf-8") as f:
            found = re.search(r'^\s*"about":\s*(\{.*\}),?\s*$', f.read(), re.M)
        item["icon"] = json.loads(found.group(1)).get("icon", "")
    except (OSError, ValueError, AttributeError):
        pass
    return f'  "about": {json.dumps(item, ensure_ascii=False, separators=(",", ":"))}'


def menu(add):
    """Правит только свою строку; прежнюю «about» человека прячет и потом возвращает."""
    try:
        with open(MENU, encoding="utf-8") as f:
            lines = f.read().split("\n")
    except OSError:
        if not add:
            return True
        lines = ["{", "}", ""]
    lines = [l for l in lines if not l.endswith(OURS)]
    if not add:
        lines = [l.replace(ORIG, "", 1) if l.lstrip().startswith(ORIG) else l for l in lines]
    else:
        for i, line in enumerate(lines):
            if re.match(r'^\s*"about"\s*:', line):
                if not re.search(r"\}\s*,?\s*$", line):
                    return False  # запись в несколько строк: не трогаем
                lines[i] = ORIG + line
        start = next((i for i, l in enumerate(lines) if l.strip() == "{"), None)
        if start is None:
            return False
        more = any(l.strip().startswith('"') for l in lines[start + 1:])
        lines.insert(start + 1, menu_entry() + ("," if more else "") + f" {OURS}")
    os.makedirs(os.path.dirname(MENU), exist_ok=True)
    keep(MENU)
    with open(os.path.realpath(MENU), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return True


def about():
    if not ours(LOGO):
        return say(False, tr("«О системе» пропущено: нет своего виджета кнопки", "About skipped: no menu button widget"))
    if os.path.exists(ABOUT) and not os.path.exists(ABOUT_ORIG):
        os.makedirs(os.path.dirname(ABOUT_ORIG), exist_ok=True)
        shutil.copy2(ABOUT, ABOUT_ORIG)
    os.makedirs(os.path.dirname(ABOUT), exist_ok=True)
    shutil.copy2(os.path.join(EXTRAS, "about.txt"), ABOUT)
    os.makedirs(os.path.dirname(HOOK), exist_ok=True)
    shutil.copy2(os.path.join(EXTRAS, "about-hook.sh"), HOOK)
    os.chmod(HOOK, 0o755)
    say(menu(True), tr("«О системе» с акулой", "shark About screen"))


def same_stock(base_json, folder):
    """Копия ставится, только если штатный совпадает с тем, из которого она сделана."""
    try:
        with open(os.path.join(EXTRAS, base_json), encoding="utf-8") as f:
            wanted = json.load(f)
        for name, digest in wanted.items():
            with open(os.path.join(stock(), "plugins", folder, name), "rb") as f:
                if hashlib.sha256(f.read()).hexdigest() != digest:
                    return False
        return bool(wanted)
    except (OSError, ValueError, AttributeError):
        return False


def lock_matches():
    return same_stock("lock-base.json", "lock")


def drop_panel(pid, stock_id):
    """Вернуть штатное меню в панель и убрать копию (с резервной копией)."""
    swap(pid, stock_id)
    keep(os.path.join(PLUGINS, pid))
    shutil.rmtree(os.path.join(PLUGINS, pid))


def panels():
    """Меню звука и батареи: копии штатных с «Не беспокоить», звуками и кнопками питания."""
    for pid, stock_id, folder in PANELS:
        if os.path.exists(os.path.join(PLUGINS, pid)) and not ours(pid):
            say(False, tr(f"{pid} уже есть — не трогаю", f"{pid} already exists, left as is"))
            continue
        if not same_stock(f"{pid}-base.json", "panels/" + folder):
            if ours(pid):
                drop_panel(pid, stock_id)  # копия устарела: вернуть штатное
            say(False, tr(f"{pid} пропущен: эта версия Omarchy отличается, остаётся штатное меню",
                          f"{pid} skipped: this Omarchy version differs, the stock menu stays"))
            continue
        plugin(pid, "extras")
        run("omarchy-shell", "shell", "rescanPlugins")
        time.sleep(1)
        say(swap(stock_id, pid), tr("меню звука: «Не беспокоить» и звуки сессий", "sound menu: Do not disturb and session sounds")
            if folder == "audio" else tr("меню батареи: выйти, перезагрузить, выключить", "battery menu: log out, reboot, shut down"))


def lock_answers():
    for attempt in range(8):
        try:
            r = subprocess.run(["omarchy-shell", "lock", "status"], capture_output=True, text=True, timeout=10)
            if '"passwordPam":true' in r.stdout:
                return True
        except (OSError, subprocess.SubprocessError):
            pass
        time.sleep(1)
    return False


def lock():
    if os.path.exists(os.path.join(PLUGINS, LOCK)) and not ours(LOCK):
        return say(False, tr("экран блокировки akulka.lock уже есть — не трогаю", "akulka.lock already exists, left as is"))
    if not lock_matches():
        if ours(LOCK):
            run("omarchy", "plugin", "disable", LOCK)  # копия устарела: вернуть штатный
        return say(False, tr("экран блокировки пропущен: эта версия Omarchy отличается, остаётся штатный",
                             "lock screen skipped: this Omarchy version differs, the stock one stays"))
    plugin(LOCK, "extras")
    run("omarchy-shell", "shell", "rescanPlugins")
    if base.enable(LOCK, []) and lock_answers():
        return say(True, tr("экран блокировки с акулками (проверь: Super+Ctrl+L)", "shark lock screen (try Super+Ctrl+L)"))
    run("omarchy", "plugin", "disable", LOCK)
    say(False, tr("новый экран блокировки не отвечает — вернул штатный", "new lock screen did not respond, stock restored"))
    if not lock_answers():
        say(False, tr("выполни: omarchy restart shell и проверь блокировку", "run omarchy restart shell and check the lock"))


def first_hub():
    """Меню акулы нужен хотя бы один хаб."""
    kitten = os.path.join(KITTEN, "bin/kitten")
    try:
        r = subprocess.run([sys.executable, kitten, "json"], capture_output=True, text=True, timeout=30)
        hubs = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return say(False, tr("хаб: создай позже в меню Кэт", "hub: create one later from the Cat menu"))
    if hubs["hubs"]:
        for h in hubs["hubs"]:
            try:
                base.update_hub(h["path"])
            except (OSError, ImportError, SyntaxError) as e:
                say(False, tr("хаб не обновлён: ", "hub not updated: ") + f"{h['path']}: {e}")
        os.makedirs(os.path.join(hubs["active"], ".kit"), exist_ok=True)
        open(os.path.join(hubs["active"], ".kit", "external-notify"), "w").close()
        return say(True, tr("хаб уже есть: ", "hub already there: ") + hubs["active"])
    target = os.path.join(HOME, "AkulkaHub")
    if os.path.exists(target) and os.listdir(target):
        return say(False, tr("~/AkulkaHub занята — создай хаб в меню Кэт", "~/AkulkaHub is not empty, create a hub from Cat"))
    base.kitten_run("new", target)


def boot():
    """Экран загрузки меняется с правами администратора, поэтому всегда отдельным вопросом."""
    command = "omarchy plymouth set by theme akulka"
    if sys.stdin.isatty() and ask(tr("Поставить и экран загрузки? Спросит пароль администратора. [y/N] ",
                                     "Set the boot screen too? It asks for the admin password. [y/N] ")):
        if subprocess.call(command.split()) == 0:
            return say(True, tr("экран загрузки", "boot screen"))
        return say(False, command)
    print(tr("  Экран загрузки при желании: ", "  Boot screen, if you want it: ") + command)


def greeter():
    """Экран входа с выбором пользователя: тоже с правами администратора, вопрос задаёт сама команда."""
    command = os.path.join(KITTEN, "bin/kitten")
    if sys.stdin.isatty():
        base.kitten_run_tty("greeter", "install")
    else:
        print(tr("  Экран входа с выбором пользователя: ", "  Login screen with a user picker: ") + command + " greeter install")


def ask(question):
    try:
        return input(question).strip().lower() in ("y", "yes", "д", "да")
    except (EOFError, KeyboardInterrupt):
        return False


def install(yes):
    if not shutil.which("omarchy") or not shutil.which("omarchy-shell"):
        sys.exit("✖ " + tr("тема рассчитана на Omarchy", "this theme needs Omarchy"))
    print(tr("""Тема akulka целиком:
  • цвета и обои
  • акула и Кэт в панели, команда ~/kitten, хуки сессий
  • сочетания Super+Alt+H и Super+Alt+C, «Скопировать как путь»
  • кнопка меню с акулой и «О системе»
  • экран блокировки (заменяет штатный)
  • меню звука с «Не беспокоить» и звуками, меню батареи с кнопками выхода, перезагрузки и выключения
  • первый хаб ~/AkulkaHub, если хабов нет (добавит команду akulkahub и скиллы в ~/.claude)
  • экран входа с выбором пользователя (отдельный вопрос, нужен пароль администратора)
Прежние файлы копируются в ~/.local/state/akulka-kit/bak/. Убрать: install.sh remove.""",
             """The whole akulka theme:
  • colors and wallpaper
  • shark and Cat in the bar, the ~/kitten command, session hooks
  • Super+Alt+H and Super+Alt+C shortcuts, Copy as Path
  • shark menu button and About screen
  • lock screen (replaces the stock one)
  • sound menu with Do not disturb and sounds, battery menu with log out, reboot and shut down
  • a first hub in ~/AkulkaHub if there is none (adds the akulkahub command and skills to ~/.claude)
  • a login screen with a user picker (asked separately, needs the admin password)
Previous files are copied to ~/.local/state/akulka-kit/bak/. Undo: install.sh remove."""))
    if not yes and not ask(tr("Продолжить? [y/N] ", "Continue? [y/N] ")):
        sys.exit(tr("Ничего не изменено.", "Nothing was changed."))
    theme()
    base.install(True, None, listing=False)
    logo()
    about()
    lock()
    panels()
    first_hub()
    boot()
    greeter()
    remember_source()
    print(tr("Тема установлена. Если что-то не появилось: omarchy restart shell",
             "Theme installed. If something is missing: omarchy restart shell"))


def remove():
    for pid, stock_id, _ in PANELS:
        if ours(pid):
            drop_panel(pid, stock_id)
            say(True, tr("штатное меню ", "stock menu ") + stock_id)
    if ours(LOCK):
        run("omarchy", "plugin", "disable", LOCK)  # Omarchy возвращает штатный экран
        if not lock_answers():
            sys.exit("✖ " + tr("штатный экран блокировки не отвечает, ничего не удаляю: omarchy restart shell",
                               "the stock lock screen does not respond, nothing removed: omarchy restart shell"))
        keep(os.path.join(PLUGINS, LOCK))
        shutil.rmtree(os.path.join(PLUGINS, LOCK))
        say(True, tr("штатный экран блокировки", "stock lock screen"))
    if ours(LOGO):
        swap(LOGO, "omarchy.menu")
        menu(False)
        if os.path.exists(HOOK):
            os.remove(HOOK)
        if os.path.exists(ABOUT_ORIG):
            shutil.move(ABOUT_ORIG, ABOUT)
        keep(os.path.join(PLUGINS, LOGO))
        shutil.rmtree(os.path.join(PLUGINS, LOGO))
        say(True, tr("штатные кнопка меню и «О системе»", "stock menu button and About"))
    if os.path.exists("/etc/sddm.conf.d/zz-akulka-theme.conf"):
        if sys.stdin.isatty():
            base.kitten_run_tty("greeter", "remove")  # пока команда kitten ещё на месте
        else:
            print(tr("  Экран входа: sudo rm ", "  Login screen: sudo rm ") + "/etc/sddm.conf.d/zz-akulka-theme.conf")
    base.remove()
    print(tr("Цвета меняются отдельно: omarchy theme set <имя>", "Change colors with: omarchy theme set <name>"))


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    args = [a for a in sys.argv[1:] if a != "--yes"]
    if not args:
        install("--yes" in sys.argv)
    elif args == ["remove"]:
        remove()
    else:
        print(__doc__)
        sys.exit(1)
