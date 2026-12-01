"""Крышка и экран: работать с закрытой крышкой, не гасить экран, погасить экран."""
import json, os, shutil, subprocess, time

HOME = os.path.expanduser("~")
UNIT = "akulka-lid.service"
AWAKE = os.path.join(HOME, ".local/state/omarchy/indicators/stay-awake")


def call(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None


def sleepwalker(*args):
    """Состояние плагина Sleepwalker, если он включён: два переключателя крышки мешали бы друг другу."""
    r = call("omarchy-shell", "sleepwalker", *args)
    try:
        value = json.loads(r.stdout)
        return value if r.returncode == 0 and "active" in value else None
    except (AttributeError, ValueError, TypeError):
        return None


def held():
    r = call("systemctl", "--user", "is-active", "--quiet", UNIT)
    return bool(r) and r.returncode == 0


def state():
    laptop = call("omarchy-hw-laptop")
    other = sleepwalker("status")
    return {"laptop": bool(laptop) and laptop.returncode == 0,
            "lid": held() or bool(other and other["active"]),
            "awake": os.path.exists(AWAKE)}


def set_lid(on):
    """True, если получилось. Держится до выключения или перезагрузки."""
    if sleepwalker("status"):
        sleepwalker("lid", "on" if on else "off")
        if held() and not on:
            call("systemctl", "--user", "stop", UNIT)
        return True
    if on and not held():
        r = call("systemd-run", "--user", "--quiet", "--collect", f"--unit={UNIT}",
                 "--property=PartOf=graphical-session.target",
                 shutil.which("systemd-inhibit") or "systemd-inhibit", "--what=handle-lid-switch",
                 "--mode=block", "--who=Kitten", "--why=Keep working with the lid closed", "sleep", "infinity")
        return bool(r) and r.returncode == 0
    if not on and held():
        r = call("systemctl", "--user", "stop", UNIT)
        return bool(r) and r.returncode == 0
    return True


def set_awake(on):
    r = call("omarchy-toggle-idle", "stay-awake" if on else "allow-idle")
    return bool(r) and r.returncode == 0


def screen_off():
    time.sleep(1)  # иначе экран сразу разбудит движение мыши после клика
    r = call("omarchy-brightness-display", "off")
    return bool(r) and r.returncode == 0
