"""Normalize explicit fixed-offset timestamps; no timezone guessing or network."""
import re
from datetime import datetime, timezone

PATTERN=r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})"

def to_utc(value):
    if not isinstance(value,str) or re.fullmatch(PATTERN,value) is None:
        raise ValueError("format")
    if value.endswith("-00:00"):
        raise ValueError("unknown_offset")
    if not value.endswith("Z"):
        hours,minutes=int(value[-5:-3]),int(value[-2:])
        if hours>14 or minutes>59 or (hours==14 and minutes!=0):
            raise ValueError("offset_range")
    try:
        parsed=datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError("calendar_or_clock") from error
    if not 2000 <= parsed.year <= 2100:
        raise ValueError("year_range")
    return parsed.astimezone(timezone.utc)

def main():
    cases=[
        ("east","2026-11-30T20:30:00+08:00"),
        ("west","2026-11-30T07:30:00-05:00"),
        ("utc","2026-11-30T12:30:00Z"),
        ("naive","2026-11-30T12:30:00"),
        ("date_only","2026-11-30"),
        ("invalid_day","2026-02-30T12:30:00Z"),
        ("unknown_offset","2026-11-30T12:30:00-00:00"),
        ("wide_offset","2026-11-30T12:30:00+14:30"),
    ]
    for label,text in cases:
        try:
            result=to_utc(text)
        except ValueError as error:
            print(label+": rejected "+str(error))
        else:
            print(label+": "+result.isoformat())
    print("same_instant:",to_utc(cases[0][1])==to_utc(cases[1][1]))
    age=to_utc("2026-11-30T12:31:00Z")-to_utc(cases[0][1])
    print("age_seconds:",int(age.total_seconds()))
    first=to_utc("2026-11-01T01:30:00-04:00")
    second=to_utc("2026-11-01T01:30:00-05:00")
    print("same_clock_gap_seconds:",int((second-first).total_seconds()))

if __name__=="__main__":
    main()
