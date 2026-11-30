"""Read-only existence and file-kind observations for three synthetic paths."""
import stat
from pathlib import Path

BASE = Path(__file__).resolve().parent

def probe(path):
    # exists() is an observation, never permission for subsequent I/O.
    try:
        observed_exists = path.exists()
        mode = path.stat().st_mode
        kind = "file" if stat.S_ISREG(mode) else "directory" if stat.S_ISDIR(mode) else "other"
        return observed_exists, kind
    except FileNotFoundError:
        return False, "missing"
    except PermissionError:
        return None, "permission-denied"
    except OSError:
        return None, "unavailable"

def main():
    for label, path in [
        ("text", BASE / "day031_input.txt"),
        ("folder", BASE),
        ("absent", BASE / "__day033_missing_demo__"),
    ]:
        exists, kind = probe(path)
        print(f"{label}: exists={exists} kind={kind}")

if __name__ == "__main__":
    main()
