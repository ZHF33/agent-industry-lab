"""In-memory request/response teaching model, no HTTP server or network."""
import re

def reply(status,state,case_id=None):
    body={"status":state,"actions_executed":False}
    if case_id is not None:body["case_id"]=case_id
    return {"status":status,"headers":{"Content-Type":"application/json"},"body":body}

def serve(request):
    if not isinstance(request,dict) or set(request)!={"method","path","body"}:
        return reply(400,"invalid_request")
    if not all(isinstance(request[k],str) and 1<=len(request[k])<=80 for k in ("method","path")):
        return reply(400,"invalid_request")
    if request["path"]!="/cases":
        return reply(404,"not_found")
    if request["method"]!="POST":
        result=reply(405,"method_not_allowed")
        result["headers"]["Allow"]="POST"
        return result
    body=request["body"]
    if not isinstance(body,dict) or set(body)!={"case_id"}:
        return reply(400,"invalid_body")
    key=body["case_id"]
    if not isinstance(key,str) or re.fullmatch(r"DEMO-[0-9]{1,3}",key) is None:
        return reply(400,"invalid_body")
    return reply(202,"human_review_required",key)

def main():
    for label,request in [
        ("normal",{"method":"POST","path":"/cases","body":{"case_id":"DEMO-1"}}),
        ("missing",{"method":"POST","path":"/cases","body":{}}),
        ("wrong_path",{"method":"POST","path":"/unknown","body":{}}),
        ("wrong_method",{"method":"GET","path":"/cases","body":{}})]:
        response=serve(request)
        print(label,response["status"],response["body"]["status"])
if __name__=="__main__":main()
