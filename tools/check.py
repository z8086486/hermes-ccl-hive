"""Reject common deployment-only files, non-loopback IPv4 and key material."""

import ipaddress
import re
import subprocess
import sys
from pathlib import Path

failed = False
for f in subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"):
    if not f:
        continue
    p = Path(f)
    if (
        f in {"assets/hive.png", "assets/connect.png", "assets/admin.png"}
        and not p.is_symlink()
        and p.read_bytes().startswith(b"\x89PNG")
    ):
        continue
    if not p.is_file():
        continue
    if (
        p.is_symlink()
        or p.suffix not in {".md", ".command", ".js", ".py", ".json", ".yml", ".txt"}
        and f != ".gitignore"
    ):
        print("Unexpected file", f)
        failed = True
        continue
    text = p.read_text(encoding="utf8")
    for n, line in enumerate(text.splitlines(), 1):
        ips = re.findall(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])", line)
        if any(not ipaddress.ip_address(ip).is_loopback for ip in ips) or re.search(
            r"/(?:Users|home)/[\w.-]+|-----BEGIN [ A-Z]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_)[a-zA-Z0-9_]{20,}|[A-Za-z0-9_-]{54,}",
            line,
        ):
            print("Check sensitive value", f, n)
            failed = True
sys.exit(int(failed))
