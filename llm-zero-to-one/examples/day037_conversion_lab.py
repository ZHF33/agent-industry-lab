"""Compare lossy Python coercion with an explicit unsigned integer text contract."""
import re

def parse_count(value):
    if type(value) is int:
        number=value
    elif isinstance(value,str) and re.fullmatch(r"(?:0|[1-9][0-9]{0,3})",value):
        number=int(value)
    else:
        raise ValueError("Integer or canonical ASCII integer text required")
    if not 0 <= number <= 1000:
        raise ValueError("Count outside 0..1000")
    return number

def main():
    print("int_float:",int(3.9))
    print("int_bool:",int(True))
    print("bool_text:",bool("false"))
    print("str_null:",str(None))
    for label,value in [("valid_text","12"),("float",3.9),("boolean",True),
                        ("padded"," 12 "),("leading_zero","012"),("null",None)]:
        try:
            result=parse_count(value)
        except ValueError:
            print(f"{label}: rejected")
        else:
            print(f"{label}: accepted {result}")

if __name__=="__main__":
    main()
