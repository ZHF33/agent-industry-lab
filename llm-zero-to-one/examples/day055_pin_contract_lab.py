"""Small classroom pin-list contract, not a pip requirements parser."""
import re
def pins(lines):
    if not isinstance(lines,list) or len(lines)>20:raise ValueError("lines")
    result={}
    for line in lines:
        if not isinstance(line,str):raise ValueError("line")
        line=line.strip()
        if not line or line.startswith("#"):continue
        match=re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9_.-]*)==([0-9]+(?:\.[0-9]+){1,3})",line)
        if not match:raise ValueError("exact_pin_required")
        name=re.sub(r"[-_.]+","-",match[1]).lower()
        if name in result:raise ValueError("duplicate_name")
        result[name]=match[2]
    if not result:raise ValueError("empty")
    return result
def main():
    print("normal:",pins(["demo_pkg==1.2.3"])["demo-pkg"])
    for label,lines in [("missing",[]),("range",["demo>=1.2"]),("duplicate",["demo_pkg==1.2","demo-pkg==1.3"])]:
        try:pins(lines)
        except ValueError as error:print(label+": rejected",error)
if __name__=="__main__":main()
