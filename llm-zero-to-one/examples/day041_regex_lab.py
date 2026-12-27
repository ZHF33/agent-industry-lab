"""Bounded synthetic lot-label syntax and semantics; no files or network."""
import re

PATTERN=re.compile(r"LOT-(?P<year>[0-9]{4})-(?P<serial>[0-9]{3})")

def parse_label(value):
    if not isinstance(value,str) or len(value)>40:
        raise ValueError("text")
    match=PATTERN.fullmatch(value)
    if match is None:
        raise ValueError("shape")
    year=int(match.group("year"))
    serial=match.group("serial")
    if not 2000 <= year <= 2100 or int(serial)==0:
        raise ValueError("business_range")
    return {"year":year,"serial":serial}

def main():
    cases=[
        ("valid","LOT-2026-007"),
        ("surrounding","note LOT-2026-007 done"),
        ("suffix","LOT-2026-007\n"),
        ("unicode_digits","LOT-2026-٠٠٧"),
        ("short_serial","LOT-2026-07"),
        ("lowercase","lot-2026-007"),
        ("year_range","LOT-9999-007"),
        ("zero_serial","LOT-2026-000"),
        ("nontext",None),
    ]
    for label,text in cases:
        try:
            parsed=parse_label(text)
        except ValueError as error:
            print(label+": rejected "+str(error))
        else:
            print(f'{label}: year={parsed["year"]} serial={parsed["serial"]}')
    text="note LOT-2026-007 done"
    print("search:",PATTERN.search(text) is not None)
    print("fullmatch:",PATTERN.fullmatch(text) is not None)
    print("unicode_decimal:",re.fullmatch(r"\d{3}","٠٠٧") is not None)
    print("ascii_decimal:",re.fullmatch(r"[0-9]{3}","٠٠٧") is not None)

if __name__=="__main__":
    main()
