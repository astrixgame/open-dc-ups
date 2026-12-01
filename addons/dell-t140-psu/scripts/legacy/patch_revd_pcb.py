#!/usr/bin/env python3
"""Apply the rev D schematic changes to the USER'S board (dc-ups.kicad_pcb) without touching placement/zones:
values + LCSC fields, F1 footprint swap (same position/rotation), L1 3D model, new latch parts placed
OFF-BOARD (right of the edge) with nets and schematic links, ready for the user to place. Zones are NOT refilled here."""
import sys, os, re
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); RD = os.path.join(HERE, '..')
PCB = os.path.join(RD, 'dc-ups.kicad_pcb'); SCH = os.path.join(RD, 'dc-ups.kicad_sch')
FPLIB = '/usr/share/kicad/footprints'
b = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints()}
if 'Q84' in fps: sys.exit('already patched')

# --- schematic info: value, footprint, LCSC, MPN, symbol uuid per ref
st = open(SCH).read()
def sym_info(ref):
    m = re.search(r'\(property "Reference" "%s"' % ref, st); s = st.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', st[s:s+40]): s = st.rfind('(symbol', 0, s)
    blk = st[s:m.start() + 4000]
    get = lambda k: (re.search(r'\(property "%s" "([^"]*)"' % k, blk) or [None, ''])[1]
    uid = re.search(r'\(uuid "([^"]+)"\)', blk).group(1)
    return dict(value=get('Value'), fp=get('Footprint'), LCSC=get('LCSC'), MPN=get('MPN'), uuid=uid)
root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', st).group(1)

def set_fields(fp, info):
    fp.SetValue(info['value'])
    for k in ('LCSC', 'MPN'):
        if not info[k]: continue
        fp.SetField(k, info[k])
        fld = fp.GetFieldByName(k)
        if fld is not None: fld.SetVisible(False)

def load_fp(libfp):
    lib, name = libfp.split(':')
    path = os.path.join(RD, 'dcups.pretty') if lib == 'dcups' else os.path.join(FPLIB, lib + '.pretty')
    return pcbnew.FootprintLoad(path, name)

def net(name):
    full = '/' + name
    n = b.FindNet(full)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, full); b.Add(n)
    return n

# --- 1. value / field updates
for ref in ('R21', 'R61', 'R80', 'R81', 'R40', 'R42', 'R64', 'C63', 'C61', 'L1', 'Q80'):
    set_fields(fps[ref], sym_info(ref))

# --- 2. F1 footprint swap
old = fps['F1']; info = sym_info('F1')
new = load_fp(info['fp'])
new.SetPosition(old.GetPosition()); new.SetOrientation(old.GetOrientation())
if old.GetLayer() != new.GetLayer(): new.Flip(new.GetPosition(), False)
new.SetReference('F1'); new.SetPath(old.GetPath())
new.Reference().SetPosition(old.Reference().GetPosition()); new.Reference().SetTextAngle(old.Reference().GetTextAngle())
pn = {p.GetNumber(): p.GetNet() for p in old.Pads()}
b.Remove(old); b.Add(new)
for p in new.Pads(): p.SetNet(pn[p.GetNumber()])
set_fields(new, info)
new.SetFPIDAsString(info['fp'])

# --- 3. L1 3D model -> CYA1265
for m in fps['L1'].Models():
    if 'SRP1265A' in m.m_Filename: m.m_Filename = '${KIPRJMOD}/3dmodels/L_CYA1265.wrl'

# --- 4. new latch parts, off-board to the right
NETS = {'R94': ('NB2', 'LTB'), 'R95': ('LTB', 'GND'), 'C88': ('LTB', 'GND'), 'R92': ('LTK', 'LTP'),
        'R93': ('VREG_IN', 'LTP'), 'R91': ('LTC', 'NB2'),
        'Q84': {'1': 'LTB', '2': 'GND', '3': 'LTK'}, 'Q85': {'1': 'LTP', '2': 'VREG_IN', '3': 'LTC'}}
bb = b.GetBoardEdgesBoundingBox()
x0 = pcbnew.ToMM(bb.GetRight()) + 8; y0 = pcbnew.ToMM(bb.GetTop()) + 5
for i, ref in enumerate(['Q84', 'Q85', 'R91', 'R92', 'R93', 'R94', 'R95', 'C88']):
    info = sym_info(ref); fp = load_fp(info['fp'])
    fp.SetReference(ref); fp.SetFPIDAsString(info['fp'])
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + (i % 2) * 6), pcbnew.FromMM(y0 + (i // 2) * 5)))
    fp.SetPath(pcbnew.KIID_PATH('/%s/%s' % (root, info['uuid'])) if False else pcbnew.KIID_PATH('/' + info['uuid']))
    b.Add(fp); set_fields(fp, info)
    nm = NETS[ref]; nm = nm if isinstance(nm, dict) else {'1': nm[0], '2': nm[1]}
    for p in fp.Pads(): p.SetNet(net(nm[p.GetNumber()]))
    fp.SetSheetname('/'); fp.SetSheetfile('dc-ups.kicad_sch')
b.BuildConnectivity()
pcbnew.SaveBoard(PCB, b)
print('board patched; new parts at x=%.1f mm, right of the board edge' % x0)
