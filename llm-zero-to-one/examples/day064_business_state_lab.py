"""Synthetic HTTP/business evidence matrix only; no network or business actions."""
def interpret(status,body):
    if type(status) is not int or not 100<=status<=599:raise ValueError("status")
    if status==204:
        if body is not None:raise ValueError("unexpected_body")
        return "no_business_evidence"
    if not 200<=status<300:return "http_not_success"
    if status not in (200,202):raise ValueError("unsupported_success_status")
    if not isinstance(body,dict) or set(body)!={"state","actions_executed"}:raise ValueError("body")
    state=body["state"]
    if not isinstance(state,str) or state not in {"pending","completed","rejected","failed"}:raise ValueError("state")
    if body["actions_executed"] is not False:raise ValueError("actions_outside_demo")
    if status==202 and state!="pending":raise ValueError("state_status_conflict")
    return {"pending":"pending","completed":"report_completed","rejected":"human_rejected","failed":"business_failed"}[state]

def main():
    for label,status,state in [
        ("pending",200,"pending"),("done",200,"completed"),("rejected",200,"rejected"),
        ("business_fail",200,"failed"),("unavailable",503,"pending"),("empty",204,None),
        ("conflict",202,"completed")]:
        body={"state":state,"actions_executed":False} if state is not None else None
        try:print(label+":",interpret(status,body))
        except ValueError as error:print(label+": rejected",error)
if __name__=="__main__":main()
