"""Synthetic cleaning acceptance project; no files, real data or services."""
import json
import re
import unittest

def clean_record(record):
    if not isinstance(record,dict) or set(record)!={"row_id","sku","quantity"}:
        raise ValueError("fields")
    row_id=record["row_id"]
    sku=record["sku"]
    quantity=record["quantity"]
    if not isinstance(row_id,str) or re.fullmatch(r"ROW-[1-9][0-9]?",row_id) is None:
        raise ValueError("row_id")
    if not isinstance(sku,str) or len(sku)>40:
        raise ValueError("sku")
    normalized=sku.strip().upper()
    if re.fullmatch(r"PART-[0-9]{2}",normalized) is None:
        raise ValueError("sku")
    if type(quantity) is not int or not 0<=quantity<=999:
        raise ValueError("quantity")
    return {"row_id":row_id,"sku":normalized,"quantity":quantity}

def clean_batch(records):
    if not isinstance(records,list) or len(records)>20:
        raise ValueError("batch")
    accepted,rejected=[],[]
    for index,record in enumerate(records):
        try:accepted.append(clean_record(record))
        except ValueError as error:rejected.append({"input_index":index,"reason":str(error)})
    return {"accepted":accepted,"rejected":rejected}

class CleaningTests(unittest.TestCase):
    def test_normal(self):
        source={"row_id":"ROW-1","sku":" part-01 ","quantity":3}
        self.assertEqual(clean_record(source),{"row_id":"ROW-1","sku":"PART-01","quantity":3})
        self.assertEqual(source["sku"]," part-01 ")
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,"^fields$"):
            clean_record({"row_id":"ROW-2","sku":"part-02"})
    def test_invalid_and_partition(self):
        rows=[{"row_id":"ROW-1","sku":"part-01","quantity":3},
              {"row_id":"ROW-2","sku":"part-02"},
              {"row_id":"ROW-3","sku":"part-03","quantity":True}]
        r=clean_batch(rows)
        self.assertEqual(len(r["accepted"]),1)
        self.assertEqual(r["rejected"],[{"input_index":1,"reason":"fields"},{"input_index":2,"reason":"quantity"}])

def main():
    rows=[{"row_id":"ROW-1","sku":" part-01 ","quantity":3},
          {"row_id":"ROW-2","sku":"part-02"},
          {"row_id":"ROW-3","sku":"part-03","quantity":True}]
    print(json.dumps(clean_batch(rows),ensure_ascii=False,sort_keys=True))
if __name__=="__main__":main()
