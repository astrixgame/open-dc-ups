import sys, json, re; sys.path.insert(0,'tools'); import jlc2
def pick(kw, need=(), pkg=None, minstock=2000, avoid=()):
    best=None
    for c in jlc2.q(kw,60):
        d=((c.get("describe") or "")+" "+(c.get("componentModelEn") or "")+" "+(c.get("componentSpecificationEn") or "")).lower()
        if c.get("stockCount",0)<minstock: continue
        if pkg and pkg.lower() not in d: continue
        if any(n.lower() not in d for n in need): continue
        if any(a.lower() in d for a in avoid): continue
        key=(c.get("componentLibraryType")=="base", c["stockCount"])
        if best is None or key>best[0]: best=(key,c)
    if not best: return None
    c=best[1]; return dict(lcsc=c["componentCode"],mpn=c["componentModelEn"],stock=c["stockCount"],basic=c.get("componentLibraryType")=="base",desc=(c.get("describe") or "")[:70])
R={}
def cap(v,volt,pkg,diel="X7R"): return pick(f"{v} {volt} {pkg} {diel}",need=(v.lower().replace("uf","uf"),volt.lower(),diel.lower()),pkg=pkg)
def res(v,pkg,tol="1%",power=None):
    return pick(f"{v}Ω {pkg} {tol}",need=(v.lower()+"ω",tol),pkg=pkg)
tests=[("C 100nF 16V",lambda:cap("100nF","16V","0603")),("C 100nF 25V",lambda:cap("100nF","25V","0603")),("C 100nF 50V",lambda:cap("100nF","50V","0603")),
 ("C 10nF",lambda:cap("10nF","50V","0603")),("C 22nF",lambda:cap("22nF","50V","0603")),("C 1uF",lambda:cap("1uF","16V","0603")),
 ("C 330pF C0G",lambda:cap("330pF","50V","0603","C0G")),("C 100pF C0G",lambda:cap("100pF","50V","0603","C0G")),("C 47pF C0G",lambda:cap("47pF","50V","0603","C0G")),
 ("C 4.7uF 100V",lambda:cap("4.7uF","100V","1210")),("C 22uF 25V",lambda:cap("22uF","25V","1210")),("C 22uF 16V",lambda:cap("22uF","16V","1210"))]
for n,f in tests: print(n,"->",f())
