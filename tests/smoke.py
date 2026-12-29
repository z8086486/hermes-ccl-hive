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
            self.wfile.write(json.dumps({"me": {"name": "test"}}).encode())

    import secrets

    token = secrets.token_urlsafe(32)

    class Loopback(HTTPServer):
        def server_bind(self):
            from socketserver import TCPServer

            TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address

    with Loopback(("127.0.0.1", 0), Fake) as srv:
        threading.Thread(target=srv.handle_request, daemon=True).start()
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
        assert api.load()["url"] == url and not api.load()["sync"]
print("Install and settings OK")
