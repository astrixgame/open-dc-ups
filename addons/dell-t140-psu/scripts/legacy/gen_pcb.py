#!/usr/bin/env python3
"""Place the dc-ups board from the schematic netlist (pcbnew API). 130 x 90 mm, 4 layers."""
import sys as _g
if '--force' not in _g.argv:
    _g.exit('REFUSING: the project schematic/PCB are now the user\'s hand-edited files. Run with --force only to regenerate from scratch.')

import sys, os, math
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools'))
import pcbnew, netl
from pcbnew import VECTOR2I, FromMM, ToMM

OUT = os.getcwd()  # run from the board folder
OX, OY = 60.0, 50.0          # board origin on the KiCad page (mm)
W, H = 130.0, 90.0
FPLIB = '/usr/share/kicad/footprints/'

comps, nets = netl.load()
board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = FromMM(0.15)
ds.m_MinClearance = FromMM(0.2)
ds.m_ViasMinSize = FromMM(0.5)
ds.m_ViasMinDrill = FromMM(0.3)
ds.m_CopperEdgeClearance = FromMM(0.5)
ds.SetCustomTrackWidth(FromMM(0.3))
ds.SetCustomViaSize(FromMM(0.8)); ds.SetCustomViaDrill(FromMM(0.4))

def P(x, y): return VECTOR2I(FromMM(OX + x), FromMM(OY + y))
LF, L2, L3, LB = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu

# ---- nets --------------------------------------------------------------
NI = {}
for name in nets:
    n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); NI[name] = n
pin2net = {}
for name, nodes in nets.items():
    for ref, pin in nodes: pin2net[(ref, pin)] = name

# ---- placement table: ref -> (x, y, rot) --------------------------------
PL = {}
def at(ref, x, y, rot=0): PL[ref] = (x, y, rot)
# input
at('J1', 14, 12, 90); at('F1', 26, 12, 0); at('D1', 46, 8, 0)
at('C7', 38, 26, 90); at('C8', 38, 40, 90)
cin = ['C1', 'C2', 'C3', 'C4', 'C5', 'C6']
for i, r in enumerate(cin): at(r, 46 + 4*(i % 3), 16 + 6.5*(i//3), 90)
# bridge
at('Q1', 60, 14, 90); at('Q2', 60, 23.1, 90); at('Q3', 96, 14, 90); at('Q4', 96, 23.1, 90)
at('L1', 78, 18.5, 0)
at('R40', 76, 35, 90); at('R41', 82, 35, 90)
at('R50', 58, 37, 0); at('R51', 63, 37, 0); at('R52', 92, 37, 0); at('R53', 97, 37, 0)
# output
cout = ['C10', 'C11', 'C12', 'C13', 'C14', 'C15']
for i, r in enumerate(cout): at(r, 104 + 5*(i % 2), 12 + 7.2*(i//2), 90)
at('C16', 108, 36); at('C17', 122, 36)
at('R42', 104, 46); at('R43', 104, 51); at('C18', 116, 48, 90); at('J2', 124, 52, 90)
# controller
at('U1', 78, 55)
at('NT1', 78, 66)
at('J3', 120, 82, 0)
grp = ['R60', 'R61', 'R62', 'R63', 'C60', 'C61', 'C62', 'R64', 'C63', 'C64', 'R65', 'R66',
       'R67', 'C65', 'R68', 'R69', 'C66', 'R70', 'R71', 'C67', 'R72', 'C68', 'C69', 'C70', 'C71']
for i, r in enumerate(grp):
    row, col = divmod(i, 9)
    at(r, 58 + 4.2*col, 70 + 4.0*row, 90)
# crowbar B (input): x 6-54, y 48-86
cb = ['R20', 'D20', 'C20', 'R21', 'R22', 'C21', 'U20', 'R23', 'R24', 'Q20', 'R25', 'R26', 'C22']
for i, r in enumerate(cb):
    row, col = divmod(i, 7)
    at(r, 8 + 6.0*col, 52 + 6.0*row, 90 if not r.startswith(('U', 'Q')) else 0)
at('Q21', 10, 74, 0)
# crowbar C (output): x 100-126, y 58-86
cc = ['R31', 'R32', 'C31', 'U30', 'R33', 'R34', 'Q30', 'R35', 'R36', 'C32']
for i, r in enumerate(cc):
    row, col = divmod(i, 4)
    at(r, 102 + 6.0*col, 62 + 6.0*row, 90 if not r.startswith(('U', 'Q')) else 0)
at('Q31', 106, 82, 0)

# ---- footprints ---------------------------------------------------------
FP = {}
missing = []
for ref, c in comps.items():
    if ref.startswith('#'): continue
    if ref not in PL: missing.append(ref); continue
    lib, name = c['fp'].split(':')
    fp = pcbnew.FootprintLoad(FPLIB + lib + '.pretty', name)
    fp.SetReference(ref); fp.SetValue(c['value'])
    x, y, rot = PL[ref]
    fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        net = pin2net.get((ref, pad.GetNumber()))
        if net: pad.SetNet(NI[net])
    board.Add(fp); FP[ref] = fp
print('unplaced:', missing)

# mounting holes
for hx, hy in [(4, 4), (126, 4), (4, 86), (126, 86)]:
    mh = pcbnew.FootprintLoad(FPLIB + 'MountingHole.pretty', 'MountingHole_3.2mm_M3')
    mh.SetPosition(P(hx, hy)); mh.SetReference(''); board.Add(mh)

# ---- outline ------------------------------------------------------------
def line(layer, x1, y1, x2, y2, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2)); s.SetWidth(FromMM(w)); board.Add(s)
for a, b in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]:
    line(pcbnew.Edge_Cuts, *a, *b)

def text(x, y, s, layer=pcbnew.F_SilkS, size=1.5):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetLayer(layer); t.SetPosition(P(x, y))
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size*0.15)); board.Add(t)
text(22, 87, 'DC-UPS 12-40V to 12V 15A rev A', size=1.3)
text(4, 41, 'VIN', size=2); text(100, 41, 'VOUT', size=2)
text(26, 46, 'INPUT CROWBAR', size=1.2); text(100, 58, 'OUTPUT CROWBAR', size=1.2)

