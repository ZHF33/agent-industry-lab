"""In-memory HTTP/1.1 teaching bytes and JSON response decoding; no network/server."""
import json

def make_request():
    text=json.dumps({"case_id":"DEMO-1","note":"合成"},ensure_ascii=False,separators=(",",":"))
    body=text.encode("utf-8")
    header=("POST /cases HTTP/1.1\r\nHost: example.invalid\r\n"
            "Content-Type: application/json\r\nContent-Length: "+str(len(body))+"\r\n\r\n")
    return header.encode("ascii")+body,text,body

def read_response(status,content_type,raw):
    if type(status) is not int or not 100<=status<=599 or not isinstance(content_type,str) or len(content_type)>80:
        raise ValueError("invalid_response")
    if not isinstance(raw,bytes) or len(raw)>4096:
        raise ValueError("invalid_response")
    if content_type.strip().lower() not in {"application/json","application/json; charset=utf-8"}:
        raise ValueError("unsupported_content_type")
    try:data=json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError,json.JSONDecodeError):
        raise ValueError("invalid_json") from None
    if not isinstance(data,dict):raise ValueError("object_required")
    return {"http_status":status,"http_success":200<=status<300,"business_status":data.get("status"),"body":data}

def main():
    request,text,body=make_request()
    print("payload: chars",len(text),"bytes",len(body))
    for label,status,content_type,raw in [
        ("accepted",202,"application/json",b'{"status":"human_review_required"}'),
        ("server_error",500,"application/json",b'{"status":"server_error"}'),
        ("html",502,"text/html",b"<html>error</html>"),
        ("broken",200,"application/json",b'{"status":')]:
        try:
            result=read_response(status,content_type,raw)
            print(label+":",result["http_status"],result["http_success"],result["business_status"])
        except ValueError as error:print(label+": rejected",error)
if __name__=="__main__":main()
