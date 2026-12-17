"""Run with application and account provisioning stopped. Never overwrite a tree."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3

import accounts


def inspect(path):
    if not (path/".jobdesk-team-v1").is_file():
        raise ValueError("非多人版目录")
    hashes = {}
    for file in sorted(path.rglob("*")):
        if file.is_symlink() or file.resolve() != file:
            raise ValueError("检测到链接")
        if file.is_file() and file != path/"manifest.json":
            hashes[file.relative_to(path).as_posix()] = sha256(file.read_bytes()).hexdigest()
            if file.name == "desk.db":
                with closing(sqlite3.connect(file.as_uri()+"?mode=ro", uri=True)) as db:
                    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                        raise ValueError("SQLite 校验失败")
                    db.execute("SELECT count(*) FROM delivery_sync")
    for file in (path/"accounts").glob("user-*.json"):
        info = json.loads(file.read_text(encoding="utf8"))
        if not (path/"people"/info["id"]/"desk.db").is_file():
            raise ValueError("账号缺少数据库")
    return hashes


def backup(destination):
    src = accounts.root()
    dest = destination.resolve()
    if src in dest.parents or dest == src:
        raise ValueError("备份需在数据目录外")
    inspect(src)
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    for file in src.rglob("*"):
        target = dest / file.relative_to(src)
        if file.is_dir():
            target.mkdir(mode=0o700, exist_ok=True, parents=True)
        elif file.name == "desk.db":
            with closing(sqlite3.connect(file.as_uri()+"?mode=ro", uri=True)) as origin, \
                    closing(sqlite3.connect(target)) as copy:
                origin.backup(copy)
        elif file.name not in {"desk.db-wal","desk.db-shm","desk.db-journal"}:
            shutil.copyfile(file, target)
    (dest/"manifest.json").write_text(json.dumps(inspect(dest), indent=2), encoding="utf8")


def restore(source, destination):
    src, dest = source.resolve(), destination.resolve()
    expected = json.loads((src/"manifest.json").read_text(encoding="utf8"))
    if src in dest.parents or inspect(src) != expected:
        raise ValueError("备份校验不通过")
    shutil.copytree(src, dest, ignore=lambda folder, names: ["manifest.json"] if Path(folder)==src else [])
    if inspect(dest) != expected:
        raise ValueError("恢复校验不通过")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("backup_dir", type=Path)
    parser.add_argument("--restore-to", type=Path)
    args = parser.parse_args()
    if args.restore_to:
        restore(args.backup_dir, args.restore_to)
    else:
        backup(args.backup_dir)
    print("OK")
