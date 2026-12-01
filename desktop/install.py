#!/usr/bin/env python3
"""Виджеты акулы и Кэт для панели Omarchy.
widgets [install] [--yes] — поставить или обновить · widgets remove — убрать · widgets status
widgets auto — то, что делает setup: ставит без вопроса, если виджетов ещё нет и их не убирали.
Чужие файлы не затирает: прежние копии уходят в ~/.local/state/akulka-kit/bak/."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(HERE)
HOME = os.path.expanduser("~")
PLUGINS = os.path.join(HOME, ".config/omarchy/plugins")
SHELL = os.path.join(HOME, ".config/omarchy/shell.json")
KITTEN = os.path.join(HOME, "kitten")
SETTINGS = os.path.join(HOME, ".claude/settings.json")
BACKUP = os.path.join(HOME, ".local/state/akulka-kit/bak", str(int(time.time())))
MARK = ".installed-by-hub"
COMMAND = os.path.join(HOME, ".local/bin/kitten")
IDS = ("akulka.kit", "akulka.kitten")
EXTENSION = os.path.join(HOME, ".local/share/nautilus-python/extensions/copy_path.py")
REMOVED = os.path.join(HOME, ".config/akulka/widgets-removed")
EXTENSION_SUM = os.path.join(HOME, ".config/akulka/copy_path.sha256")  # какую версию ставили мы
# Движок хаба: только это обновляется. Проекты, правила, настройки и память хозяина не трогаются.
ENGINE = ("bin", "scripts", "kit", "prompts", "mcp", "projects/_template",
          ".claude/agents", ".claude/output-styles", ".claude/skills", "desktop")
HOOK_FILE = os.path.join(PLUGINS, "akulka.kit/bin/akulka_sessions.py")
EVENTS = {"SessionStart": "", "UserPromptSubmit": "", "PreToolUse": "AskUserQuestion|ExitPlanMode",
          "PostToolUse": "", "Notification": "", "Stop": "", "SessionEnd": ""}


def russian():
    try:
        with open(os.path.join(HOME, ".config/omarchy/language"), encoding="utf-8") as f:
            return f.read().strip().startswith("ru")
    except OSError:
        return os.environ.get("LANG", "").startswith("ru")


def tr(ru, en):
    return ru if russian() else en


def say(ok, text):
    print(f"  {'✔' if ok else '▲'} {text}")


def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def short(path):
    return path.replace(HOME, "~", 1)


def keep(path):
    """Копия файла или папки перед заменой. Копии лежат вне папки плагинов."""
    if not os.path.exists(path):
        return
    dst = os.path.join(BACKUP, os.path.relpath(path, HOME))
    if os.path.exists(dst):
        return  # в этом запуске копия уже есть: не затираем оригинал изменённым
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isdir(path):
        shutil.copytree(path, dst)
    else:
        shutil.copy2(path, dst)


def replace_dir(src, dst):
    keep(dst)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def plugin(pid, source="plugins"):
    src, dst = os.path.join(HERE, source, pid), os.path.join(PLUGINS, pid)
    if os.path.exists(dst) and not os.path.exists(os.path.join(dst, MARK)):
        return say(False, tr(f"{short(dst)} уже есть и поставлен не отсюда — не трогаю",
                             f"{short(dst)} already exists and was not installed from here, left as is"))
    replace_dir(src, dst)
    open(os.path.join(dst, MARK), "w").close()
    say(True, tr("виджет ", "widget ") + pid)


def link_command():
    """Чтобы работало просто kitten. Чужую команду с тем же именем не заменяет."""
    target = os.path.join(KITTEN, "bin/kitten")
    if os.path.realpath(COMMAND) == os.path.realpath(target):
        return say(True, tr("команда kitten", "the kitten command"))
    if os.path.lexists(COMMAND):
        return say(False, tr(f"{short(COMMAND)} уже есть — не трогаю, запускай {short(target)}",
                             f"{short(COMMAND)} already exists, left as is; run {short(target)}"))
    os.makedirs(os.path.dirname(COMMAND), exist_ok=True)
    os.symlink(target, COMMAND)
    say(True, tr("команда kitten", "the kitten command"))


def kitten():
    """Команда kitten, инструкции и чистый шаблон для новых хабов."""
    fresh = not os.path.exists(KITTEN)
    if not fresh and not os.path.exists(os.path.join(KITTEN, MARK)):
        ok = os.path.isfile(os.path.join(KITTEN, "bin/kitten"))
        say(ok, tr("~/kitten уже есть и поставлен не отсюда — не трогаю",
                   "~/kitten already exists and was not installed from here, left as is"))
        if ok:
            link_command()
        return ok
    os.makedirs(KITTEN, exist_ok=True)
    open(os.path.join(KITTEN, MARK), "w").close()
    for name in ("bin", "scripts", "guide", "sddm"):
        replace_dir(os.path.join(HERE, "kitten", name), os.path.join(KITTEN, name))
    os.chmod(os.path.join(KITTEN, "bin/kitten"), 0o755)
    # правила, описание и журнал принадлежат человеку: создаём только если их нет
    for name in ("CLAUDE.md", "system.md", "log.md", ".gitignore"):
        if not os.path.exists(os.path.join(KITTEN, name)):
            shutil.copy2(os.path.join(HERE, "kitten", name), os.path.join(KITTEN, name))
    template = os.path.join(KITTEN, "template")
    shutil.rmtree(template, ignore_errors=True)
    with zipfile.ZipFile(os.path.join(HERE, "seed.zip")) as z:
        for info in z.infolist():
            target = z.extract(info, template)
            if info.external_attr >> 16 & 0o111:
                os.chmod(target, 0o755)
    shutil.copytree(HERE, os.path.join(template, "desktop"), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    link_command()
    return True


def own_extension():
    try:
        with open(EXTENSION, "rb") as a, open(os.path.join(HERE, "files", "copy_path.py"), "rb") as b:
            return a.read() == b.read()
    except OSError:
        return False


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def remember_extension():
    os.makedirs(os.path.dirname(EXTENSION_SUM), exist_ok=True)
    with open(EXTENSION_SUM, "w", encoding="utf-8") as f:
        f.write(digest(EXTENSION) + "\n")


def update_hub(hub):
    """Обновляет движок хаба, созданного из шаблона. Заменяемые файлы копируются в BACKUP."""
    hub = os.path.realpath(hub)
    if not os.path.isfile(os.path.join(hub, "desktop/install.py")):
        return  # не из шаблона: свой хаб человека не трогаем
    with tempfile.TemporaryDirectory() as tmp:
        fresh = os.path.join(tmp, "hub")
        shutil.copytree(os.path.join(KITTEN, "template"), fresh)
        if os.path.exists(os.path.join(hub, ".cathub")):
            sys.path.insert(0, os.path.join(KITTEN, "scripts"))
            from catify import catify
            catify(fresh)
        changed = 0
        for top in ENGINE:
            for folder, _, files in os.walk(os.path.join(fresh, top)):
                for name in files:
                    src = os.path.join(folder, name)
                    rel = os.path.relpath(src, fresh)
                    dst = os.path.join(hub, rel)
                    # ссылки, ведущие из хаба наружу, не перезаписываем
                    if not os.path.realpath(dst).startswith(hub + os.sep):
                        continue
                    if os.path.isfile(dst):
                        if digest(src) == digest(dst):
                            continue
                        old = os.path.join(BACKUP, "hubs", os.path.basename(hub), rel)
                        os.makedirs(os.path.dirname(old), exist_ok=True)
                        shutil.copy2(dst, old)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    changed += 1
    say(True, tr(f"хаб {short(hub)}: обновлено файлов {changed}", f"hub {short(hub)}: files updated {changed}"))


def extension():
    """«Скопировать как путь» в файловом менеджере. Нужны nautilus-python и wl-clipboard из Omarchy."""
    if own_extension():
        remember_extension()
        return say(True, tr("«Скопировать как путь» уже есть", "Copy as Path is already there"))
    try:
        with open(EXTENSION_SUM, encoding="utf-8") as f:
            outdated = f.read().strip() == digest(EXTENSION)  # наша прежняя версия, не правленная
    except OSError:
        outdated = False
    if os.path.exists(EXTENSION) and not outdated:
        return say(False, tr(f"{short(EXTENSION)} уже есть и отличается — не трогаю",
                             f"{short(EXTENSION)} exists and differs, left as is"))
    os.makedirs(os.path.dirname(EXTENSION), exist_ok=True)
    shutil.copy2(os.path.join(HERE, "files", "copy_path.py"), EXTENSION)
    remember_extension()
    say(True, tr("«Скопировать как путь» в файловом менеджере (после перезапуска Files)",
                 "Copy as Path in the file manager (after Files restarts)"))
    if shutil.which("pacman") and not run("pacman", "-Q", "nautilus-python"):
        say(False, tr("для этого пункта установи: omarchy pkg add nautilus-python",
                      "this menu item needs: omarchy pkg add nautilus-python"))


def settings():
    """(настройки, ошибка). Нечитаемый файл не перезаписываем."""
    if not os.path.exists(SETTINGS):
        return {}, False
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("hooks", {}), dict):
            return data, False
    except (OSError, ValueError):
        pass
    return None, True


def write_settings(data):
    keep(SETTINGS)
    if os.path.exists(SETTINGS):
        shutil.copy2(SETTINGS, f"{SETTINGS}.bak.{int(time.time())}")
    target = os.path.realpath(SETTINGS)  # ссылку из dotfiles не заменяем файлом
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    if os.path.exists(target):
        shutil.copymode(target, target + ".tmp")
    os.replace(target + ".tmp", target)


def hooks():
    data, broken = settings()
    if broken:
        return say(False, tr("~/.claude/settings.json не читается — хуки сессий не добавлены",
                             "~/.claude/settings.json is unreadable, session hooks not added"))
    table = data.setdefault("hooks", {})
    command = f'python3 "{HOOK_FILE}" hook'
    added = 0
    for event, matcher in EVENTS.items():
        groups = table.setdefault(event, [])
        if "akulka_sessions.py" in json.dumps(groups):
            continue
        group = {"hooks": [{"type": "command", "command": command, "timeout": 5}]}
        if matcher:
            group["matcher"] = matcher
        groups.append(group)
        added += 1
    if added:
        write_settings(data)
    say(True, tr("хуки сессий (действуют только внутри хабов)", "session hooks (active inside hubs only)"))


def unhook():
    data, broken = settings()
    if broken or not data.get("hooks"):
        return
    changed = False
    for event, groups in list(data["hooks"].items()):
        left = []
        for group in groups:
            own = [h for h in group.get("hooks", []) if HOOK_FILE not in h.get("command", "")]
            if len(own) != len(group.get("hooks", [])):
                changed = True
                if not own:
                    continue
                group = {**group, "hooks": own}
            left.append(group)
        if left:
            data["hooks"][event] = left
        else:
            del data["hooks"][event]
    if changed:
        write_settings(data)
        say(True, tr("хуки сессий убраны", "session hooks removed"))


def placed(pid):
    try:
        with open(SHELL, encoding="utf-8") as f:
            return f'"{pid}"' in json.dumps(json.load(f).get("bar", {}))
    except (OSError, ValueError, AttributeError):
        return False


def enable(pid, place):
    """Оболочка замечает новый виджет не мгновенно, поэтому несколько попыток."""
    for attempt in range(5):
        if run("omarchy", "plugin", "enable", pid, *place):
            return True
        time.sleep(1)
    return False


def kitten_run(*args):
    """Команда kitten с выводом на экран."""
    try:
        subprocess.run([sys.executable, os.path.join(KITTEN, "bin/kitten"), *args], timeout=60)
    except (OSError, subprocess.SubprocessError):
        say(False, "kitten " + " ".join(args))


def kitten_run_tty(*args):
    """То же без ограничения по времени: человек отвечает на вопрос и вводит пароль."""
    try:
        subprocess.run([sys.executable, os.path.join(KITTEN, "bin/kitten"), *args])
    except (OSError, KeyboardInterrupt):
        say(False, "kitten " + " ".join(args))


def auto():
    """Первый запуск без вопросов. Обновление и повторная установка — только командой."""
    if not shutil.which("omarchy") or not shutil.which("omarchy-shell") or os.path.exists(REMOVED):
        return
    if all(os.path.isdir(os.path.join(PLUGINS, pid)) for pid in IDS) and os.path.isfile(os.path.join(KITTEN, "bin/kitten")):
        return
    install(True)


def install(yes, hub=HUB, listing=True):
    if not shutil.which("omarchy") or not shutil.which("omarchy-shell"):
        sys.exit("✖ " + tr("виджеты работают только в Omarchy", "widgets work on Omarchy only"))
    if listing:
        print(tr("""Будет сделано:
  • два виджета в панели: акула и Кэт (~/.config/omarchy/plugins/)
  • папка ~/kitten с командой kitten и инструкциями
  • хуки сессий в ~/.claude/settings.json, чтобы акула видела, чем заняты агенты
  • свободные сочетания Super+Alt+H и Super+Alt+C в настройках Hyprland
  • пункт «Скопировать как путь» в файловом менеджере
