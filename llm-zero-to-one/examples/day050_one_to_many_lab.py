"""Bounded one-to-many grouping of synthetic gauge readings; standard library only."""
import re
from copy import deepcopy

def identifier(value):
    if not isinstance(value, str) or re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}", value) is None:
        raise ValueError("identifier")
    return value

def group_readings(gauges, readings):
    if not isinstance(gauges, list) or not 1 <= len(gauges) <= 20:
        raise ValueError("gauges_count")
    if not isinstance(readings, list) or not 0 <= len(readings) <= 100:
        raise ValueError("readings_count")
    groups, index = [], {}
    for row in gauges:
        if not isinstance(row, dict) or set(row) != {"tenant_id", "gauge_id"}:
            raise ValueError("gauge_fields")
        key = (identifier(row["tenant_id"]), identifier(row["gauge_id"]))
        if key in index:
            raise ValueError("duplicate_parent_key")
        group = {"tenant_id": key[0], "gauge_id": key[1], "readings": []}
        groups.append(group)
        index[key] = group
    seen, orphans = set(), []
    for row in readings:
        if not isinstance(row, dict) or set(row) != {"tenant_id", "gauge_id", "reading_id", "value_um"}:
            raise ValueError("reading_fields")
        tenant, gauge, reading = [identifier(row[field]) for field in ["tenant_id", "gauge_id", "reading_id"]]
        identity = (tenant, reading)
        if identity in seen:
            raise ValueError("duplicate_child_id")
        seen.add(identity)
        value = row["value_um"]
        if type(value) is not int or not 1 <= value <= 10**9:
            raise ValueError("value_um")
        child = {"tenant_id": tenant, "gauge_id": gauge, "reading_id": reading, "value_um": value}
        key = (tenant, gauge)
        if key in index:
            index[key]["readings"].append(child)
        else:
            orphans.append(child)
    for group in groups:
        group["readings"].sort(key=lambda row: row["reading_id"])
        group["count"] = len(group["readings"])
    orphans.sort(key=lambda row: (row["tenant_id"], row["reading_id"]))
    if sum(group["count"] for group in groups) + len(orphans) != len(readings):
        raise RuntimeError("record_conservation")
    return {"groups": groups, "orphans": orphans}

GAUGES = [
    {"tenant_id":"DEMO-A", "gauge_id":"G-01"},
    {"tenant_id":"DEMO-A", "gauge_id":"G-02"},
    {"tenant_id":"DEMO-B", "gauge_id":"G-01"},
]
READINGS = [
    {"tenant_id":"DEMO-A", "gauge_id":"G-01", "reading_id":"R-02", "value_um":10002},
    {"tenant_id":"DEMO-B", "gauge_id":"G-01", "reading_id":"R-03", "value_um":7},
    {"tenant_id":"DEMO-A", "gauge_id":"G-01", "reading_id":"R-01", "value_um":10000},
    {"tenant_id":"DEMO-A", "gauge_id":"G-99", "reading_id":"R-04", "value_um":10000},
]

def main():
    before = deepcopy(READINGS)
    result = group_readings(GAUGES, READINGS)
    for group in result["groups"]:
        names = ",".join(row["reading_id"] for row in group["readings"]) or "<none>"
        print(f'{group["tenant_id"]}/{group["gauge_id"]}: {group["count"]} {names}')
    print("orphans:", ",".join(row["reading_id"] for row in result["orphans"]))
    print("conserved:", sum(row["count"] for row in result["groups"]) + len(result["orphans"]) == len(READINGS))
    print("child_order_independent:", group_readings(GAUGES, list(reversed(READINGS))) == result)
    print("source_preserved:", READINGS == before)
    try:
        group_readings(GAUGES, READINGS + [deepcopy(READINGS[0])])
    except ValueError as error:
        print("duplicate_child: rejected", error)

if __name__ == "__main__":
    main()
