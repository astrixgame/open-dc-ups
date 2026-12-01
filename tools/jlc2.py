import sys, json, subprocess
URL="https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
def q(kw, n=40):
    body=json.dumps({"keyword":kw,"currentPage":1,"pageSize":n,"searchSource":"search"})
    out=subprocess.run(["curl","-s","--max-time","30","-X","POST",URL,"-H","Content-Type: application/json","-d",body],capture_output=True,text=True).stdout
    try: return json.loads(out)["data"]["componentPageInfo"]["list"] or []
    except Exception: return []
def show(kw, must=None, n=40, top=6, minstock=1):
    r=q(kw,n)
    if must: r=[c for c in r if must.lower() in (c.get("componentModelEn") or "").lower()]
    r=[c for c in r if c.get("stockCount",0)>=minstock]
    r.sort(key=lambda c:-c["stockCount"])
    print("==",kw,"| matches",len(r))
    for c in r[:top]:
        print("  %-10s %-28s %-16s stock %-8s %-7s %s"%(c["componentCode"],(c.get("componentModelEn") or "")[:28],(c.get("componentSpecificationEn") or "")[:16],c["stockCount"],"BASIC" if c.get("componentLibraryType")=="base" else "ext",(c.get("componentBrandEn") or "")[:18]))
if __name__=="__main__":
    for a in sys.argv[1:]:
        kw,_,must=a.partition("|"); show(kw,must or None)
