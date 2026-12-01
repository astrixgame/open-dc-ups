import sys,subprocess,re,json
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')); import jlc2
def fetch(code,model):
    for c in jlc2.q(model,20):
        if c["componentCode"]==code:
            url=c.get("dataManualUrl"); 
            if not url: return None
            html=subprocess.run(["curl","-sL","--max-time","40",url],capture_output=True).stdout
            if html[:4]!=b"%PDF":
                m=re.search(rb"href='([^']+)'",html); 
                if m: html=subprocess.run(["curl","-sL","--max-time","60",m.group(1).decode()],capture_output=True).stdout
            open(f"{code}.pdf","wb").write(html)
            subprocess.run(["pdftotext","-layout",f"{code}.pdf",f"{code}.txt"],capture_output=True)
            return f"{code}.txt"
for code,model in [("C178980","0451020.MRL"),("C2041326","SRP1265A-6R8M"),("C19630726","BT151S-500R,118"),("C293502","39281043"),("C13982","0451003.MRL")]:
    print(code,model,fetch(code,model))
