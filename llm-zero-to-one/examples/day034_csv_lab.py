"""Read three synthetic CSV records; fail on malformed or ambiguous rows."""
import csv
from pathlib import Path

PATH = Path(__file__).with_name("day034_pressure.csv")
FIELDS = ["system_id", "pressure_kpa", "note"]

def read_rows(path):
    result = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("Expected exact unique headers: system_id,pressure_kpa,note")
        for record, row in enumerate(reader, 1):
            if record > 1000 or None in row or any(value is None for value in row.values()):
                raise ValueError(f"Record {record}: wrong column count or excessive rows")
            text = row["pressure_kpa"]
            if not (1 <= len(text) <= 4 and text.isascii() and text.isdecimal()):
                raise ValueError(f"Record {record}: integer pressure text required")
            if len(text) > 1 and text.startswith("0"):
                raise ValueError(f"Record {record}: no leading zero")
            pressure = int(text)
            if pressure > 2000 or row["system_id"] != "AIR-DEMO-A":
                raise ValueError(f"Record {record}: pressure or system out of scope")
            note = row["note"]
            if not note.strip() or len(note) > 200:
                raise ValueError(f"Record {record}: nonempty note up to 200 characters required")
            result.append({"system_id": row["system_id"], "pressure_kpa": pressure, "note": note})
    if not result:
        raise ValueError("Expected at least one data record")
    return result

def main():
    try:
        rows = read_rows(PATH)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        raise SystemExit(f"CSV rejected: {error}") from error
    for row in rows:
        print(f'{row["system_id"]}: {row["pressure_kpa"]} kPa | {row["note"]}')
    print("records:", len(rows))

if __name__ == "__main__":
    main()
