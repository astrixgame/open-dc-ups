"""Export Specctra DSN with pour/ground nets removed (they are copper pours + planes, not routed)."""
import pcbnew, re, sys, json
import os; ROOT = os.getcwd()  # run from the board folder
b=pcbnew.LoadBoard(ROOT+'/dc-ups.kicad_pcb')
raw=ROOT+'/ds/dc-ups_raw.dsn'
pcbnew.ExportSpecctraDSN(b,raw)
t=open(raw).read()
SKIP={'GND','VIN','VOUT','VOUT_L','V12_MAIN','SW1','SW2','RS','VIN_RAW'}
# remove (net "NAME" (pins ...)) blocks for skipped nets inside (network ...)
def strip(t,name):
    pat=re.compile(r'\n\s*\(net\s+"?'+re.escape(name)+r'"?\s*\n?\s*\(pins[^)]*\)\s*\)',re.S)
    return pat.sub('',t)
before=len(re.findall(r'\(net\s',t))
for n in SKIP: t=strip(t,n)
t=re.sub(r'(\(class\s+\S+\s*)((?:"?[^\s()]+"?\s+)*)',lambda m:m.group(1)+' '.join(x for x in m.group(2).split() if x.strip('"') not in SKIP)+' ',t)
open(ROOT+'/dc-ups.dsn','w').write(t)
print('nets before',before,'after',len(re.findall(r'\(net\s',t)))