Прежние файлы копируются в ~/.local/state/akulka-kit/bak/. Убрать: widgets remove.""",
             """This will add:
  • two bar widgets, the shark and Cat (~/.config/omarchy/plugins/)
  • the ~/kitten folder with the kitten command and guides
  • session hooks in ~/.claude/settings.json so the shark can see what agents are doing
  • free shortcuts Super+Alt+H and Super+Alt+C in the Hyprland config
  • a Copy as Path item in the file manager
Previous files are copied to ~/.local/state/akulka-kit/bak/. Undo: widgets remove."""))
    if not yes:
        try:
            answer = input(tr("Продолжить? [y/N] ", "Continue? [y/N] ")).strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes", "д", "да"):
            sys.exit(tr("Ничего не изменено.", "Nothing was changed."))
    if not kitten():
        sys.exit("✖ " + tr("без команды kitten виджеты не заработают", "widgets need the kitten command"))
    os.makedirs(PLUGINS, exist_ok=True)
    for pid in IDS:
        plugin(pid)
    if hub:
        run(os.path.join(KITTEN, "bin/kitten"), "add", hub)
    if os.path.isfile(HOOK_FILE):  # без виджета акулы ни хуки, ни отключение уведомлений не нужны
        if hub:
            os.makedirs(os.path.join(hub, ".kit"), exist_ok=True)
            open(os.path.join(hub, ".kit", "external-notify"), "w").close()  # уведомляет акула в панели
        hooks()
    keep(SHELL)
    run("omarchy-shell", "shell", "rescanPlugins")
    time.sleep(1)
    for pid, place in (("akulka.kit", ["--section", "left"]), ("akulka.kitten", ["--after", "akulka.kit"])):
        if placed(pid):
            say(True, tr(f"{pid} уже в панели", f"{pid} is already in the bar"))
        elif os.path.exists(os.path.join(PLUGINS, pid, MARK)) and enable(pid, place):
            say(True, tr(f"{pid} добавлен в панель", f"{pid} added to the bar"))
        else:
            say(False, tr(f"не включился: omarchy plugin enable {pid}", f"not enabled: omarchy plugin enable {pid}"))
    if os.path.exists(REMOVED):
        os.remove(REMOVED)
    extension()
    kitten_run("keys")
    ui = os.path.join(HOME, ".config/akulka/ui.json")
    if not os.path.exists(ui):
        os.makedirs(os.path.dirname(ui), exist_ok=True)
        with open(ui, "w", encoding="utf-8") as f:
            f.write("{}")
    print(tr("Готово. Если виджетов не видно: omarchy restart shell",
             "Done. If the widgets do not show up: omarchy restart shell"))


def hub_paths():
    """Все подключённые хабы и тот, из которого запущено удаление."""
    paths = {HUB}
    try:
        r = subprocess.run([sys.executable, os.path.join(KITTEN, "bin/kitten"), "json"],
                           capture_output=True, text=True, timeout=30)
        paths.update(h["path"] for h in json.loads(r.stdout)["hubs"])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass
    return paths


def remove():
    os.makedirs(os.path.dirname(REMOVED), exist_ok=True)
    open(REMOVED, "w").close()  # чтобы setup не поставил виджеты снова
    if all(os.path.exists(os.path.join(PLUGINS, pid, MARK)) for pid in IDS):
        kitten_run("keys", "remove")
    target = os.path.join(KITTEN, "bin/kitten")
    if os.path.islink(COMMAND) and os.readlink(COMMAND) == target and os.path.exists(os.path.join(KITTEN, MARK)):
        os.remove(COMMAND)
        say(True, tr("команда kitten убрана", "the kitten command was removed"))
    for pid in IDS:
        dst = os.path.join(PLUGINS, pid)
        if not os.path.exists(os.path.join(dst, MARK)):
            if os.path.exists(dst):
                say(False, tr(f"{pid} поставлен не отсюда — не трогаю", f"{pid} was not installed from here, left as is"))
            continue
        run("omarchy", "plugin", "disable", pid)
        if pid == "akulka.kit":
            unhook()
        keep(dst)
        shutil.rmtree(dst)
        say(True, tr(f"{pid} убран", f"{pid} removed"))
    if own_extension() and not os.path.exists(os.path.join(PLUGINS, "akulka.kitten")):
        os.remove(EXTENSION)
        say(True, tr("«Скопировать как путь» убрано", "Copy as Path removed"))
    if not os.path.exists(HOOK_FILE):  # акулы в панели нет: хабы снова уведомляют сами
        for path in hub_paths():
            marker = os.path.join(path, ".kit", "external-notify")
            if os.path.exists(marker):
                os.remove(marker)
    run("omarchy-shell", "shell", "rescanPlugins")
    print(tr("Папка ~/kitten и список хабов оставлены.", "~/kitten and the hub list were kept."))


def status():
    for pid in IDS:
        say(os.path.isdir(os.path.join(PLUGINS, pid)), pid)
    say(os.path.isfile(os.path.join(KITTEN, "bin/kitten")), "~/kitten/bin/kitten")


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)  # вывод не перемешивается с выводом kitten
    args = [a for a in sys.argv[1:] if a != "--yes"]
    cmd = args[0] if args else "install"
    if cmd == "install":
        install("--yes" in sys.argv)
    elif cmd == "auto":
        auto()
    elif cmd == "remove":
        remove()
    elif cmd == "status":
        status()
    else:
        print(__doc__)
        sys.exit(1)
