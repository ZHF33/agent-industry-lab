"""Classify distinct synthetic absent/null/empty/zero/false states without coercion."""
MISSING = object()

def classify(record, key):
    value = record.get(key, MISSING)
    if value is MISSING:
        return "missing"
    if value is None:
        return "null"
    if isinstance(value, str):
        if value == "":
            return "empty_text"
        if value.strip() == "":
            return "whitespace_text"
        return "text"
    if type(value) is bool:
        return "boolean"
    if type(value) in (int, float):
        return "number"
    return "other"

def main():
    cases = [
        ("missing", {}),
        ("null", {"value":None}),
        ("empty", {"value":""}),
        ("spaces", {"value":"  "}),
        ("zero", {"value":0}),
        ("false", {"value":False}),
        ("text", {"value":"0"}),
    ]
    for label, record in cases:
        print(f"{label}: {classify(record, 'value')}")

if __name__ == "__main__":
    main()
