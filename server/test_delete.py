import contextlib
import json
import os
import tempfile
from types import SimpleNamespace

with tempfile.TemporaryDirectory() as t, contextlib.chdir(t):
    os.environ.pop("HIVE_DB", None)
    os.makedirs("data/shared")
    os.environ.update(LLM_MODEL="x", LLM_BASE_URL="x")
    import main as s

    a, b = [SimpleNamespace(state=SimpleNamespace(user={"id": i})) for i in "ab"]
    with contextlib.closing(s.db()) as d, d:
        for i in "ab":
            d.execute("insert into users values(?,?,?)", (i, i, i))
    payload = dict(
        local="s",
        title="t",
        project="p",
        messages=[dict(role="user", body=x, ts=1) for x in ["first", "special123"]],
    )
    cid = s.api("sync", payload, a)

    def call(op, u=a, **kw):
        return s.api(op, dict(id=cid, point=0, **kw), u)

    child = call("branch", b)["id"]
    call("fact", b, body="special123")
    with contextlib.closing(s.db()) as d, d:
        d.execute(
            "insert into refs values(?,?,?)",
            ("b", 1, json.dumps([dict(cid=cid), dict(cid=child)])),
        )
    assert len(s.retrieve("special123?"))

    def denied(op, status):
        try:
            call(op, b)
        except s.HTTPException as e:
            assert e.status_code == status
            return
        raise AssertionError

    denied("delete", 403)
    call("delete")
    assert not s.api("sync", payload, a)
    for op in ["branch", "read", "fact"]:
        denied(op, 404)
    denied("restore", 403)
    data = s.listing(b)
    assert (
        len(data["chats"]) == 1
        and not data["facts"]
        and cid not in data["refs"][0]["sources"]
    )
    assert not call("search", q="special123") and not s.retrieve("special123?")
    assert not s.trash(b) and len(s.trash(a)) == 1
    call("restore")
    assert len(call("read")) == 2 and len(s.listing(b)["facts"]) == 1 and not s.trash(a)
    import secrets
    from set_admin import verifier
    from pathlib import Path

    secret = secrets.token_hex(18)
    Path("config").mkdir()
    Path("config/admin.hash").write_text(verifier(secret))

    def role(pw):
        return s.profile(b, dict(name="second", admin=True, password=pw))

    try:
        role("incorrect")
    except s.HTTPException as e:
        assert e.status_code == 403
    else:
        raise AssertionError
    denied("delete", 403)
    assert role(secret)["admin"]
    call("delete", b)
    try:
        call("restore", a)
    except s.HTTPException as e:
        assert e.status_code == 403
    else:
        raise AssertionError
    call("restore", b)
    s.profile(b, dict(name="second"))
    denied("delete", 403)
    print("PASS")
