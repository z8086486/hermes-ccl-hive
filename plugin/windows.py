import runpy
from pathlib import Path

if __name__ == "__main__":
    try:
        runpy.run_path(str(Path(__file__).with_name("install.py")))
        print("Restart Hermes Desktop and the gateway.")
    finally:
        input("Press Enter to exit.")
