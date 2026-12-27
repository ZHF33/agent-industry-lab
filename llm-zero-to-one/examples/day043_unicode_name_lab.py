"""Compare synthetic name strings canonically; never infer personal identity."""
import unicodedata

def checked_name(value):
    if not isinstance(value,str) or not value.strip() or len(value)>80:
        raise ValueError("name_text")
    if any(unicodedata.category(char)=="Cc" for char in value):
        raise ValueError("control_character")
    return value

def compare_names(left,right):
    left,right=checked_name(left),checked_name(right)
    normalized_left=unicodedata.normalize("NFC",left)
    normalized_right=unicodedata.normalize("NFC",right)
    return {"raw_left":left,"raw_right":right,
            "nfc_left":normalized_left,"nfc_right":normalized_right,
            "raw_equal":left==right,"nfc_equal":normalized_left==normalized_right,
            "identity_decision":"requires_verified_id",
            "unicode_version":unicodedata.unidata_version}

def main():
    cases=[
        ("accent","Jos\u00e9","Jose\u0301"),
        ("same_name","王伟","王伟"),
        ("width","Ａlex","Alex"),
        ("lookalike","\u0391lex","Alex"),
        ("space","王伟 ","王伟"),
        ("format_char","王伟\u200b","王伟"),
    ]
    for label,left,right in cases:
        result=compare_names(left,right)
        print(f'{label}: raw={result["raw_equal"]} nfc={result["nfc_equal"]} identity={result["identity_decision"]}')
    left,right=cases[0][1:]
    print("accent_lengths:",len(left),len(right))
    print("accent_utf8_bytes:",len(left.encode("utf-8")),len(right.encode("utf-8")))
    print("compat_width_equal:",unicodedata.normalize("NFKC",cases[2][1])==cases[2][2])
    print("compat_lookalike_equal:",unicodedata.normalize("NFKC",cases[3][1])==cases[3][2])
    try:
        compare_names(None,"王伟")
    except ValueError as error:
        print("missing:",str(error))

if __name__=="__main__":
    main()
