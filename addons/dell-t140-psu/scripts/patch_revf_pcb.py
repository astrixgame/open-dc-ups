#!/usr/bin/env python3
"""Rev F board sync (run after patch_revf.py), from the add-on folder:  python3 scripts/patch_revf_pcb.py
Removes the buck-boost parts, swaps U1 (HTSSOP-28 -> VQFN-24) and C7/C8 (10x12.5) in place, adds the new parts off-board,
then sets EVERY pad's net from the schematic netlist.  Zones on nets that no longer exist are deleted (SW2, RS) or
moved (VOUT_L -> VOUT).  Zones are not refilled here."""
import os, sys, re, subprocess
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); AD = os.path.join(HERE, '..'); REPO = os.path.join(AD, '..', '..')
sys.path.insert(0, os.path.join(REPO, 'tools')); import netl
SCH = os.path.join(AD, 'dell-t140-psu.kicad_sch'); PCB = os.path.join(AD, 'dell-t140-psu.kicad_pcb')
NET = os.path.join(REPO, 'work', 'revf.net')
subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', SCH, '-o', NET], check=True, capture_output=True)
parts, nets = netl.load(NET, keep_slash=True)
pin_net = {(r, p): n for n, pins in nets.items() for r, p in pins if not n.startswith('unconnected')}

st = open(SCH).read()
def sym_uuid(ref):
    m = re.search(r'\(property "Reference" "%s"' % ref, st); s = st.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', st[s:s+40]): s = st.rfind('(symbol', 0, s)
    return re.search(r'\(uuid "([^"]+)"\)', st[s:m.start() + 4000]).group(1)
def prop(ref, k):
    m = re.search(r'\(property "Reference" "%s"' % ref, st); s = st.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', st[s:s+40]): s = st.rfind('(symbol', 0, s)
    mm = re.search(r'\(property "%s" "([^"]*)"' % k, st[s:m.start() + 6000]); return mm.group(1) if mm else ''

b = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints()}
# pcbnew quirk: FootprintLoad() breaks after BOARD.Remove(), so load every footprint we need first
def _load(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(REPO, 'lib', 'dcups.pretty') if lib == 'dcups' else '/usr/share/kicad/footprints/%s.pretty' % lib
    return pcbnew.FootprintLoad(path, name)
NEWREFS = [r for r in parts if r not in fps and not r.startswith('#')]
PRE = {('swap', 'U1'): _load('Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm'),
       ('swap', 'C7'): _load('Capacitor_SMD:CP_Elec_10x12.5'), ('swap', 'C8'): _load('Capacitor_SMD:CP_Elec_10x12.5')}
for r in NEWREFS: PRE[('new', r)] = _load(parts[r]['fp'])
GONE = ['Q3', 'Q4', 'R40', 'R50', 'R51', 'R52', 'R53', 'C71', 'C60', 'C61', 'C62', 'R62', 'R65', 'R66', 'R67', 'D90',
        'C65', 'C66', 'R68', 'R69', 'C67', 'R70', 'R71']
SWAP = {'U1': 'Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm', 'C7': 'Capacitor_SMD:CP_Elec_10x12.5', 'C8': 'Capacitor_SMD:CP_Elec_10x12.5'}
# capture everything we need from the old footprints BEFORE any Remove()
info = {r: (fps[r].GetPosition(), fps[r].GetOrientation(), fps[r].GetLayer(), fps[r].GetPath(), fps[r].Reference().GetPosition()) for r in SWAP}
bb = b.GetBoardEdgesBoundingBox()
olds = [fps.pop(r) for r in GONE if r in fps] + [fps[r] for r in SWAP]
for r, fpid in SWAP.items():
    pos, ori, lay, path, rpos = info[r]; new = PRE[('swap', r)]
    new.SetPosition(pos); new.SetOrientation(ori)
    if lay != new.GetLayer(): new.Flip(pos, False)
    new.SetReference(r); new.SetPath(path); new.SetFPIDAsString(fpid); new.Reference().SetPosition(rpos)
    fps[r] = new
x0 = pcbnew.ToMM(bb.GetRight()) + 60; y0 = pcbnew.ToMM(bb.GetTop()) + 5
for i, ref in enumerate(sorted(NEWREFS)):
    fp = PRE[('new', ref)]; fp.SetReference(ref); fp.SetFPIDAsString(parts[ref]['fp'])
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + (i % 3) * 9), pcbnew.FromMM(y0 + (i // 3) * 8)))
    fp.SetPath(pcbnew.KIID_PATH('/' + sym_uuid(ref))); fp.SetSheetname('/'); fp.SetSheetfile('dell-t140-psu.kicad_sch')
    b.Add(fp); fps[ref] = fp

for r in SWAP: b.Add(fps[r])

def net(name):
    n = b.FindNet(name)
    if n is None: n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
missing = []
for ref, fp in fps.items():
    if ref not in parts: continue
    fp.SetValue(parts[ref]['value'])
    for k in ('LCSC', 'MPN'):
        v = prop(ref, k)
        if v:
            fp.SetField(k, v); fp.GetFieldByName(k).SetVisible(False)
    for p in fp.Pads():
        num = p.GetNumber()
        if not num: continue
        if (ref, num) in pin_net: p.SetNet(net(pin_net[(ref, num)]))
        else: missing.append((ref, num))
for z in list(b.Zones()):
    n = z.GetNetname()
    if n == '/VOUT_L': z.SetNet(net('/VOUT'))
    elif n in ('/SW2', '/RS'): b.Remove(z); print('deleted zone', n)
for o in olds: b.Remove(o)          # removals last (pcbnew SWIG quirk)
b.BuildConnectivity(); pcbnew.SaveBoard(PCB, b)
print('board synced; %d new parts at x=%.0f mm; pads without a schematic pin: %s' % (len(NEWREFS), x0, missing))
