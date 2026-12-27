"""Explicit string cleaning with raw values retained; no files or network."""
import re
import unicodedata

LABEL=re.compile(r"LOT-[0-9]{4}-[0-9]{3}")

def clean_label(value):
    if not isinstance(value,str) or len(value)>80:
        raise ValueError("text")
    candidate=value.strip(" \t\r\n")
    if LABEL.fullmatch(candidate) is None:
        raise ValueError("shape")
    return {"raw":value,"candidate":candidate,"changed":candidate!=value}

def clean_note(value):
    if not isinstance(value,str) or len(value)>200:
        raise ValueError("text")
    return " ".join(value.split())

def main():
    cases=[
        ("padded"," \tLOT-2026-007\r\n"),
        ("plain","LOT-2026-007"),
        ("internal_space","LOT-2026-0 07"),
        ("fullwidth","ＬＯＴ－２０２６－００７"),
        ("blank"," \t"),
        ("null",None),
    ]
    for label,text in cases:
        try:
            report=clean_label(text)
        except ValueError as error:
            print(label+": rejected "+str(error))
        else:
            print(label+": "+report["candidate"]+" changed="+str(report["changed"]))
    report=clean_label(cases[0][1])
    print("idempotent:",clean_label(report["candidate"])["candidate"]==report["candidate"])
    print("raw_retained:",report["raw"]==cases[0][1])
    note="  first\tpart\nsecond  "
    print("note:",clean_note(note))
    print("strip_chars:","TOTAL".strip("LOT-"))
    print("remove_prefix:","TOTAL".removeprefix("LOT-"))
    decomposed="e\u0301"
    print("nfc_lengths:",len(decomposed),len(unicodedata.normalize("NFC",decomposed)))
    print("compatibility_demo:",unicodedata.normalize("NFKC",cases[3][1]))

if __name__=="__main__":
    main()
