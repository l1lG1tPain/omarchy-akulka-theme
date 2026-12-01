#!/usr/bin/env python3
"""Сессии kit для виджета-акулы.
hook (JSON события Claude Code в stdin) · list · projects · today (JSON для панели) · focus <pid> · mute · demo"""
import fcntl, hashlib, json, os, shutil, subprocess, sys, time

RUN = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}", "akulka-kit")
USAGE = os.path.expanduser("~/.local/state/omarchy/agents/usage/claude.json")


def is_hub(path):
    return os.path.isfile(os.path.join(path, "bin", "kit")) and os.path.isdir(os.path.join(path, "projects"))


def active_hub():
    """Хаб, выбранный в панели; иначе главный из списка котёнка; без списка — ~/kit или ~/AkulkaHub."""
    picked = os.environ.get("AKULKA_HUB", "")
    if picked and is_hub(picked):
        return picked
    try:
        with open(os.path.expanduser("~/.config/akulka/hubs.json"), encoding="utf-8") as f:
            path = json.load(f)["active"]
        if os.path.isfile(os.path.join(path, "bin", "kit")):
            return path
    except (OSError, ValueError, KeyError, TypeError):
        pass
    own = os.path.expanduser("~/kit")
    return own if os.path.isdir(own) else os.path.expanduser("~/AkulkaHub")


HUB = active_hub()
MUTE = os.path.expanduser("~/.local/state/akulka-kit/mute")
SOUNDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds")
LIMITS_SEEN = os.path.expanduser("~/.local/state/akulka-kit/limits.json")
LEVELS = (95, 80)  # на этих процентах лимита звучит предупреждение
KITTEN = os.path.realpath(os.path.expanduser("~/kitten"))
sys.dont_write_bytecode = True


def russian():
    """Язык, выбранный в Setup > Language; всё, кроме русского, показываем по-английски."""
    try:
        with open(os.path.expanduser("~/.config/omarchy/language"), encoding="utf-8") as f:
            return f.read().strip().startswith("ru")
    except OSError:
        return False


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def proc(pid):
    """(имя процесса, pid родителя)"""
    comm = read(f"/proc/{pid}/comm").strip()
    ppid = 0
    for line in read(f"/proc/{pid}/status").splitlines():
        if line.startswith("PPid:"):
            ppid = int(line.split()[1])
    return comm, ppid


def ancestors(pid):
    while pid > 1:
        comm, ppid = proc(pid)
        yield pid, comm
        pid = ppid


def env(pid):
    return dict(e.split("=", 1) for e in read(f"/proc/{pid}/environ").split("\0") if "=" in e)


