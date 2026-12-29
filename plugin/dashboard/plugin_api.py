"""Hermes gateway adapter. Only authenticated Hermes routes can use the stored key."""

import contextlib, time, secrets, hashlib, ssl, io, shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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
    admin: bool = False
    password: SecretStr = SecretStr("")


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


def connection(cfg, timeout):
    u = urlsplit(endpoint(cfg["url"]))
    if u.scheme == "http":
        return http.client.HTTPConnection(u.hostname, u.port, timeout=timeout)
    if not cfg.get("pin"):
        return http.client.HTTPSConnection(u.hostname, u.port, timeout=timeout)

    class Pinned(http.client.HTTPSConnection):
        def connect(self):
            super().connect()
            actual = hashlib.sha256(self.sock.getpeercert(binary_form=True)).hexdigest()
            if not secrets.compare_digest(actual, cfg["pin"]):
                self.close()
                raise ssl.SSLError("Server fingerprint mismatch")

    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return Pinned(u.hostname, u.port, timeout=timeout, context=ctx)


def request(op, data=None, cfg=None):
    cfg = cfg or load()
    if not cfg:
        raise HTTPException(409, "Not configured")
    conn = connection(cfg, 15)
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
        admin=cfg.get("admin", False),
        invited=(folder / "invite.key").is_file(),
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
        pin = ""
        if not key and url == old.get("url"):
            key = old["key"]
            pin = old.get("pin", "")
        elif not key and not old and (folder / "invite.key").is_file():
            key = (folder / "invite.key").read_text().strip()
        if "." in key:
            pin, key = key.split(".", 1)
            if not re.fullmatch("[0-9a-f]{64}", pin) or not url.startswith("https://"):
                raise HTTPException(400)
        if not re.fullmatch(r"[!-~]{12,512}", key) or not 1 <= len(name) <= 32:
            raise HTTPException(400)
        cfg = dict(url=url, key=key, name=name, pin=pin)
        remote = request("list", cfg=cfg)
        profile = request(
            "profile",
            dict(
                name=name, admin=body.admin, password=body.password.get_secret_value()
            ),
            cfg,
        )
        same = key == old.get("key") and url == old.get("url")
        cfg.update(
            admin=profile["admin"],
            sync=True,
            since=old.get("since", time.time()) if same else time.time(),
            shared=old.get("shared", []) if same else [],
            uid=remote["me"]["id"],
        )
        cfg["shared"] = list(
            set(cfg["shared"]) | {x["local"] for x in remote.get("mine", [])}
        )
        cfg["model"] = profile["model"]
        cfg["proxy_key"] = old.get("proxy_key") or secrets.token_urlsafe(32)
        provider(cfg)
        save(cfg)
        status = "대기 중"
        wake.set()
    return True


