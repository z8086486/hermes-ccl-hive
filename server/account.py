import hashlib
import os
import secrets
import sqlite3
import sys
import uuid
from pathlib import Path

os.umask(0o077)
Path("data/users").mkdir(parents=True, exist_ok=True)
for name in sys.argv[1:]:
    if not name.isalnum():
        raise ValueError("Use an alphanumeric label")
    key = secrets.token_urlsafe(40)
    with (Path("data/users") / (name + ".key")).open("x") as f:
        with sqlite3.connect(os.getenv("HIVE_DB", "data/shared/ccl.db")) as db:
            db.execute(
                "insert into users values(?,?,null)",
                (uuid.uuid4().hex, hashlib.sha256(key.encode()).hexdigest()),
            )
        cert = Path("config/tls/server.crt")
        if cert.is_file():
            import ssl

            key = (
                hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()
                + "."
                + key
            )
        f.write(key)
