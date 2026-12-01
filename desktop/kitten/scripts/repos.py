"""Репозитории проектов хаба, их состояние, fetch и аккаунты GitHub.
Токены не хранятся и не печатаются: вход и ключи остаются у gh и git."""
import datetime, glob, json, os, re, shutil, subprocess, time
from concurrent.futures import ThreadPoolExecutor

HOME = os.path.expanduser("~")
ACCOUNTS = os.path.join(HOME, ".config/akulka/accounts.json")
CACHE = os.path.join(HOME, ".cache/akulka/activity.json")
SCAN = ("Projects", "Work", "Code", "code", "dev", "src", "repos", "git", "Documents")
LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
DAYS = 14


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            value = json.load(f)
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
    os.replace(path + ".tmp", path)


def lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()
    except OSError:
        return []


def git(path, *args, timeout=10, config=(), env=None):
    """git без хуков и fsmonitor репозитория и без вопросов в терминале."""
    cmd = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
    for item in config:
        cmd += ["-c", item]
    full = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0", "LC_ALL": "C", **(env or {})}
    try:
        return subprocess.run([*cmd, "-C", path, *args], capture_output=True, text=True, errors="replace",
                              timeout=timeout, env=full, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", "timeout")
    except OSError as e:
        return subprocess.CompletedProcess(cmd, 127, "", str(e))


def clean(url):
    """Адрес без логина и токена внутри."""
    return re.sub(r"^(\w+://)[^/@]*@", r"\1", url.strip())


def slug(url):
    """host/владелец/имя в нижнем регистре: одинаково для https и ssh."""
    url = clean(url)
    m = re.match(r"^(?:\w+://)?(?:[\w.-]+@)?([\w.-]+)(?::\d+/|[:/])(.+?)(?:\.git)?/?$", url)
    return f"{m.group(1)}/{m.group(2)}".lower() if m else ""


def web(url):
    """Ссылка на страницу репозитория; только GitHub."""
    if not slug(url).startswith("github.com/"):
        return ""
    m = re.search(r"github\.com(?::\d+/|[:/])([\w.-]+/[\w.-]+?)(?:\.git)?/?$", clean(url), re.I)
    return f"https://github.com/{m.group(1)}" if m else ""


def origin(path):
    r = git(path, "remote", "get-url", "origin")
    return clean(r.stdout) if r.returncode == 0 else ""


def scan():
    """slug → папка для репозиториев в обычных местах (глубина до двух папок)."""
    found = {}
    for base in SCAN:
        root = os.path.join(HOME, base)
        for pattern in ("*/.git", "*/*/.git"):
            for dot in sorted(glob.glob(os.path.join(glob.escape(root), pattern))):
                path = os.path.dirname(dot)
                key = slug(origin(path))
                if key:
                    found.setdefault(key, path)
    return found


def index(hub):
    out = []
    for line in lines(os.path.join(hub, "projects", "INDEX.md")):
        if not line.startswith("|") or set(line) <= set("|- "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) >= 3 and re.match(r"^[\w.-]{1,60}$", cells[0]) and cells[0] not in ("Имя", "Name"):
            if not cells[0].startswith("."):
                out.append(cells[:3])
    return out


def locate(hub):
    """[(имя, remote из реестра, описание, папка или "")]. Заданный в хабе путь важнее найденного."""
    known = read_json(os.path.join(hub, ".kit", "local.json"), {})
    rows, found = [], None
    for name, remote, desc in index(hub):
        path = str(known.get(name) or "")
        if not os.path.isdir(path):
            path = ""
            if slug(remote):
                found = scan() if found is None else found
                path = found.get(slug(remote), "")
        rows.append((name, "" if remote == "-" else clean(remote), desc, path))
    return rows


def status(path):
    st = {"git": False, "branch": "", "upstream": "", "ahead": 0, "behind": 0, "dirty": 0,
          "commit": "", "commit_at": 0, "fetched_at": 0, "url": ""}
    r = git(path, "status", "--porcelain=v2", "--branch")
    if r.returncode:
        return st
    st["git"] = True
    for line in r.stdout.splitlines():
        if line.startswith("# branch.head "):
            st["branch"] = line[14:]
        elif line.startswith("# branch.upstream "):
            st["upstream"] = line[18:]
        elif line.startswith("# branch.ab "):
            a, b = line[12:].split()
            st["ahead"], st["behind"] = int(a), -int(b)
        elif not line.startswith("#"):
            st["dirty"] += 1
    r = git(path, "log", "-1", "--format=%ct%x00%s")
    if r.returncode == 0 and "\0" in r.stdout:
        at, subject = r.stdout.strip().split("\0", 1)
        st["commit"], st["commit_at"] = subject[:200], int(at)
    r = git(path, "rev-parse", "--absolute-git-dir")
    try:
        st["fetched_at"] = int(os.path.getmtime(os.path.join(r.stdout.strip(), "FETCH_HEAD")))
    except OSError:
        pass
    st["url"] = origin(path)
    return st


def bound():
    return read_json(ACCOUNTS, {})


def project(hub, row, accounts):
    name, remote, desc, path = row
    st = status(path) if path else status(os.devnull)
    url = st.pop("url") or remote
    last = ""
    log_date = log_text = ""
    for line in reversed(lines(os.path.join(hub, "projects", name, "log.md"))):
        m = re.match(r"^- (\d{4}-\d\d-\d\d):\s*(.*)", line)
        if m:
            log_date, log_text = m.group(1), m.group(2)[:300]
            break
    if st["commit_at"]:
        last = datetime.date.fromtimestamp(st["commit_at"]).isoformat()
    last = max(last, log_date)
    return {"name": name, "desc": desc, "path": path, "web": web(url),
            "https": url.startswith("https://github.com/"), "remote": bool(url),
            "account": accounts.get(os.path.realpath(path), "") if path else "",
            "log_date": log_date, "log": log_text, "last": last, **st}


def projects(hub):
    accounts = bound()
    rows = locate(hub)
    with ThreadPoolExecutor(max_workers=6) as pool:
        out = list(pool.map(lambda r: project(hub, r, accounts), rows))
    # свежие сверху; при равной дате — по времени коммита
    out.sort(key=lambda p: (p["last"], p["commit_at"]), reverse=True)
    return out


def activity():
    """Токены Claude Code по дням за две недели (все сессии устройства), кэш 5 минут."""
    today = datetime.date.today()
    cached = read_json(CACHE, {})
    if cached.get("date") == today.isoformat() and time.time() - cached.get("ts", 0) < 300:
        return cached["days"]
    first = today - datetime.timedelta(days=DAYS - 1)
    start = datetime.datetime.combine(first, datetime.time()).timestamp()
    seen = {}
    for fp in glob.glob(os.path.join(HOME, ".claude/projects", "**", "*.jsonl"), recursive=True):
        try:
            if os.path.getmtime(fp) < start:
                continue
            with open(fp, encoding="utf-8", errors="ignore") as f:
                for n, line in enumerate(f):
                    if '"usage"' not in line:
                        continue
                    try:
                        e = json.loads(line)
                        at = datetime.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))
                        message = e["message"]
                        usage = message["usage"]
                        total = sum(int(usage.get(k) or 0) for k in (
                            "input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
                    except (ValueError, KeyError, TypeError, AttributeError):
                        continue
                    seen[message.get("id") or f"{fp}:{n}"] = (at.astimezone().date(), total)
        except OSError:
            continue
    sums = {}
    for day, total in seen.values():
        sums[day] = sums.get(day, 0) + total
    days = [{"date": d.isoformat(), "tokens": sums.get(d, 0)}
            for d in (first + datetime.timedelta(days=i) for i in range(DAYS))]
    write_json(CACHE, {"date": today.isoformat(), "ts": time.time(), "days": days})
    return days


def gh(*args, timeout=15):
    exe = shutil.which("gh")
    if not exe:
        return None
    try:
        return subprocess.run([exe, *args], capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None


def accounts():
    """{"gh": установлен ли, "accounts": [{login, active, ok}]} только для github.com, без токенов."""
    if not shutil.which("gh"):
        return {"gh": False, "accounts": []}
    r = gh("auth", "status", "--hostname", "github.com", "--json", "hosts")
    try:
        rows = json.loads(r.stdout)["hosts"].get("github.com", [])
    except (AttributeError, ValueError, KeyError, TypeError):
        rows = []
    return {"gh": True, "accounts": [{"login": a["login"], "active": bool(a.get("active")),
                                      "ok": a.get("state") == "success"} for a in rows if a.get("login")]}


def bind(path, login):
    """Каким аккаунтом делать fetch в этой папке; пустой логин — как обычно."""
    data = bound()
    key = os.path.realpath(path)
    if login:
        data[key] = login
    else:
        data.pop(key, None)
    write_json(ACCOUNTS, data)


def fetch(path):
    """(получилось, код причины, текст ошибки). Рабочие файлы и ветки не меняются."""
    if not os.path.isdir(path) or git(path, "rev-parse", "--git-dir").returncode:
        return False, "no-repo", ""
    if not git(path, "remote").stdout.strip():
        return False, "no-remote", ""
    config, env = [], {}
    login = bound().get(os.path.realpath(path), "")
    url = origin(path)
    if login and url.startswith("https://github.com/"):
        r = gh("auth", "token", "--hostname", "github.com", "--user", login)
        if not r or r.returncode or not r.stdout.strip():
            return False, "no-account", login
        # Токен живёт только в окружении этого git и уходит лишь на github.com.
        env["GH_TOKEN"] = r.stdout.strip()
        helper = "credential.https://github.com.helper="
        config = ["credential.helper=", helper, helper + "!gh auth git-credential"]
    if not os.environ.get("GIT_SSH_COMMAND") and not git(path, "config", "core.sshCommand").stdout.strip():
        env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes -o ConnectTimeout=10"
    # Без имени remote git сам берёт тот, за которым следит ветка.
    r = git(path, "fetch", "--quiet", "--no-recurse-submodules", timeout=60, config=config, env=env)
    if r.returncode == 0:
        return True, "ok", ""
    err = r.stderr.strip()
    if env.get("GH_TOKEN"):
        err = err.replace(env["GH_TOKEN"], "***")
    low = err.lower()
    if r.returncode == 124 or "could not resolve" in low or "timed out" in low:
        code = "network"
    elif any(s in low for s in ("authentication", "permission denied", "not found", "could not read username", "403")):
        code = "auth"
    else:
        code = "error"
    return False, code, clean((err.splitlines() or [""])[0])[:200]
