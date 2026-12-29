import hashlib
import sys
import zipfile
from pathlib import Path

platform = sys.argv[1]
files = [
    "plugin/plugin.js",
    "plugin/dashboard/plugin_api.py",
    "plugin/dashboard/manifest.json",
    "plugin/install.py",
    "plugin/hook.py",
    "README.md",
    "assets/hive.png",
    "assets/connect.png",
    "assets/admin.png",
    "server/README.md",
]
if platform == "macOS":
    files += ["plugin/install.command"]
elif platform == "Windows":
    files += ["build/Install-Hive.exe"]
else:
    raise SystemExit("Unknown OS")
out = Path("dist") / f"hermes-ccl-hive-{platform}.zip"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(f, f if f.startswith(("assets/", "server/")) else f.split("/", 1)[-1])
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    if platform == "macOS":
        assert z.getinfo("install.command").external_attr >> 16 & 0o111
out.with_suffix(".zip.sha256").write_text(
    hashlib.sha256(out.read_bytes()).hexdigest() + "  " + out.name + "\n", newline="\n"
)