def hypr(*args):
    try:
        r = subprocess.run(["hyprctl", *args, "-j"], capture_output=True, text=True, timeout=2)
        return json.loads(r.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def window_of(pid, clients):
    by_pid = {c["pid"]: c["address"] for c in clients or []}
    return next((by_pid[p] for p, _ in ancestors(pid) if p in by_pid), "")


def is_active(addr):
    return bool(addr) and (hypr("activewindow") or {}).get("address") == addr


def state_path(pid):
    return os.path.join(RUN, f"{pid}.json")


def load(pid):
    try:
        return json.loads(read(state_path(pid)))
    except ValueError:
        return {}


def save(pid, st):
    os.makedirs(RUN, mode=0o700, exist_ok=True)
    tmp = f"{state_path(pid)}.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, state_path(pid))


def drop(pid):
    try:
        os.remove(state_path(pid))
    except OSError:
        pass


def dnd():
    try:
        r = subprocess.run(["omarchy-shell", "notifications", "isDnd"], capture_output=True, text=True, timeout=2)
        return r.stdout.strip() == "on"
    except (OSError, subprocess.SubprocessError):
        return False


def sound_path(name, cat):
    return os.path.join(SOUNDS, f"{'cat-' if cat else ''}{name}.wav")


def play(name, cat=False):
    """Бульк у акулы, мяуканье у Кэт. Молчит, если звуки выключены или включено «не беспокоить»."""
    if os.path.exists(MUTE) or not shutil.which("pw-play") or dnd():
        return
    subprocess.Popen(["pw-play", sound_path(name, cat)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def demo():
    """Все звуки по очереди, даже если они выключены: человек сам просит послушать."""
    for cat, who in ((False, "Акулка" if russian() else "Shark"), (True, "Кэт" if russian() else "Cat")):
        for name, ru, en in (("done", "доделано", "done"), ("waiting", "ждёт ответа", "needs you"),
                             ("limit", "лимит заканчивается", "limit running out")):
            print(f"  ♪ {who}: {ru if russian() else en}", flush=True)
            subprocess.run(["pw-play", sound_path(name, cat)])
            time.sleep(0.5)


def session(pid, e):
    """(проект, кошачий ли хаб) для сессии хаба или агента Кэт; None для прочих."""
    if e.get("KIT_HOME"):
        return e.get("KIT_PROJECT") or "hub", os.path.exists(os.path.join(e["KIT_HOME"], ".cathub"))
    try:
        if os.readlink(f"/proc/{pid}/cwd") == KITTEN:
            return "system", True
    except OSError:
        pass
    return None


def mute():
    if os.path.exists(MUTE):
        os.remove(MUTE)
        play("done")
    else:
        os.makedirs(os.path.dirname(MUTE), exist_ok=True)
        open(MUTE, "w").close()


def kit(module):
    """Модуль из ~/kit/scripts; None, если кит сломан или переехал."""
    path = os.path.join(HUB, "scripts")
    if path not in sys.path:
        sys.path.append(path)
    try:
        return __import__(module)
    except Exception:
        return None


def sprite():
    """Текущая (сезонная) акула кита. Снежинки в панели не рисуем."""
    try:
        rows = [r.replace("S", ".") for r in kit("brand").sprite()]
        return [r for r in rows if r.strip(".")]
    except Exception:
        return []


def projects():
    lib = kit("kitlib")
    if not lib:
        return print("[]")
    loc = lib.local()
    print(json.dumps([{"name": r[0], "here": os.path.isdir(loc.get(r[0], ""))} for r in lib.index_rows()],
                     ensure_ascii=False))


def today():
    """Сводка дня: токены и свежие записи журналов проектов."""
    lib = kit("kitlib")
    if not lib:
        return print("{}")
    date = time.strftime("%Y-%m-%d")
    day = lib.daily()
    rows = []
    for name, *_ in lib.index_rows():
        lines = [l.strip()[len(date) + 4:] for l in read(os.path.join(HUB, "projects", name, "log.md")).splitlines()
                 if l.startswith(f"- {date}")]
        tokens = sum(v for k, v in day.get("proj", {}).items() if k.lower().endswith(name.lower()))
        if lines or tokens:
            rows.append({"project": name, "tokens": lib.human(tokens) if tokens else "",
                         "count": len(lines), "last": lines[-1][:200] if lines else ""})
    print(json.dumps({"tokens": lib.human(day.get("total", 0)), "projects": rows}, ensure_ascii=False))


def send(headline, body, *action):
    if not shutil.which("omarchy-notification-send"):
        return
    subprocess.Popen(["omarchy-notification-send", "-g", "\U000f023a", "-u", "normal", headline, body, *action],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def notify(pid, headline, project, minutes):
    ru = russian()
    if project == "hub":
        where = "в хабе" if ru else "in the hub"
    elif project == "system":
        where = "настройка системы" if ru else "system setup"
    else:
        where = f"в проекте {project}" if ru else f"in project {project}"
    if minutes:
        where += f" · работа шла {minutes} мин" if ru else f" · worked {minutes} min"
    # Клик по уведомлению переносит в окно сессии.
    send(headline, where, "--exec", sys.executable, os.path.abspath(__file__), "focus", str(pid))


def hook():
    data = json.load(sys.stdin)
    event = data.get("hook_event_name") or ""
    pid = next((p for p, comm in ancestors(os.getpid()) if comm == "claude"), 0)
    if not pid:
        return
    found = session(pid, os.environ)
    if not found:
        return  # не сессия хаба
    project, cat = found
    if event == "SessionEnd":
        return drop(pid)
    st = load(pid)
    old = st.get("state", "idle")
    new = old
    started = st.get("started")
    if event == "UserPromptSubmit":
        new = "working"
        started = int(time.time())
    elif event == "PreToolUse":  # агент задаёт вопрос или ждёт одобрения плана
        new = "waiting"
    elif event == "PostToolUse" and old == "waiting":
        new = "working"
    elif event == "Notification":
        kind = data.get("notification_type") or ""
        message = (data.get("message") or "").lower()
        if kind in ("permission_prompt", "elicitation_dialog") or "permission" in message:
            new = "waiting"
    elif event == "Stop" and not data.get("stop_hook_active"):
        new = "done"
    if new == old and st and started == st.get("started"):
        return
    if new != old and new in ("done", "waiting"):
        if is_active(window_of(pid, hypr("clients"))):
            if new == "done":
                new = "idle"  # ты и так смотришь на это окно
        else:
            if russian():
                who = "Котёнок" if cat else "Акулка"
                text = ("Котёнок доделал" if cat else "Акулка доделала") if new == "done" else f"{who} ждёт ответа"
            else:
                who = "Cat" if cat else "Akulka"
                text = f"{who} is done" if new == "done" else f"{who} needs you"
            minutes = int((time.time() - started) // 60) if started and new == "done" else 0
            notify(pid, text, project, minutes)
            play(new, cat)
    since = st.get("since") if new == old else None
    save(pid, {"state": new, "since": since or int(time.time()), "started": started})


def kit_pids():
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        pid = int(name)
        comm, ppid = proc(pid)
        # claude, запущенный из другой сессии, отдельной сессией не считаем
        if comm != "claude" or any(c == "claude" for _, c in ancestors(ppid)):
            continue
        found = session(pid, env(pid))
        if found:
            yield (pid, *found)


def limits():
    try:
        rows = json.loads(read(USAGE))["limits"]
    except (ValueError, KeyError, TypeError):
        return []
    out = []
    for row in rows[:2]:
        try:
            from datetime import datetime
            resets = int(datetime.fromisoformat(row["resetsAt"]).timestamp())
        except (KeyError, ValueError, TypeError):
            resets = 0
        expired = 0 < resets < time.time()
        pct = 0 if expired else round(float(row.get("percent") or 0) * 100)
        out.append({"label": "5h" if "5" in str(row.get("label")) else "week", "percent": pct,
                    "resets": 0 if expired else resets, "expired": expired})
    return out


def warn_limits(rows, cat):
    """Один раз на каждый порог в пределах одного окна лимита."""
    os.makedirs(os.path.dirname(LIMITS_SEEN), exist_ok=True)
    with open(LIMITS_SEEN + ".lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # панель может опрашивать с нескольких мониторов
        try:
            seen = json.loads(read(LIMITS_SEEN))
        except ValueError:
            seen = {}
        changed = False
        for row in rows:
            level = next((x for x in LEVELS if row["percent"] >= x), 0)
            if not level or row["expired"]:
                continue
            last = seen.get(row["label"]) or {}
            same = abs(row["resets"] - last.get("resets", -10**9)) < 600
            if same and last.get("level", 0) >= level:
                continue
            seen[row["label"]] = {"resets": row["resets"], "level": level}
            changed = True
            ru = russian()
            name = (("5 часов" if ru else "5 hours") if row["label"] == "5h" else ("неделя" if ru else "week"))
            body = f"{name}: {row['percent']}%"
            if row["resets"]:
                at = time.strftime("%H:%M" if row["label"] == "5h" else "%d.%m %H:%M", time.localtime(row["resets"]))
                body += f" · сброс {at}" if ru else f" · resets {at}"
            send("Лимит заканчивается" if ru else "Limit is running out", body)
            play("limit", cat)
        if changed:
            with open(LIMITS_SEEN, "w", encoding="utf-8") as f:
                json.dump(seen, f)


def refresh_usage():
    """Пока агенты открыты, просит Omarchy обновить лимиты не чаще раза в 5 минут."""
    stamp = os.path.join(RUN, "usage.stamp")
    try:
        if time.time() - os.path.getmtime(stamp) < 300:
            return
    except OSError:
        pass
    if not shutil.which("omarchy-agent-usage-update"):
        return
    os.makedirs(RUN, mode=0o700, exist_ok=True)
    open(stamp, "w").close()
    subprocess.Popen(["omarchy-agent-usage-update", "--limits-only", "claude"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def hub_paths():
    """Все хабы пользователя: список котёнка и ~/kit; без списка — ~/AkulkaHub. Только существующие."""
    try:
        with open(os.path.expanduser("~/.config/akulka/hubs.json"), encoding="utf-8") as f:
            listed = [h["path"] for h in json.load(f)["hubs"]]
    except (OSError, ValueError, KeyError, TypeError):
        listed = [os.path.expanduser("~/AkulkaHub")]
    own = os.path.expanduser("~/kit")
    if own not in listed:
        listed.insert(0, own)
    return [p for p in dict.fromkeys(listed) if isinstance(p, str) and is_hub(p)]


def hub_sprite(path):
    """Спрайт чужого хаба: его brand.py грузится отдельным процессом, ответ помнится 10 минут."""
    if path == HUB:
        return sprite()
    cache = os.path.join(RUN, "sprite-" + hashlib.sha1(path.encode()).hexdigest()[:12])
    try:
        if time.time() - os.path.getmtime(cache) < 600:
            return json.loads(read(cache))
    except (OSError, ValueError):
        pass
    try:
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "sprite"], capture_output=True,
                           text=True, timeout=3, env={**os.environ, "AKULKA_HUB": path})
        rows = json.loads(r.stdout)
        os.makedirs(RUN, mode=0o700, exist_ok=True)
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(rows, f)
        return rows
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def hubs():
    return [{"path": p, "name": os.path.basename(p), "bin": os.path.join(p, "bin", "kit"),
             "cat": os.path.exists(os.path.join(p, ".cathub")),
             "blue": os.path.exists(os.path.join(p, ".akulkahub")), "sprite": hub_sprite(p)}
            for p in hub_paths()]


def listing():
    clients = hypr("clients")
    active = (hypr("activewindow") or {}).get("address")
    sessions, cats = [], []
    for pid, project, cat in kit_pids():
        cats.append(cat)
        st = load(pid)
        state = st.get("state", "idle")
        addr = window_of(pid, clients)
        if state == "done" and addr and addr == active:
            state = "idle"
            save(pid, {"state": state, "since": int(time.time())})
        since = st.get("since")
        sessions.append({"pid": pid, "project": project[:40], "state": state,
                         "minutes": int((time.time() - since) // 60) if since else -1})
    alive = {str(s["pid"]) for s in sessions}
    if os.path.isdir(RUN):
        for f in os.listdir(RUN):
            if f.endswith(".json") and f[:-5] not in alive:
                drop(f[:-5])
    order = {"waiting": 0, "done": 1, "working": 2, "idle": 3}
    sessions.sort(key=lambda s: (order.get(s["state"], 9), s["project"]))
    ui, keys = prefs()
    rows = limits()
    hub_cat = os.path.exists(os.path.join(HUB, ".cathub"))
    try:
        if sessions:
            refresh_usage()
        warn_limits(rows, all(cats) if cats else hub_cat)
    except OSError:
        pass  # предупреждения не должны ломать панель
    print(json.dumps({"sessions": sessions, "limits": rows, "sprite": sprite(), "hubs": hubs(), "hub": HUB, "ui": ui, "keys": keys,
                      "muted": os.path.exists(MUTE),
                      "bin": os.path.join(HUB, "bin", "kit"),
                      "blue": os.path.exists(os.path.join(HUB, ".akulkahub")),
                      "cat": hub_cat}, ensure_ascii=False))


def prefs():
    """Настройки вида и сочетания клавиш из kitten; без него показываем всё."""
    path = os.path.expanduser("~/kitten/scripts")
    if path not in sys.path:
        sys.path.append(path)
    try:
        import prefs as module
        return module.ui(), module.keys()
    except Exception:
        return {}, {}


def focus(pid):
    addr = window_of(pid, hypr("clients"))
    if not addr:
        return
    r = subprocess.run(["hyprctl", "dispatch", f'hl.dsp.focus({{ window = "address:{addr}" }})'],
                       capture_output=True, text=True)
    if r.returncode or "ok" not in r.stdout:
        subprocess.run(["hyprctl", "dispatch", "focuswindow", f"address:{addr}"], capture_output=True)
    if load(pid).get("state") == "done":
        save(pid, {"state": "idle", "since": int(time.time())})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "hook":
        try:
            hook()  # хук молчит и никогда не мешает сессии
        except Exception:
            pass
    elif cmd == "focus" and len(sys.argv) > 2 and sys.argv[2].isdigit():
        focus(int(sys.argv[2]))
    elif cmd == "sprite":
        print(json.dumps(sprite()))
    elif cmd in ("list", "projects", "today", "mute", "demo"):
        {"list": listing, "projects": projects, "today": today, "mute": mute, "demo": demo}[cmd]()
