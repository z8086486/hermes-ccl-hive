import sys
import runpy
from pathlib import Path

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        runpy.run_path(str(Path(__file__).with_name("install.py")))
        print("Restart Hermes Desktop and the gateway.")
    finally:
        input("Press Enter to exit.")