# ---- tracks / vias --------------------------------------------------------
def track(layer, pts, width, net):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetLayer(layer); t.SetStart(P(*a)); t.SetEnd(P(*b))
        t.SetWidth(FromMM(width)); t.SetNet(NI[net]); board.Add(t)
def via(x, y, net, d=0.8, drill=0.4):
    v = pcbnew.PCB_VIA(board); v.SetPosition(P(x, y)); v.SetNet(NI[net])
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(pcbnew.F_Cu, FromMM(d)); v.SetDrill(FromMM(drill)); board.Add(v)
def padpos(ref, num):
    for p in FP[ref].Pads():
        if p.GetNumber() == str(num):
            q = p.GetPosition(); return ToMM(q.x) - OX, ToMM(q.y) - OY
    raise KeyError((ref, num))

# input power: terminal -> fuse
track(LF, [padpos('J1', 1), padpos('F1', 1)], 3.0, 'VIN_RAW')

# GND stitching vias next to every SMD GND / GNDA pad
def stitch(netname):
    for ref, pin in nets.get(netname, []):
        fp = FP[ref]
        for p in fp.Pads():
            if p.GetNumber() != pin: continue
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
            if ref == 'U1' and pin == '29': continue
            px, py = ToMM(p.GetPosition().x) - OX, ToMM(p.GetPosition().y) - OY
            sx_, sy_ = ToMM(p.GetSize().x), ToMM(p.GetSize().y)
            cx, cy = ToMM(fp.GetPosition().x) - OX, ToMM(fp.GetPosition().y) - OY
            dx, dy = px - cx, py - cy
            if abs(dx) >= abs(dy): ux, uy, ext = (1 if dx >= 0 else -1), 0, sx_/2
            else: ux, uy, ext = 0, (1 if dy >= 0 else -1), sy_/2
            off = ext + 0.65
            vx, vy = px + ux*off, py + uy*off
            track(LF, [(px, py), (vx, vy)], 0.3, netname)
            via(vx, vy, netname, 0.6, 0.3)
            break
stitch('GND')
# GNDA island on B.Cu (analog ground); NT1 joins it to GND at one point
for ref, pin in nets['GNDA']:
    if ref in ('U1',):
        continue
stitch('GNDA')

# exposed-pad vias of U1 (GNDA)
ux, uy = padpos('U1', 29)
for i in (-2, 0, 2):
    for j in (-1, 1):
        via(ux + j*0.9, uy + i*1.2, 'GNDA', 0.6, 0.3)

# ---- zones ---------------------------------------------------------------
def zone(layer, net, rect_or_pts, prio=0, full=True, clearance=0.3, minw=0.25):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(NI[net])
    pts = rect_or_pts if len(rect_or_pts) > 2 else [(rect_or_pts[0][0], rect_or_pts[0][1]), (rect_or_pts[1][0], rect_or_pts[0][1]),
                                                     (rect_or_pts[1][0], rect_or_pts[1][1]), (rect_or_pts[0][0], rect_or_pts[1][1])]
    ol = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts: ol.Append(P(x, y))
    ol.SetClosed(True); z.Outline().AddOutline(ol)
    z.SetAssignedPriority(prio); z.SetLocalClearance(FromMM(clearance)); z.SetMinThickness(FromMM(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if full else pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z); return z
FULL = [(0.5, 0.5), (W-0.5, H-0.5)]
zone(L2, 'GND', FULL, 0); zone(L3, 'GND', FULL, 0)
zone(LB, 'GNDA', [(54, 46), (100, 84)], 2)       # analog ground island under controller
zone(LB, 'GND', FULL, 1)
zone(LF, 'GND', [(2, 40), (128, 88)], 0, full=False)  # F.Cu ground fill in the low-current area
# F.Cu high-current pours (highest priority first)
zone(LF, 'SW1', [(56.4, 17.0), (74.5, 20.6)], 10)
zone(LF, 'SW2', [(81.0, 17.0), (99.6, 20.6)], 10)
zone(LF, 'RS',  [(56, 25.6), (101, 33.2)], 9)
zone(LF, 'VIN', [(30, 5.5), (64, 5.5), (64, 16), (56, 16), (56, 44), (30, 44)], 5)
zone(LF, 'VOUT', [(90, 5.5), (128.5, 5.5), (128.5, 42), (100, 42), (100, 16), (90, 16)], 5)
zone(LF, 'VOUT_L', [(101, 43), (128.5, 56)], 4)
for cb_ in ('GATE20', 'GATE30'): pass

# zones are filled by kicad-cli (drc --refill-zones --save-board)

pcbnew.ExportSpecctraDSN(board, os.path.join(OUT, 'dc-ups.dsn'))
board.Save(os.path.join(OUT, 'dc-ups.kicad_pcb'))
print('saved; footprints:', len(FP))
