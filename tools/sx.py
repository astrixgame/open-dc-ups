"""Minimal KiCad s-expression parser/serializer."""
import re
TOK = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')
class Str(str): pass          # quoted string marker
def parse(text):
    stack=[[]]; pos=0
    while True:
        m=TOK.match(text,pos)
        if not m: break
        t=m.group(1); pos=m.end()
        if t=='(' : stack.append([])
        elif t==')':
            l=stack.pop(); stack[-1].append(l)
        elif t[0]=='"': stack[-1].append(Str(t[1:-1]))
        else: stack[-1].append(t)
    return stack[0][0]
def dump(n,ind=0):
    if isinstance(n,list):
        if not n: return '()'
        inner=[dump(x,ind+1) for x in n]
        flat='('+' '.join(inner)+')'
        if len(flat)<100 and '\n' not in flat: return flat
        pad='\t'*(ind+1)
        return '('+inner[0]+'\n'+'\n'.join(pad+i for i in inner[1:])+'\n'+'\t'*ind+')'
    if isinstance(n,Str): return '"'+n+'"'
    return n
def find(n,name):
    return [c for c in n if isinstance(c,list) and c and c[0]==name]
def load_lib_symbol(libfile,name):
    t=parse(open(libfile).read())
    for s in find(t,'symbol'):
        if s[1]==name: return s
    raise KeyError(name)
def pins(sym):
    out=[]
    def walk(n):
        for c in n:
            if isinstance(c,list) and c:
                if c[0]=='pin':
                    at=find(c,'at')[0]; nm=find(c,'name')[0][1]; num=find(c,'number')[0][1]
                    out.append((num,nm,float(at[1]),float(at[2]),float(at[3]),c[1]))
                elif c[0]=='symbol': walk(c)
    walk(sym); return out
