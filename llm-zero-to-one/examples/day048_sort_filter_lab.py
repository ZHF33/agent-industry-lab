"""Manual bounded sort/filter lesson. No external work orders or model."""
import re

def prepare(rows, minimum_score):
    if not isinstance(rows,list) or not 1<=len(rows)<=20:
        raise ValueError("rows")
    if type(minimum_score) is not int or not 0<=minimum_score<=100:
        raise ValueError("threshold")
    copied,seen=[],set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"item_id","score","ready"}:
            raise ValueError("fields")
        key=row["item_id"]
        if not isinstance(key,str) or re.fullmatch(r"[A-Z][0-9]{2}",key) is None or key in seen:
            raise ValueError("item_id")
        seen.add(key)
        if type(row["score"]) is not int or not 0<=row["score"]<=100 or type(row["ready"]) is not bool:
            raise ValueError("types")
        copied.append(dict(row))
    eligible=[row for row in copied if row["ready"] and row["score"]>=minimum_score]
    return sorted(eligible,key=lambda row:(-row["score"],row["item_id"]))

def ids(rows):
    return ",".join(row["item_id"] for row in rows) or "none"

def main():
    rows=[
        {"item_id":"B02","score":90,"ready":True},
        {"item_id":"A01","score":90,"ready":True},
        {"item_id":"C03","score":100,"ready":False},
        {"item_id":"D04","score":80,"ready":True},
    ]
    print("selected:",ids(prepare(rows,85)))
    print("original:",ids(rows))
    print("stable_score_only:",ids(sorted(rows[:2],key=lambda row:-row["score"])))
    print("reversed_input:",ids(prepare(list(reversed(rows)),85)))
    print("empty_selection:",ids(prepare(rows,95)))
    wrong=sorted(rows,key=lambda row:-row["score"])[:1]
    print("limit_before_filter:",ids([row for row in wrong if row["ready"]]))
    for label,bad in [
        ("text_score",[dict(rows[0],score="90")]),
        ("duplicate_id",[rows[0],dict(rows[0])]),
    ]:
        try:
            prepare(bad,85)
        except ValueError as error:
            print(label+": rejected",error)
        else:
            raise AssertionError("Expected rejection: "+label)

if __name__=="__main__":
    main()
