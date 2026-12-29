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
    b.state.user["admin"] = True
    call("delete", b)
    try:
        call("restore", a)
    except s.HTTPException as e:
        assert e.status_code == 403
    else:
        raise AssertionError
    call("restore", b)

    def batch(ids, op, actor):
        return s.api("batch", dict(ids=ids, action=op, confirm=len(ids)), actor)

    def refuse(ids, op, actor, status):
        try:
            batch(ids, op, actor)
        except s.HTTPException as e:
            assert e.status_code == status
        else:
            raise AssertionError

    pair = [s.api("sync", dict(payload, local=str(i)), a) for i in range(2)]
    refuse([pair[0], child], "delete", a, 403)
    assert not s.trash(a)
    assert batch(pair, "delete", a) == 2 and len(s.trash(a)) == 2
    refuse(pair, "purge", a, 403)
    assert batch(pair, "restore", a) == 2 and not s.trash(a)
    refuse(pair, "purge", b, 404)
    assert batch(pair, "delete", b) == 2 and len(s.trash(b)) == 2
    assert batch(pair, "purge", b) == 2 and not s.trash(b)
    call("delete")
    call("purge", b, confirm=cid)
    assert not s.api("sync", payload, a)
    assert not s.trash(b)
    assert "s" in s.listing(a)["purged"]
    assert s.api("read", dict(id=child), b)
    with contextlib.closing(s.db()) as d:
        for table in ("msgs", "facts", "trash", "moderated"):
            assert not d.execute(
                f"select 1 from {table} where cid=?", (cid,)
            ).fetchone()
        assert not d.execute(
            "select 1 from refs where instr(sources,?)", (cid,)
        ).fetchone()
    remaining = s.api(
        "sync",
        dict(
            payload,
            local="t",
            messages=[
                dict(
                    role="user", body="가상 프로젝트 Demo77 검토는 수요일입니다.", ts=1
                ),
                dict(role="assistant", body="Demo77 and OtherOps", ts=2),
                dict(role="user", body="OtherOps가 뭐였지?", ts=3),
            ],
        ),
        a,
    )
    assert s.retrieve("가상 프로젝트는 언제 검토하지?")
    assert not s.retrieve("OtherOps가 뭐였지?")
    assert not s.retrieve("Demo77에서 거론된거 맞아?", {"demo77", "otherops"})
    import asyncio

    async def tokens():
        for t in ("답변 [C", "CL 출처 · bad · 2]", "입니다.", None):
            yield "data: " + json.dumps(
                dict(
                    choices=[
                        dict(
                            index=0,
                            delta=dict(content=t),
                            finish_reason="stop" if t is None else None,
                        )
                    ]
                )
            )

    async def stream():
        return "".join(
            [
                json.loads(line[6:])["choices"][0]["delta"]["content"]
                async for line in s.cite_stream(tokens(), [dict(cid="ok", seq=1)])
            ]
        )

    assert asyncio.run(stream()) == "답변 입니다.\n\n[CCL 검색 자료 · ok · 1]"
    s.profile(b, dict(name="second"))
    b.state.user["admin"] = False
    refuse([remaining], "delete", b, 403)
    print("PASS")
