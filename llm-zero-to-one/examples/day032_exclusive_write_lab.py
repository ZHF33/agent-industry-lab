"""Create one synthetic report at an explicitly chosen new path."""
import argparse
from pathlib import Path


def create_report(path):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write("缺号 101、104\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        create_report(args.out)
    except FileExistsError:
        print("already_exists")
        raise SystemExit(2)
    else:
        print("created")
