"""Что показывают виджеты (ui.json) и сочетания клавиш."""
import json, os, shutil, subprocess, time

HOME = os.path.expanduser("~")
UI = os.path.join(HOME, ".config/akulka/ui.json")
KEYS = os.path.join(HOME, ".config/akulka/keys.json")
BINDINGS = os.path.join(HOME, ".config/hypr/bindings.lua")
BEGIN, END = "-- >>> akulka keys", "-- <<< akulka keys"

DEFAULTS = {name: True for name in (
    "shark.bar", "shark.limits", "shark.sessions", "shark.recent", "shark.stats", "shark.chart", "shark.today",
    "cat.bar", "cat.windows", "cat.system", "cat.users", "cat.power")}

# имя, модификаторы (маска Hyprland), клавиша, действие Lua, подписи
ACTIONS = (
    ("hubMenu", 72, "H", '{ panel = "akulka.kit" }', "Меню хаба", "Hub menu"),
    ("hubTerm", 73, "H", '"$HOME/kitten/bin/kitten launch hub"', "Агент в хабе", "Hub agent"),
    ("catMenu", 72, "C", '{ panel = "akulka.kitten" }', "Меню Кэт", "Cat menu"),
    ("catTerm", 73, "C", '"$HOME/kitten/bin/kitten launch cat"', "Агент настройки Кэт", "Cat setup agent"),
)
MODS = {72: "SUPER + ALT", 73: "SUPER + ALT + SHIFT"}


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            value = json.load(f)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def write(path, text):
    target = os.path.realpath(path)  # ссылку из dotfiles не заменяем файлом
    os.makedirs(os.path.dirname(target), exist_ok=True)
    # на месте, без замены файла: за ним следят виджеты
    with open(target, "w", encoding="utf-8") as f:
        f.write(text)


def ui():
    saved = read(UI)
    return {k: bool(saved.get(k, v)) for k, v in DEFAULTS.items()}


def ensure_ui():
    if not os.path.exists(UI):
        write(UI, json.dumps(ui(), indent=2))


def set_ui(key, value):
    if key not in DEFAULTS:
        raise KeyError(key)
    write(UI, json.dumps({**ui(), key: value}, indent=2))


def pretty(mask, key):
    return MODS[mask].replace("SUPER", "Super").replace("ALT", "Alt").replace("SHIFT", "Shift").replace(" ", "") + "+" + key


def keys():
    """{действие: "Super+Alt+H"} — только то, что действительно записано.
    Читается из самого блока: keys.json может не быть (bindings.lua перенесён новому пользователю)."""
    try:
        with open(BINDINGS, encoding="utf-8") as f:
            text = f.read()
        block = text[text.index(BEGIN):text.index(END, text.index(BEGIN))]
    except (OSError, ValueError):
        return {}
    return {name: pretty(mask, key) for name, mask, key, *_ in ACTIONS
            if f'o.bind("{MODS[mask]} + {key}",' in block}


def hypr(*args):
    try:
        return subprocess.run(["hyprctl", *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None


def strip(text):
    while BEGIN in text and END in text:
        a = text.index(BEGIN)
        b = text.index(END, a) + len(END)
        text = text[:a].rstrip("\n") + "\n" + text[b:].lstrip("\n")
    return text


def apply(old, new):
    """Записывает bindings.lua и проверяет конфиг; при новой ошибке возвращает прежний."""
    before = hypr("configerrors")
    shutil.copy2(BINDINGS, f"{BINDINGS}.bak.{int(time.time())}")
    write(BINDINGS, new)
    hypr("reload")
    after = hypr("configerrors")
    if before and after and after.stdout.strip() and after.stdout != before.stdout:
        write(BINDINGS, old)
        hypr("reload")
        return False
    return True


def install_keys(russian):
    """(назначенные, занятые, ошибка). Чужие сочетания не перехватывает."""
    if not os.path.isfile(BINDINGS):
        return {}, [], "no-config"
    r = hypr("binds", "-j")
    try:
        binds = json.loads(r.stdout)
    except (AttributeError, ValueError):
        return {}, [], "no-hyprland"
    with open(BINDINGS, encoding="utf-8") as f:
        old = f.read()
    ours = keys()
    taken = {(b.get("modmask"), str(b.get("key", "")).upper()) for b in binds}
    chosen, busy, block = {}, [], []
    for name, mask, key, action, ru, en in ACTIONS:
        label = pretty(mask, key)
        if (mask, key) in taken and ours.get(name) != label:
            busy.append(label)
            continue
        chosen[name] = label
        block.append(f'o.bind("{MODS[mask]} + {key}", "{ru if russian else en}", {action})')
    base = strip(old)
    new = base.rstrip("\n") + "\n\n" + "\n".join([BEGIN, *block, END]) + "\n" if block else base
    previous = read(KEYS)
    write(KEYS, json.dumps(chosen, indent=2))
    if new != old and not apply(old, new):
        write(KEYS, json.dumps(previous, indent=2))
        return {}, busy, "config-error"
    return chosen, busy, ""


def remove_keys():
    try:
        with open(BINDINGS, encoding="utf-8") as f:
            old = f.read()
    except OSError:
        return True
    if BEGIN in old and not apply(old, strip(old)):
        return False
    if os.path.exists(KEYS):
        os.remove(KEYS)
    return True
