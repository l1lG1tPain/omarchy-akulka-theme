"""Пользователи системы: создание, удаление и смена через выход на экран входа.
Всё с правами администратора идёт через sudo в терминале: пароль вводит только человек."""
import glob, grp, os, pwd, re, subprocess, tempfile, time

import greeter
import newuser

NAME = re.compile(r"^[a-z][a-z0-9_-]{0,30}$")
SDDM = "/etc/sddm.conf.d/*.conf"
BACKUPS = os.path.expanduser("~/user-backups")


def people():
    """Обычные пользователи: uid 1000–59999 с рабочей оболочкой."""
    me = os.getuid()
    return [{"name": u.pw_name, "full": u.pw_gecos.split(",")[0], "current": u.pw_uid == me}
            for u in pwd.getpwall()
            if 1000 <= u.pw_uid < 60000 and NAME.match(u.pw_name)
            and not u.pw_shell.endswith(("nologin", "false"))]


def autologin():
    """Кого экран входа пускает без пароля (последняя настройка побеждает)."""
    found = ""
    for path in [*sorted(glob.glob(SDDM)), "/etc/sddm.conf"]:
        section = ""
        try:
            lines = open(path, encoding="utf-8").read().splitlines()
        except (OSError, UnicodeError):
            continue
        for line in map(str.strip, lines):
            if line.startswith("["):
                section = line
            elif section == "[Autologin]" and line.split("=")[0].strip() == "User":
                found = line.partition("=")[2].strip()
    return found


def admin(name):
    try:
        wheel = grp.getgrnam("wheel")
    except KeyError:
        return False
    return name in wheel.gr_mem or pwd.getpwnam(name).pw_gid == wheel.gr_gid


def protected(person):
    """Почему этого пользователя нельзя удалить из Кэт: (по-русски, по-английски) или None."""
    if person["current"]:
        return "это ты сейчас", "that is you"
    if person["name"] == autologin():
        return "под ним компьютер входит при включении", "the computer logs in as them at startup"
    if admin(person["name"]):
        return "это администратор", "this is an administrator"
    return None


def state():
    everyone = people()
    # кнопку «удалить» видит только администратор: остальным sudo всё равно откажет
    boss = any(p["current"] and admin(p["name"]) for p in everyone)
    return {"users": [{**p, "admin": admin(p["name"]), "removable": boss and not protected(p)} for p in everyone],
            "greeter": greeter.installed()}


def busy(uid):
    """Есть ли у пользователя запущенные программы."""
    for entry in os.scandir("/proc"):
        if entry.name.isdigit():
            try:
                if entry.stat().st_uid == uid:
                    return True
            except OSError:
                pass
    return False


