"""Run on the server. Never pass the passphrase on the command line."""

import getpass, hashlib, os, secrets, sys, tempfile
from pathlib import Path


def verifier(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=67108864
    )
    return salt.hex() + ":" + digest.hex()


if __name__ == "__main__":
    secret = (
        getpass.getpass("Admin passphrase: ")
        if sys.stdin.isatty()
        else sys.stdin.readline().rstrip("\r\n")
    )
    if not secret:
        raise SystemExit("Empty passphrase")
    dest = Path("config/admin.hash")
    dest.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, mode="w", delete=False) as f:
        f.write(verifier(secret))
    os.replace(f.name, dest)
