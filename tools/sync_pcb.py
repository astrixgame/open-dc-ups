#!/usr/bin/env python3
"""Sync a KiCad board to its schematic without the GUI (like F8 "Update PCB from Schematic"):
adds missing footprints (stacked right of the board edge), swaps footprints whose library id changed (same position),
removes footprints no longer in the schematic, and sets every pad net, value and LCSC/MPN field from the netlist.
python3 tools/sync_pcb.py BOARD.kicad_pcb SCHEMATIC.kicad_sch"""
import os, re, sys, subprocess, tempfile
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import netl
PCB, SCH = sys.argv[1], sys.argv[2]
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
net_file = os.path.join(tempfile.gettempdir(), 'sync_pcb_%d.net' % os.getpid())
subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', SCH, '-o', net_file], check=True, capture_output=True)
parts, nets = netl.load(net_file, keep_slash=True)
pin_net = {(r, p): n for n, pins in nets.items() for r, p in pins if not n.startswith('unconnected')}
st = open(SCH).read()
def sym(ref):
    m = re.search(r'\(property "Reference" "%s"' % re.escape(ref), st); s = st.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', st[s:s+40]): s = st.rfind('(symbol', 0, s)
    blk = st[s:m.start() + 6000]
    get = lambda k: (re.search(r'\(property "%s" "([^"]*)"' % k, blk) or [None, ''])[1]
    return re.search(r'\(uuid "([^"]+)"\)', blk).group(1), get('LCSC'), get('MPN')
b = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints()}
def load(fpid):
    lib, name = fpid.split(':')
    path = os.path.join(REPO, 'lib', 'dcups.pretty') if lib == 'dcups' else '/usr/share/kicad/footprints/%s.pretty' % lib
    return pcbnew.FootprintLoad(path, name)
# pcbnew quirk: FootprintLoad()/Reference() break after BOARD.Remove() -> load + read everything first, remove last
swap = [r for r in parts if r in fps and fps[r].GetFPIDAsString() != parts[r]['fp']]
new = [r for r in parts if r not in fps and not r.startswith('#')]
gone = [r for r in fps if r not in parts and not r.startswith('#')]
PRE = {r: load(parts[r]['fp']) for r in swap + new}
info = {r: (fps[r].GetPosition(), fps[r].GetOrientation(), fps[r].GetLayer(), fps[r].GetPath()) for r in swap}
bb = b.GetBoardEdgesBoundingBox(); x0 = pcbnew.ToMM(bb.GetRight()) + 10; y0 = pcbnew.ToMM(bb.GetTop())
olds = [fps[r] for r in swap + gone]
for r in swap:
    pos, ori, lay, path = info[r]; f = PRE[r]
    f.SetPosition(pos); f.SetOrientation(ori)
    if lay != f.GetLayer(): f.Flip(pos, False)
    f.SetReference(r); f.SetPath(path); f.SetFPIDAsString(parts[r]['fp']); b.Add(f); fps[r] = f
for i, r in enumerate(sorted(new)):
    f = PRE[r]; f.SetReference(r); f.SetFPIDAsString(parts[r]['fp'])
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + (i % 4) * 12), pcbnew.FromMM(y0 + (i // 4) * 10)))
    f.SetPath(pcbnew.KIID_PATH('/' + sym(r)[0])); f.SetSheetname('/'); f.SetSheetfile(os.path.basename(SCH)); b.Add(f); fps[r] = f
for r in gone: fps.pop(r)
def net(name):
    n = b.FindNet(name)
    if n is None: n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
for r, f in fps.items():
    if r not in parts: continue
    f.SetValue(parts[r]['value']); _, lc, mpn = sym(r)
    for k, v in (('LCSC', lc), ('MPN', mpn)):
        if v: f.SetField(k, v); f.GetFieldByName(k).SetVisible(False)
    for p in f.Pads():
        n = p.GetNumber()
        if n and (r, n) in pin_net: p.SetNet(net(pin_net[(r, n)]))
for o in olds: b.Remove(o)
b.BuildConnectivity(); pcbnew.SaveBoard(PCB, b)
print('synced: swapped %s, added %s, removed %s' % (swap, new, gone))
