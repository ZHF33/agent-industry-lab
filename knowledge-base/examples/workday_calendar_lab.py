"""Read-only classroom workday counting with explicit calendar boundaries."""
import copy
import sys
from pathlib import Path

CASE=Path(__file__).resolve().parents[2]/"examples"/"supplier-workday-review"
sys.path.insert(0,str(CASE))
from agent import POLICY,assess,load_snapshot

def main():
    result=assess(load_snapshot(),POLICY,"2026-11-28T12:30:30Z")
    print("due_date:",result["due_date"])
    print("calendar_days_visited:",len(result["trace"]))
    snapshot=load_snapshot()
    snapshot["calendar"]["overrides"]["2026-11-28"]=True
    print("with_working_saturday:",assess(snapshot,POLICY,"2026-11-28T12:30:30Z")["due_date"])
    snapshot=load_snapshot()
    snapshot["calendar"]["through"]="2026-12-02"
    result=assess(snapshot,POLICY,"2026-11-28T12:30:30Z")
    print("short_calendar:",result["status"],result["due_date"])

if __name__=="__main__":
    main()
