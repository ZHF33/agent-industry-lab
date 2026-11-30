"""Canonical local dates; no model, network, timezone guess or file writes."""
import re
from datetime import date, timedelta

def parse_local_date(value):
    if not isinstance(value,str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value) is None:
        raise ValueError("format")
    try:
        result=date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("calendar") from error
    if not 2000 <= result.year <= 2100:
        raise ValueError("year_range")
    return result

def main():
    samples=["2024-02-29","2023-02-29","2026-02-30","20261129",
             "2026-W48-7","2026-11-29"," 2026-11-29","2026-11-29T00:00:00Z",None,"1900-01-01"]
    for value in samples:
        try:
            parsed=parse_local_date(value)
            print(repr(value),"->",parsed.isoformat())
        except ValueError as error:
            print(repr(value),"-> rejected:",str(error))
    start=parse_local_date("2026-11-29")
    end=parse_local_date("2026-12-01")
    print("natural_days:",(end-start).days)
    print("next_date:",(start+timedelta(days=1)).isoformat())

if __name__=="__main__":
    main()
