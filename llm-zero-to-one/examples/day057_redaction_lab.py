"""Allow-listed synthetic diagnostics; no real data, files, environment or network."""
import json
import re

def safe_event(record):
    # Do not copy free text, arbitrary keys or arbitrary status/tool values.
    tool=record.get("tool")
    status=record.get("status")
    key=record.get("case_id")
    duration=record.get("duration_ms")
    return {
        "case_id":key if isinstance(key,str) and re.fullmatch(r"DEMO-[0-9]{1,3}",key) else "<invalid>",
        "tool":tool if isinstance(tool,str) and tool in {"lookup_events","compute_union"} else "<unknown>",
        "status":status if isinstance(status,str) and status in {"ok","error"} else "error",
        "duration_ms":duration if type(duration) is int and 0<=duration<=120000 else None,
    }

def main():
    event={"case_id":"DEMO-1","tool":"compute_union","status":"ok","duration_ms":12,
           "api_key":"synthetic-secret","message":"private synthetic text"}
    safe=safe_event(event)
    print(json.dumps(safe,ensure_ascii=False,sort_keys=True))
    print("omitted:",sorted(set(event)-set(safe)))
    print("unknown:",safe_event({"tool":"synthetic-secret"})["tool"])

if __name__=="__main__":main()
