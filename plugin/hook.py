"""Record committed local deletions without doing network I/O in Hermes."""

import hashlib
import json
import os
import tempfile
from pathlib import Path


def on_delete(session_id, reason, deleted_ids=None, **_):
    if reason != "delete":
        return
    folder = Path(__file__).resolve().parents[2] / "plugin-data" / "ccl-workspace"
    config = folder / "connection.json"
    if not config.exists():
        return
    cfg = json.loads(config.read_text(encoding="utf8"))
    if not cfg.get("uid") or not cfg.get("sync"):
        return
    scope = hashlib.sha256((cfg["url"] + "\n" + cfg["uid"]).encode()).hexdigest()
    queue = folder / "deletions" / scope
    queue.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(
        dir=queue, mode="w", delete=False, encoding="utf8"
    ) as f:
        json.dump(deleted_ids or [session_id], f)
    os.replace(f.name, f.name + ".json")


def register(ctx):
    ctx.register_hook("on_session_delete", on_delete)
