"""Read a small synthetic UTF-8 text file beside this script."""
from pathlib import Path
import sys


if __name__ == "__main__":
    name = "day031_missing.txt" if sys.argv[1:] == ["--missing"] else "day031_input.txt"
    path = Path(__file__).with_name(name)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print("missing_input")
    except UnicodeDecodeError:
        print("invalid_utf8")
    else:
        print("characters", len(text))
        print("lines", len(text.splitlines()))
        print(text, end="")
