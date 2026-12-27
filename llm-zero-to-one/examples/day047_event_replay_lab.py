"""Manual event replay classification. No external effects or persistent state."""
import hashlib
import json
import re

SOURCES = {"/demo/line-a", "/demo/line-b"}

def validate(event):
    if not isinstance(event, dict) or set(event) != {"source", "event_id", "data"}:
        raise ValueError("fields")
    source, event_id, data = event["source"], event["event_id"], event["data"]
    if not isinstance(source, str) or source not in SOURCES:
        raise ValueError("source")
    if not isinstance(event_id, str) or re.fullmatch(r"E-[1-9][0-9]{0,5}", event_id) is None:
        raise ValueError("event_id")
    if not isinstance(data, dict) or set(data) != {"part_id", "quantity"}:
        raise ValueError("data_fields")
    if not isinstance(data["part_id"], str) or re.fullmatch(r"[A-Z0-9-]{1,24}", data["part_id"]) is None:
        raise ValueError("part_id")
    if type(data["quantity"]) is not int or not 1 <= data["quantity"] <= 1000:
        raise ValueError("quantity")
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return (source, event_id), canonical

class ReplayReview:
    def __init__(self, capacity=10):
        if type(capacity) is not int or not 1 <= capacity <= 20:
            raise ValueError("capacity")
        self.capacity, self.seen = capacity, {}

    def accept(self, event):
        key, canonical = validate(event)
        digest = hashlib.sha256(canonical).hexdigest()
        previous = self.seen.get(key)
        if previous is not None:
            status = "duplicate" if previous["canonical"] == canonical else "conflict"
        else:
            if len(self.seen) >= self.capacity:
                raise ValueError("capacity")
            self.seen[key] = {"canonical": canonical, "sha256": digest}
            status = "new"
        return {"key": key, "status": status, "sha256": digest}

def main():
    data = {"part_id": "PART-A", "quantity": 2}
    events = [
        {"source": "/demo/line-a", "event_id": "E-1", "data": data},
        {"source": "/demo/line-a", "event_id": "E-1", "data": {"quantity": 2, "part_id": "PART-A"}},
        {"source": "/demo/line-a", "event_id": "E-1", "data": {"part_id": "PART-A", "quantity": 3}},
        {"source": "/demo/line-a", "event_id": "E-2", "data": data},
        {"source": "/demo/line-b", "event_id": "E-1", "data": data},
        {"source": "/demo/line-a", "event_id": "E-1", "data": data},
    ]
    review = ReplayReview()
    for event in events:
        report = review.accept(event)
        print(f'{event["source"]}/{event["event_id"]}: {report["status"]}')
    print("keys:", len(review.seen))
    stored = review.seen[("/demo/line-a", "E-1")]["canonical"]
    print("original_quantity:", json.loads(stored)["quantity"])
    small = ReplayReview(capacity=1)
    small.accept(events[0])
    try:
        small.accept(events[3])
    except ValueError as error:
        print("full: rejected", error)
    else:
        raise AssertionError("Expected capacity rejection")

if __name__ == "__main__":
    main()
