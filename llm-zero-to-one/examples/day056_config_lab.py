"""Synthetic configuration only; never reads or prints real environment secrets."""
import re
def config(mapping):
    key=mapping.get("API_KEY")
    if not isinstance(key,str) or not key.strip():raise ValueError("API_KEY required")
    model=mapping.get("MODEL_NAME","qwen3:4b")
    timeout=mapping.get("TIMEOUT_S","120")
    if not isinstance(model,str) or not 1<=len(model)<=80:raise ValueError("MODEL_NAME")
    if not isinstance(timeout,str) or re.fullmatch(r"[0-9]{1,3}",timeout) is None or not 1<=int(timeout)<=120:
        raise ValueError("TIMEOUT_S")
    return {"model":model,"timeout_s":int(timeout),"api_key_configured":True}
def main():
    print("normal:",config({"API_KEY":"synthetic-placeholder"}))
    for label,mapping in [("missing",{}),("invalid",{"API_KEY":"synthetic-placeholder","TIMEOUT_S":"forever"})]:
        try:config(mapping)
        except ValueError as error:print(label+": rejected",error)
if __name__=="__main__":main()
