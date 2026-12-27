"""Strict in-memory method/path/header routing exercise, no HTTP server/network."""
import re
from urllib.parse import urlsplit

def route(method,target,header_pairs):
    if not isinstance(method,str) or re.fullmatch(r"[A-Z]{1,12}",method) is None:
        raise ValueError("method")
    if (not isinstance(target,str) or not 1<=len(target)<=200 or
        not target.startswith("/") or target.startswith("//") or
        any(ord(ch)<=32 or ord(ch)>=127 for ch in target) or "#" in target):
        raise ValueError("target")
    parts=urlsplit(target)
    if parts.scheme or parts.netloc or parts.fragment:raise ValueError("target")
    if not isinstance(header_pairs,list) or len(header_pairs)>8:raise ValueError("headers")
    headers={}
    for pair in header_pairs:
        if not isinstance(pair,(list,tuple)) or len(pair)!=2:raise ValueError("headers")
        name,value=pair
        if not isinstance(name,str) or re.fullmatch(r"[A-Za-z0-9-]{1,40}",name) is None:
            raise ValueError("headers")
        if not isinstance(value,str) or len(value)>100 or any(ord(ch)<32 or ord(ch)>126 for ch in value):
            raise ValueError("headers")
        key=name.lower()
        if key in headers:raise ValueError("duplicate_header")
        headers[key]=value
    if parts.path not in {"/cases","/policy"}:raise ValueError("path")
    expected="POST" if parts.path=="/cases" else "GET"
    if method!=expected:raise ValueError("method")
    if method=="POST" and headers.get("content-type","").strip().lower() not in {"application/json","application/json; charset=utf-8"}:
        raise ValueError("content_type")
    return {"operation":"submit_demo_case" if method=="POST" else "read_demo_policy",
            "path":parts.path,"query":parts.query}

def main():
    for label,method,target,headers in [
        ("normal","POST","/cases?view=brief",[("content-type","application/json")]),
        ("missing_header","POST","/cases",[]),
        ("wrong_method","post","/cases",[("Content-Type","application/json")]),
        ("duplicate","POST","/cases",[("Content-Type","application/json"),("content-type","application/json")]),
        ("wrong_path","GET","/Policy",[])]:
        try:
            result=route(method,target,headers)
            print(label+":",result["operation"],result["path"],result["query"])
        except ValueError as error:print(label+": rejected",error)
if __name__=="__main__":main()