@router.get("/list")
def listing(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return request("list")


@router.post("/{op}")
def action(op: str, body: dict, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if op in ("history", "share"):
        with lock:
            cfg = load()
            if "since" not in cfg:
                raise HTTPException(409)
            items = history(cfg)
            if op == "history":
                return items
            sid = body.get("id")
            if not any(x["id"] == sid and x["state"] == "private" for x in items):
                raise HTTPException(404)
            cid = sync_once(cfg, {}, sid)
            cfg["shared"].append(sid)
            save(cfg)
            return cid
    if op not in {
        "read",
        "search",
        "branch",
        "fact",
        "project",
        "delete",
        "restore",
        "purge",
        "batch",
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


def history(cfg):
    if not (home / "state.db").exists():
        return []
    with contextlib.closing(
        sqlite3.connect((home / "state.db").as_uri() + "?mode=ro", uri=True)
    ) as d:
        sessions = d.execute(
            "select id,title,started_at from sessions order by started_at desc"
        ).fetchall()
        if not sessions:
            return []
        remote = request("list", cfg=cfg)
        mine = {x["local"]: x["id"] for x in remote["mine"]}
        purged = set(remote.get("purged", []))
        live = {x["id"] for x in remote["chats"]}
        restorable = (
            {x["id"] for x in request("trash", {}, cfg)}
            if set(mine.values()) - live
            else set()
        )
        items = []
        for sid, title, ts in sessions:
            cid = mine.get(sid)
            if sid in purged:
                state = "purged"
            elif cid in live:
                state = "shared"
            elif cid in restorable:
                state = "deleted"
            elif cid:
                state = "restricted"
            elif not any(
                content(row[0]).strip()
                for row in d.execute(
                    """select content from messages where session_id=? and active=1
                and role in ('user','assistant') and content is not null and _compressed_summary=0""",
                    (sid,),
                )
            ):
                state = "empty"
            elif ts >= cfg["since"] or sid in cfg["shared"]:
                state = "pending"
            else:
                state = "private"
            items.append(
                dict(
                    id=sid, title=title or "제목 없는 대화", ts=ts, state=state, cid=cid
                )
            )
        return items


def sync_once(cfg, seen, only=None):
    path = home / "state.db"
    if not path.is_file():
        return
    with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as d:
        for sid, title, mid, started in d.execute(
            """select s.id,s.title,max(m.id),s.started_at from sessions s join messages m on s.id=m.session_id where m.role in ('user','assistant') and m.active=1 and m.content is not null group by s.id"""
        ).fetchall():
            if only is not None:
                if only != sid:
                    continue
            elif started < cfg["since"] and sid not in cfg["shared"]:
                continue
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
                result = request(
                    "sync",
                    dict(
                        local=sid,
                        title=(title or msgs[0]["body"])[:72],
                        project="일반",
                        messages=msgs,
                    ),
                    cfg,
                )
                if only and not result:
                    raise HTTPException(409)
                seen[sid] = mid
                if only:
                    return result
    if only:
        raise HTTPException(404)


def flush_deletions(cfg):
    scope = hashlib.sha256((cfg["url"] + "\n" + cfg["uid"]).encode()).hexdigest()
    queue = folder / "deletions" / scope
    pending = list(queue.glob("*.json"))
    if not pending:
        return
    # Match only the current account's live chats. Never send private session IDs.
    remote = request("list", cfg=cfg)
    live = {x["id"] for x in remote["chats"]}
    mine = {x["local"]: x["id"] for x in remote["mine"] if x["id"] in live}
    for path in pending:
        for sid in json.loads(path.read_text(encoding="utf8")):
            cid = mine.pop(sid, None)
            if cid:
                request("delete", dict(id=cid), cfg)
        path.unlink(missing_ok=True)


def worker():
    global status
    last = None
    seen = {}
    next_scan = 0
    while True:
        try:
            cfg = load()
            if cfg != last:
                seen.clear()
                last = cfg
                next_scan = 0
            if cfg.get("sync") and "since" in cfg:
                flush_deletions(cfg)
                if time.monotonic() >= next_scan:
                    sync_once(cfg, seen)
                    next_scan = time.monotonic() + 10
                status = "동기화 정상"
            else:
                status = "꺼짐"
        except Exception:
            status = "동기화 실패"
        wake.wait(1)
        wake.clear()


class ModelRelay(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def forward(self):
        cfg = load()
        if (
            self.path not in ("/v1/models", "/v1/chat/completions")
            or not cfg.get("proxy_key")
            or not secrets.compare_digest(
                self.headers.get("Authorization", ""), "Bearer " + cfg["proxy_key"]
            )
        ):
            return self.send_error(403)
        conn = connection(cfg, 1800)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 <= size <= 16000000:
                return self.send_error(413)
            conn.request(
                self.command,
                self.path,
                self.rfile.read(size) if size else None,
                {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + cfg["key"],
                },
            )
            res = conn.getresponse()
            self.send_response(res.status)
            self.send_header(
                "Content-Type", res.getheader("Content-Type", "application/json")
            )
            self.end_headers()
            while chunk := res.read1(16384):
                self.wfile.write(chunk)
        except (OSError, http.client.HTTPException):
            self.close_connection = True
        finally:
            conn.close()

    do_POST = do_GET = forward


relay = None


def listen(port):
    global relay
    if relay is None:
        relay = ThreadingHTTPServer(("127.0.0.1", port), ModelRelay)
        threading.Thread(target=relay.serve_forever, daemon=True).start()
    return relay.server_port


def provider(cfg):
    from ruamel.yaml import YAML

    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    yaml = YAML()
    yaml.preserve_quotes = True
    path = home / "config.yaml"
    doc = yaml.load(path.read_text(encoding="utf8"))
    cfg["port"] = listen(load().get("port", 0))
    url = "http://127.0.0.1:" + str(cfg["port"]) + "/v1"
    model = cfg["model"]
    if not re.fullmatch(r"[a-zA-Z0-9._/-]{1,160}", model):
        raise HTTPException(400)
    name = "ccl-hive"
    opts = dict(base_url=url, api_mode="chat_completions", key_env="HIVE_LOCAL_TOKEN")
    doc.setdefault("providers", {})[name] = dict(
        name="CCL Hive",
        model=model,
        discover_models=False,
        models={model: dict(context_length=102400)},
        context_length=102400,
        **opts,
    )
    doc["model"] = dict(default=model, provider=name, **opts)
    out = io.StringIO()
    yaml.dump(doc, out)
    env = home / ".env"
    old = env.read_text(encoding="utf8") if env.exists() else ""
    for file, value in (
        (
            env,
            re.sub(r"(?m)^HIVE_LOCAL_TOKEN=.*\n?", "", old).rstrip()
            + "\nHIVE_LOCAL_TOKEN="
            + cfg["proxy_key"]
            + "\n",
        ),
        (path, out.getvalue()),
    ):
        if file.exists() and not (folder / (file.name + ".before")).exists():
            shutil.copy2(file, folder / (file.name + ".before"))
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf8", dir=home, delete=False
        ) as f:
            f.write(value)
        os.replace(f.name, file)


if __name__ != "__main__":
    if load().get("port"):
        try:
            listen(load()["port"])
        except OSError:
            status = "모델 연결 포트 사용 중"

    threading.Thread(target=worker, daemon=True, name="ccl-workspace-sync").start()
