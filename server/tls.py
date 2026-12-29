"""Loopback TLS listener behind the site's TCP forwarder."""

import os
from pathlib import Path
import uvicorn

if __name__ == "__main__":
    cert = Path(os.environ.get("HIVE_TLS_DIR", "config/tls"))
    uvicorn.run(
        "app.main:app" if Path("app/main.py").exists() else "server.main:app",
        host="127.0.0.1",
        port=int(os.environ.get("HIVE_TLS_PORT", "18465")),
        ssl_keyfile=str(cert / "server.key"),
        ssl_certfile=str(cert / "server.crt"),
        access_log=False,
        limit_concurrency=48,
    )
