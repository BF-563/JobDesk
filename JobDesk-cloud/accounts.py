"""Offline provisioning. Only high-entropy, generated credentials are accepted."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time

import delivery_sync

SCHEMA = """
CREATE TABLE jobs(id INTEGER PRIMARY KEY AUTOINCREMENT,k TEXT UNIQUE,j TEXT);
CREATE TABLE prefs(id INTEGER PRIMARY KEY,p TEXT);
CREATE TABLE events(job INTEGER,t TEXT,status TEXT);
""" + delivery_sync.SCHEMA
LOCK = threading.Lock()
SESSIONS = {}
TTL = 8 * 3600


def root():
    path = Path(os.environ["STATE_DIRECTORY"]).resolve()
    if not (path / ".jobdesk-team-v1").is_file():
        raise RuntimeError("请先在全新目录执行 accounts.py init")
    return path


def init():
    path = Path(os.environ["STATE_DIRECTORY"]).resolve()
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if any(path.iterdir()):
        raise ValueError("只能初始化空目录")
    (path / "accounts").mkdir(mode=0o700)
    (path / "people").mkdir(mode=0o700)
    (path / ".jobdesk-team-v1").touch(mode=0o600, exist_ok=False)


def account_file(name):
    if not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9_-]{2,31}", name):
        raise ValueError("账号需为 3–32 位小写字母、数字、横线或下划线，以字母开头")
    return root() / "accounts" / ("user-" + name + ".json")


def load(name):
    meta = account_file(name)
    info = json.loads(meta.read_text(encoding="utf8"))
    if info["name"] != name or not re.fullmatch("[a-f0-9]{32}", info["id"]):
        raise ValueError("账号配置异常")
    return info


def home(info):
    folder = root() / "people" / info["id"]
    for item in (folder.parent, folder, folder / "resumes", folder / "desk.db"):
        if item.is_symlink() or item.resolve() != item:
            raise ValueError("账号路径异常")
    return folder


def digest(value):
    return sha256(value.encode("utf8")).hexdigest()


def provision(name, action="create"):
    meta = account_file(name)
    if action == "create":
        if meta.exists():
            raise ValueError("账号已存在")
        info = dict(name=name, id=secrets.token_hex(16))
        folder = home(info)
        folder.mkdir(mode=0o700)
        (folder / "resumes").mkdir(mode=0o700)
        with closing(sqlite3.connect(folder / "desk.db")) as db:
            db.executescript(SCHEMA)
    else:
        info = load(name)
    result = dict(name=name, id=info["id"])
    if action in ("create", "rotate-login"):
        result["access"] = secrets.token_urlsafe(32)
        info["web"] = digest(result["access"])
    if action in ("create", "rotate-sync"):
        result["token"] = info["id"] + "." + secrets.token_hex(32)
        info["sync"] = digest(result["token"])
    if action == "disable":
        info["disabled"] = True
    temp = meta.with_suffix(".new")
    with temp.open("x", encoding="utf8") as stream:
        json.dump(info, stream)
    temp.replace(meta)
    return result


def authenticate(name, key, scope):
    try:
        info = load(name)
    except (ValueError, FileNotFoundError):
        return None
    if (not info.get("disabled") and isinstance(key, str)
            and secrets.compare_digest(info[scope], digest(key))):
        return info


def login(name, access):
    info = authenticate(name, access, "web")
    if not info:
        return None
    now = time.monotonic()
    token = secrets.token_urlsafe(32)
    with LOCK:
        for key, (_, expires) in list(SESSIONS.items()):
            if expires <= now:
                del SESSIONS[key]
        if len(SESSIONS) >= 2048:
            SESSIONS.pop(next(iter(SESSIONS)))
        SESSIONS[digest(token)] = (info, now + TTL)
    return token


def session(token, logout=False):
    with LOCK:
        key = digest(token)
        found = SESSIONS.pop(key, None) if logout else SESSIONS.get(key)
    if found and found[1] > time.monotonic():
        old = found[0]
        current = load(old["name"])
        if (current["id"] == old["id"] and not current.get("disabled")
                and current["web"] == old["web"]):
            return current


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["init", "create", "rotate-login", "rotate-sync", "disable"])
    cli.add_argument("name", nargs="?")
    args = cli.parse_args()
    if args.action == "init":
        init()
    else:
        print(json.dumps(provision(args.name, args.action), indent=2))
