import sys, json, subprocess, urllib.parse
def q(term, limit=8):
    u="https://jlcsearch.tscircuit.com/components/list.json?"+urllib.parse.urlencode({"search":term,"limit":limit})
    out=subprocess.run(["curl","-s","--max-time","25",u],capture_output=True,text=True).stdout
    try: return json.loads(out).get("components",[])
    except Exception: return []
if __name__=="__main__":
    for t in sys.argv[1:]:
        r=q(t)
        print("==",t,len(r))
        for c in r[:5]:
            print("  C%s %-22s %-18s stock %-7s basic=%s"%(c["lcsc"],c["mfr"][:22],str(c["package"])[:18],c["stock"],c["is_basic"]))
