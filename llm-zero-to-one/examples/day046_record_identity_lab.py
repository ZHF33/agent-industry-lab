"""Manual record identity lesson; fixed synthetic fixtures, no database or network."""
import re
import uuid

ID_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
ID_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"

def new_record_id():
    """Call once when creating a new record; not invoked by this fixed-output lab."""
    return str(uuid.uuid4())

def record_key(row):
    if not isinstance(row, dict) or set(row) != {"tenant_id", "record_id", "value"}:
        raise ValueError("fields")
    tenant, text = row["tenant_id"], row["record_id"]
    if not isinstance(tenant, str) or re.fullmatch(r"[A-Za-z0-9_-]{1,32}", tenant) is None:
        raise ValueError("tenant")
    if not isinstance(text, str) or len(text) != 36:
        raise ValueError("id_format")
    try:
        parsed = uuid.UUID(text)
    except ValueError as error:
        raise ValueError("id_format") from error
    if str(parsed) != text or parsed.version != 4 or parsed.variant != uuid.RFC_4122:
        raise ValueError("canonical_v4")
    if type(row["value"]) is not int or not -1000000 <= row["value"] <= 1000000:
        raise ValueError("value")
    return tenant, text

def index_records(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 20:
        raise ValueError("count")
    result = {}
    for row in rows:
        key = record_key(row)
        if key in result:
            raise ValueError("duplicate_scope_record")
        result[key] = dict(row)
    return result

def main():
    rows = [
        {"tenant_id": "DEMO-A", "record_id": ID_A, "value": 7},
        {"tenant_id": "DEMO-A", "record_id": ID_B, "value": 7},
        {"tenant_id": "DEMO-B", "record_id": ID_A, "value": 9},
    ]
    index = index_records(rows)
    print("indexed:", len(index))
    print("same_value_distinct_ids:", rows[0]["value"] == rows[1]["value"] and rows[0]["record_id"] != rows[1]["record_id"])
    print("scoped_values:", index[("DEMO-A", ID_A)]["value"], index[("DEMO-B", ID_A)]["value"])
    cases = [
        ("duplicate", lambda: index_records([rows[0], dict(rows[0])])),
        ("uppercase", lambda: record_key(dict(rows[0], record_id=ID_A.upper()))),
        ("short", lambda: record_key(dict(rows[0], record_id="42"))),
    ]
    for label, action in cases:
        try:
            action()
        except ValueError as error:
            print(f"{label}: rejected {error}")
        else:
            raise AssertionError("Expected rejection: " + label)

if __name__ == "__main__":
    main()
