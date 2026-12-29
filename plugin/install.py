import os
import shutil
import tempfile
import time
from io import StringIO
from pathlib import Path

from ruamel.yaml import YAML

os.umask(0o077)
source = Path(__file__).resolve().parent
home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
app = home / "backups" / "ccl-workspace"
if not (home / "config.yaml").is_file():
    raise SystemExit("Hermes Agent Desktop을 먼저 시작해 기본 프로필을 만들어 주세요.")
app.mkdir(parents=True, exist_ok=True)
name = "ccl-workspace"
config = home / "config.yaml"
yaml = YAML()
yaml.preserve_quotes = True
yaml.indent(mapping=2, sequence=4, offset=2)
doc = yaml.load(config.read_text(encoding="utf-8")) or {}
if doc.get("plugins") is None:
    doc["plugins"] = {}
plugins = doc.setdefault("plugins", {})
if name in (plugins.get("disabled") or []):
    raise SystemExit("설정에서 CCL 플러그인 비활성화를 해제하세요.")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, path)


for file in ["manifest.json", "plugin_api.py"]:
    write(
        home / "plugins" / name / "dashboard" / file,
        (source / "dashboard" / file).read_bytes(),
    )
write(home / "plugins" / name / "__init__.py", (source / "hook.py").read_bytes())
write(
    home / "plugins" / name / "plugin.yaml",
    b"name: ccl-workspace\nversion: 1.3.2\ndescription: CCL Workspace session lifecycle\nprovides_hooks: [on_session_delete]\n",
)
if name not in (plugins.get("enabled") or []):
    if not plugins.get("enabled"):
        plugins["enabled"] = []
    plugins["enabled"].append(name)
    out = StringIO()
    yaml.dump(doc, out)
    assert yaml.load(out.getvalue()) == doc
    shutil.copy2(
        config, app / ("config-before-plugin-" + str(time.time_ns()) + ".yaml")
    )
    write(config, out.getvalue().encode())
write(
    home / "desktop-plugins" / name / "plugin.js", (source / "plugin.js").read_bytes()
)
print("CCL Workspace 설치 완료")
# A separately delivered per-device invitation may sit beside the installer.
import sys

base = Path(sys.executable).parent if getattr(sys, "frozen", False) else source
invite = base / "invite.key"
private = home / "plugin-data" / name
if invite.is_file() and not (private / "connection.json").exists():
    write(private / "invite.key", invite.read_bytes())
