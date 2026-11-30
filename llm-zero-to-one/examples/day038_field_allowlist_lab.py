"""Explicit input field allowlist and output projection on synthetic dictionaries."""
ALLOWED={"order_id","description"}
REQUIRED={"order_id"}

def validate_input(value):
    if type(value) is not dict or not all(isinstance(key,str) for key in value):
        raise ValueError("String-keyed object required")
    if set(value)-ALLOWED or REQUIRED-set(value):
        raise ValueError("Unknown or missing field")
    order=value["order_id"]
    if not isinstance(order,str) or not order.strip() or len(order)>32:
        raise ValueError("Order ID text required")
    if "description" in value:
        text=value["description"]
        if not isinstance(text,str) or not text.strip() or len(text)>200:
            raise ValueError("Nonempty description text required")
    return dict(value)

def public_view(internal):
    # Explicit output projection; never return internal authorization fields.
    return {key:internal[key] for key in ("order_id","status")}

def main():
    for label,value in [
        ("valid",{"order_id":"ORDER-DEMO-A","description":"核对工厂日历"}),
        ("minimal",{"order_id":"ORDER-DEMO-A"}),
        ("extra",{"order_id":"ORDER-DEMO-A","approved":True}),
        ("missing",{"description":"没有订单编号"}),
        ("wrong_type",{"order_id":True}),
    ]:
        try:
            checked=validate_input(value)
        except ValueError:
            print(f"{label}: rejected")
        else:
            print(f"{label}: accepted")
    internal={"order_id":"ORDER-DEMO-A","status":"review_required","api_key":"SYNTHETIC_PLACEHOLDER"}
    print("public_fields:",",".join(sorted(public_view(internal))))

if __name__=="__main__":
    main()