def backup(name):
    """Архив домашней папки, читать его может только тот, кто удаляет. Путь или None."""
    os.makedirs(BACKUPS, mode=0o700, exist_ok=True)
    path = os.path.join(BACKUPS, f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.tar.gz")
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        code = subprocess.call(["sudo", "tar", "-C", "/home", "-czf", "-", "--", name], stdout=out)
    if code:
        os.remove(path)
        return None
    return path


def sudo(*args):
    return subprocess.call(["sudo", *args])


def confirm(ask, question):
    try:
        return ask(question).strip().lower() in ("y", "yes", "д", "да")
    except (EOFError, KeyboardInterrupt):
        return False


def hint(tr):
    print(tr("Подсказки: kitten guide trouble", "Help: kitten guide trouble"))


def add(tr, ask=input):
    """Новый обычный пользователь без прав администратора. Возвращает код выхода."""
    print(tr("Новый пользователь системы без прав администратора. Получит твоё оформление и настройки клавиатуры.\n"
             "Имя — латинские маленькие буквы, цифры, - и _; начинается с буквы.",
             "A new system user without administrator rights. Gets your desktop look and keyboard settings.\n"
             "Name: lowercase Latin letters, digits, - and _, starting with a letter."))
    try:
        name = ask(tr("Имя: ", "Name: ")).strip()
    except (EOFError, KeyboardInterrupt):
        name = ""
    if not NAME.match(name):
        print("✖ " + tr("такое имя не подходит", "this name will not work"))
        hint(tr)
        return 1
    try:
        pwd.getpwnam(name)
        print("✖ " + tr("такой пользователь уже есть", "this user already exists"))
        hint(tr)
        return 1
    except KeyError:
        pass
    if not confirm(ask, tr(f"Создать «{name}»? Дальше sudo спросит твой пароль, затем задашь пароль новому. [y/N] ",
                           f"Create \"{name}\"? sudo asks for your password, then you set the new one. [y/N] ")):
        print(tr("Ничего не изменено.", "Nothing was changed."))
        return 1
    if sudo("useradd", "--create-home", "--shell", "/bin/bash", "--", name):
        print("✖ " + tr("пользователь не создан", "the user was not created"))
        hint(tr)
        return 1
    print(tr(f"Придумайте пароль для «{name}» (на экране не виден):",
             f"Choose a password for \"{name}\" (it stays hidden):"))
    if sudo("passwd", "--", name):
        print("▲ " + tr(f"пользователь создан, но без пароля. Задай позже: sudo passwd {name}",
                        f"the user exists but has no password. Set it later: sudo passwd {name}"))
        hint(tr)
        return 1
    if not newuser.transfer(tr, name, pwd.getpwnam(name).pw_dir, prefs=True):
        print("▲ " + tr(f"пользователь создан без оформления. Повторить: kitten user setup {name}",
                        f"the user exists without the setup. Retry: kitten user setup {name}"))
        hint(tr)
        return 1
    print("✔ " + tr("Готово. Войти под ним: Кэт → «Пользователи» → «войти» или kitten user switch",
                    "Done. To log in as them: Cat → Users → log in, or kitten user switch"))
    return 0


def remove(tr, name="", ask=input):
    """Удаление пользователя вместе с домашней папкой. Возвращает код выхода."""
    def stop(ru, en):
        print("✖ " + tr(ru, en))
        hint(tr)
        return 1

    def cancel():
        print(tr("Ничего не удалено.", "Nothing was deleted."))
        return 1

    everyone = people()
    allowed = [p["name"] for p in everyone if not protected(p)]
    if not name:
        if not allowed:
            return stop("удалять некого: себя, администраторов и пользователя автовхода Кэт не удаляет",
                        "nobody to delete: Cat keeps you, administrators and the startup user")
        print(tr("Можно удалить: ", "Can be deleted: ") + ", ".join(allowed))
        try:
            name = ask(tr("Кого удалить (Enter — никого): ", "Delete whom (Enter: nobody): ")).strip()
        except (EOFError, KeyboardInterrupt):
            name = ""
        if not name:
            return cancel()
    person = next((p for p in everyone if p["name"] == name), None)
    if not person:
        return stop("такого пользователя нет", "no such user")
    why = protected(person)
    if why:
        return stop(f"«{name}» не удаляю: {why[0]}", f"keeping \"{name}\": {why[1]}")
    info = pwd.getpwnam(name)
    if info.pw_dir != f"/home/{name}" or os.path.islink(info.pw_dir):
        return stop(f"необычная домашняя папка ({info.pw_dir}), удали вручную",
                    f"unusual home folder ({info.pw_dir}), delete this user by hand")
    if busy(info.pw_uid):
        return stop(f"«{name}» ещё в системе. Войди под ним и выйди, или перезагрузи компьютер, затем повтори",
                    f"\"{name}\" is still logged in. Log in as them and log out, or restart, then try again")
    print(tr(f"Будут удалены пользователь «{name}», пароль и все файлы в {info.pw_dir}. Вернуть без копии нельзя.",
             f"User \"{name}\", the password and all files in {info.pw_dir} will be deleted. "
             "Without a copy this cannot be undone."))
    try:
        keep = ask(tr("Сначала сохранить копию файлов? [Y/n] ", "Save a copy of the files first? [Y/n] "))
        typed = ask(tr(f"Чтобы удалить, напиши имя «{name}»: ", f"To delete, type the name \"{name}\": "))
    except (EOFError, KeyboardInterrupt):
        return cancel()
    if typed.strip() != name:
        return cancel()
    if keep.strip().lower() not in ("n", "no", "н", "нет") and os.path.isdir(info.pw_dir):
        path = backup(name)
        if not path:
            return stop("копия не получилась, пользователь не удалён", "the copy failed, the user was not deleted")
        print("✔ " + tr("Копия: ", "Copy: ") + path)
    code = sudo("userdel", "--remove", "--", name)
    if any(p["name"] == name for p in people()):
        return stop("пользователь не удалён", "the user was not deleted")
    if code and os.path.exists(info.pw_dir):
        print("▲ " + tr(f"пользователь удалён, но папка {info.pw_dir} осталась",
                        f"the user is gone, but {info.pw_dir} is still there"))
        return 1
    print("✔ " + tr(f"Пользователь «{name}» удалён.", f"User \"{name}\" was deleted."))
    return 0


def setup(tr, name):
    """Тема и виджеты уже существующему пользователю; его личные настройки не заменяются."""
    person = next((p for p in people() if p["name"] == name), None)
    if not person or person["current"]:
        print("✖ " + tr("нужен другой существующий пользователь", "name another existing user"))
        hint(tr)
        return 1
    return 0 if newuser.transfer(tr, name, pwd.getpwnam(name).pw_dir, prefs=False) else 1


def update(tr, ask=input):
    """Свежее оформление всем остальным пользователям; их личные настройки не заменяются."""
    others = [p["name"] for p in people() if not p["current"]]
    if not others:
        print("✖ " + tr("других пользователей нет", "there are no other users"))
        return 1
    if not confirm(ask, tr(f"Обновить оформление у: {', '.join(others)}? sudo спросит твой пароль. [y/N] ",
                           f"Update the setup for: {', '.join(others)}? sudo asks for your password. [y/N] ")):
        print(tr("Ничего не изменено.", "Nothing was changed."))
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        source = newuser.package(tmp)
        if not source:
            print("✖ " + tr("не нашёл пакет темы", "theme package not found"))
            return 1
        failed = [n for n in others
                  if not newuser.transfer(tr, n, pwd.getpwnam(n).pw_dir, prefs=False, source=source)]
    if failed:
        print("✖ " + tr("не обновлены: ", "not updated: ") + ", ".join(failed))
        hint(tr)
    return 1 if failed else 0


def switch(tr, ask=input):
    """Выход из сессии; пользователя выбирают на экране входа."""
    if not greeter.installed():
        print("✖ " + tr("сначала поставь экран выбора: kitten greeter install. Штатный не даёт сменить пользователя",
                        "install the picker first: kitten greeter install. The stock screen cannot change users"))
        return 1
    print(tr("""Будет выход из системы: открытые программы закроются, сохрани работу.
На экране входа выбери пользователя стрелками ← → и введи его пароль.""",
             """You will be logged out: open programs close, so save your work.
On the login screen pick a user with ← → and type their password."""))
    if not confirm(ask, tr("Выйти сейчас? [y/N] ", "Log out now? [y/N] ")):
        print(tr("Ничего не изменено.", "Nothing was changed."))
        return 1
    return subprocess.call(["omarchy", "system", "logout"])
