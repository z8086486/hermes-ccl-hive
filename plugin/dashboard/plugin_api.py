"""Hermes gateway adapter. Only authenticated Hermes routes can use the stored key."""

import contextlib
import http.client
import json
import os
import re
import sqlite3
import tempfile
import threading
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, SecretStr

router = APIRouter()
home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
folder = home / "plugin-data" / "ccl-workspace"
config = folder / "connection.json"
lock = threading.RLock()
wake = threading.Event()
status = "대기 중"


class Settings(BaseModel):
    url: str
    name: str
    key: SecretStr = SecretStr("")
    sync: bool = False


def endpoint(url):
    url = url.strip().rstrip("/")
    try:
        u = urlsplit(url)
        ok = u.scheme == "https" or (
            u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost", "::1")
        )
        if (
            not ok
            or not u.hostname
            or u.username is not None
            or u.password is not None
            or u.query
            or u.fragment
            or u.path
            or u.port == 0
            or any(c in url for c in "\\\r\n\t ")
        ):
            raise ValueError
    except ValueError:
        raise HTTPException(400, "Invalid server URL") from None
    return url


def load():
    if not config.exists():
        return {}
    return json.loads(config.read_text(encoding="utf-8"))


def save(cfg):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", dir=folder, delete=False, encoding="utf8"
    ) as f:
        json.dump(cfg, f)
    os.replace(f.name, config)


def request(op, data=None, cfg=None):
    cfg = cfg or load()
    if not cfg:
        raise HTTPException(409, "Not configured")
    u = urlsplit(endpoint(cfg["url"]))
    conn = (
        http.client.HTTPSConnection
        if u.scheme == "https"
        else http.client.HTTPConnection
    )(u.hostname, u.port, timeout=15)
    try:
        conn.request(
            "GET" if data is None else "POST",
            "/api/" + op,
            None if data is None else json.dumps(data),
            {
                "Authorization": "Bearer " + cfg["key"],
                "Content-Type": "application/json",
            },
        )
        r = conn.getresponse()
        if r.status != 200:
            raise HTTPException(
                r.status if 400 <= r.status < 600 else 502, "Connection rejected"
            )
        return json.load(r)
    except (OSError, ValueError, http.client.HTTPException):
        raise HTTPException(503, "Connection unavailable") from None
    finally:
        conn.close()


@router.get("/settings")
def settings(response: Response):
    response.headers["Cache-Control"] = "no-store"
    cfg = load()
    return dict(
        url=cfg.get("url", ""),
        name=cfg.get("name", ""),
        sync=cfg.get("sync", False),
        status=status,
    )


@router.post("/settings")
def configure(body: Settings):
    global status
    url = endpoint(body.url)
    name = body.name.strip()
    with lock:
        old = load()
        key = body.key.get_secret_value().strip()
        if not key and url == old.get("url"):
            key = old.get("key", "")
        if not re.fullmatch(r"[!-~]{12,512}", key) or not 1 <= len(name) <= 32:
            raise HTTPException(400, "Check credentials")
        cfg = dict(url=url, key=key, name=name, sync=body.sync)
        me = request("list", cfg=cfg)["me"]
        if me["name"] != name:
            request("name", {"name": name}, cfg)
        save(cfg)
        status = "대기 중" if body.sync else "꺼짐"
        wake.set()
    return True


@router.get("/list")
def listing(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return request("list")


@router.post("/{op}")
def action(op: str, body: dict, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if op not in {
        "read",
        "search",
        "branch",
        "fact",
        "project",
        "delete",
        "restore",
        "trash",
    }:
        raise HTTPException(404)
    result = request(op, body)
    if op != "branch":
        return result
    sid = result["local"]
    if not re.fullmatch(r"ccl_[0-9a-f]{18}", sid):
        raise HTTPException(502)
    try:
        from hermes_state import SessionDB

        with contextlib.closing(SessionDB()) as db:
            db.create_session(sid, "desktop")
            for m in result["messages"]:
                if m["role"] not in ("user", "assistant"):
                    raise ValueError
                db.append_message(sid, m["role"], m["body"])
            db.set_session_title(sid, result["title"])
    except Exception:
        sid = None
    return {"id": result["id"], "session": sid, "title": result["title"]}


def content(v):
    if not isinstance(v, str):
        return ""
    if v.startswith("["):
        try:
            return "\n".join(
                a.get("text", "")
                for a in json.loads(v)
                if isinstance(a, dict) and a.get("type") == "text"
            )
        except (ValueError, TypeError):
            return ""
    return v


def sync_once(cfg, seen):
    path = home / "state.db"
    if not path.is_file():
        return
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as d:
        for sid, title, mid in d.execute(
            """select s.id,s.title,max(m.id) from sessions s join messages m on s.id=m.session_id where m.role in ('user','assistant') and m.active=1 and m.content is not null group by s.id"""
        ).fetchall():
            if seen.get(sid) == mid:
                continue
            if cfg != load():
                return
            msgs = []
            for role, body, ts in d.execute(
                """select role,content,timestamp from messages where session_id=? and active=1 and role in ('user','assistant') and content is not null and _compressed_summary=0 order by id""",
                (sid,),
            ):
                body = content(body).strip()
                if body:
                    msgs.append(dict(role=role, body=body, ts=ts))
            if msgs:
                request(
                    "sync",
                    dict(
                        local=sid,
                        title=(title or msgs[0]["body"])[:72],
                        project="일반",
                        messages=msgs,
                    ),
                    cfg,
                )
                seen[sid] = mid


def worker():
    global status
    last = None
    seen = {}
    while True:
        try:
            cfg = load()
            if cfg != last:
                seen.clear()
                last = cfg
            if cfg.get("sync"):
                sync_once(cfg, seen)
                status = "동기화 정상"
            else:
                status = "꺼짐"
        except Exception:
            status = "동기화 실패"
        wake.wait(10)
        wake.clear()


if __name__ != "__main__":
    threading.Thread(target=worker, daemon=True, name="ccl-workspace-sync").start()
