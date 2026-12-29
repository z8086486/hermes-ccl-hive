import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException, Response
from ruamel.yaml import YAML

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as t:
    profile = Path(t) / ".hermes"
    profile.mkdir()
    os.environ["HOME"] = os.environ["USERPROFILE"] = t
    os.environ["HERMES_HOME"] = str(profile)
    cfg = profile / "config.yaml"
    cfg.write_text("plugins:\n  enabled: [existing]\n")
    for i in range(2):
        subprocess.run([sys.executable, str(root / "plugin/install.py")], check=True)
    assert YAML().load(cfg)["plugins"]["enabled"] == ["existing", "ccl-workspace"]
    assert (profile / "desktop-plugins/ccl-workspace/plugin.js").exists()
    sys.path.insert(0, str(profile / "plugins/ccl-workspace/dashboard"))
    with patch.object(threading.Thread, "start"):
        import plugin_api as api

    class Fake(BaseHTTPRequestHandler):
        def do_GET(self):
            assert self.headers["Authorization"] == "Bearer " + token
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"me": {"name": "test", "id": "u1"}}).encode())

        def do_POST(self):
            assert self.path == "/api/profile"
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"admin": False, "model": "fake"}).encode())

    import secrets

    token = secrets.token_urlsafe(32)

    class Loopback(HTTPServer):
        def server_bind(self):
            from socketserver import TCPServer

            TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address

    with Loopback(("127.0.0.1", 0), Fake) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:" + str(srv.server_port)
        assert api.configure(api.Settings(url=url, name="test", key=token))
        assert token not in json.dumps(api.settings(Response()))
        for invalid in [
            "http://example.org",
            "https://example.org",
            "https://user@example.org",
        ]:
            try:
                api.configure(api.Settings(url=invalid, name="test"))
            except HTTPException as e:
                assert e.status_code == 400
            else:
                raise AssertionError
        assert api.load()["url"] == url and api.load()["sync"]
        srv.shutdown()
    import sqlite3, contextlib

    cfg = api.load()
    with contextlib.closing(sqlite3.connect(profile / "state.db")) as db, db:
        db.executescript("""create table sessions(id,title,started_at);
        create table messages(session_id,id,role,content,timestamp,active,_compressed_summary);""")
        for i, sid in enumerate(["old", "new"]):
            db.execute(
                "insert into sessions values(?,?,?)",
                (sid, sid, cfg["since"] + 2 * i - 1),
            )
            db.execute(
                "insert into messages values(?,1,'user','message',1,1,0)", (sid,)
            )
    with patch.object(api, "request", return_value="cid") as send:
        api.sync_once(cfg, {})
        assert send.call_count == 1 and send.call_args.args[1]["local"] == "new"
        with contextlib.closing(sqlite3.connect(profile / "state.db")) as db, db:
            for sid in ("empty", "live", "deleted", "restricted"):
                db.execute("insert into sessions values(?,?,0)", (sid, sid))
        remote = {
            "mine": [
                {"local": s, "id": "c" + s} for s in ("live", "deleted", "restricted")
            ],
            "chats": [{"id": "clive"}],
        }

        def respond(op, *args, **kwargs):
            return {"list": remote, "trash": [{"id": "cdeleted"}], "sync": "cid"}[op]

        send.side_effect = respond
        states = {x["id"]: x["state"] for x in api.action("history", {}, Response())}
        assert states == dict(
            old="private",
            new="pending",
            live="shared",
            deleted="deleted",
            restricted="restricted",
            empty="empty",
        )
        for sid in states.keys() - {"old"}:
            try:
                api.action("share", {"id": sid}, Response())
            except HTTPException as e:
                assert e.status_code == 404
            else:
                raise AssertionError
        assert api.action("share", {"id": "old"}, Response()) == "cid"
        remote["mine"].append({"local": "old", "id": "cid"})
        remote["chats"].append({"id": "cid"})
        assert (
            next(x for x in api.history(api.load()) if x["id"] == "old")["state"]
            == "shared"
        )
    import runpy

    hook = runpy.run_path(str(profile / "plugins/ccl-workspace/__init__.py"))[
        "on_delete"
    ]
    hook("old", "archive")
    with patch.object(api, "request") as send:
        api.flush_deletions(api.load())
        send.assert_not_called()
    hook("old", "delete", ["old", "unknown"])
    local = api.load()
    with patch.object(api, "request", side_effect=OSError):
        try:
            api.flush_deletions(local)
        except OSError:
            pass
        else:
            raise AssertionError
    with patch.object(api, "request", return_value=remote) as send:
        api.flush_deletions(dict(local, uid="different"))
        send.assert_not_called()
        api.flush_deletions(local)
        send.assert_called_with("delete", dict(id="cid"), local)
        send.reset_mock()
        api.flush_deletions(local)
        send.assert_not_called()
    api.relay.shutdown()
    api.relay.server_close()
print("Install and settings OK")
