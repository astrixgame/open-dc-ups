#!/usr/bin/env python3
"""dc-ups board: 100 x 100 mm, 4 layers (F.Cu parts+pours / In1 GND / In2 signals / B.Cu GND+signals).
Pours are scripted, GND is stitched to In1, signals are left to the autorouter (see make_dsn)."""
import sys as _g
if '--force' not in _g.argv:
    _g.exit('REFUSING: the project schematic/PCB are now the user\'s hand-edited files. Run with --force only to regenerate from scratch.')

import sys, os, math, re
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools'))
import pcbnew, netl
from pcbnew import VECTOR2I, FromMM, ToMM

import os; ROOT = os.getcwd()  # run from the board folder
OX, OY = 50.0, 50.0
W, H = 100.0, 100.0
comps, nets_raw = netl.load(keep_slash=True)
RAW = {k.lstrip('/'): k for k in nets_raw}                  # stripped -> real schematic net name (keeps parity)
nets = {k.lstrip('/'): v for k, v in nets_raw.items()}
board = pcbnew.BOARD()
board.SetCopperLayerCount(4)
board.SetEnabledLayers(board.GetEnabledLayers())

# JLCPCB 4-layer, 1 oz outer / 0.5 oz inner: design with margin over the 0.09/0.09 mm process limit
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = FromMM(0.15); ds.m_MinClearance = FromMM(0.2)
ds.m_ViasMinSize = FromMM(0.6); ds.m_ViasMinDrill = FromMM(0.3); ds.m_MinThroughDrill = FromMM(0.3)
ds.m_CopperEdgeClearance = FromMM(0.4); ds.m_HoleToHoleMin = FromMM(0.4)
ds.m_ViasMinAnnularWidth = FromMM(0.15)
ds.SetCustomTrackWidth(FromMM(0.25)); ds.SetCustomViaSize(FromMM(0.6)); ds.SetCustomViaDrill(FromMM(0.3))

def P(x, y): return VECTOR2I(FromMM(OX + x), FromMM(OY + y))
LF, L2, L3, LB = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
NI = {}
for name in nets:
    n = pcbnew.NETINFO_ITEM(board, RAW[name]); board.Add(n); NI[name] = n
pin2net = {(r, p): n for n, nodes in nets.items() for r, p in nodes}

# ------------------------------------------------------------------ placement (x, y, rot)
PL = {}
def at(ref, x, y, rot=0): PL[ref] = (x, y, rot)
# --- input
at('J1', 11, 17, 90); at('F1', 28, 13, 0); at('D1', 41, 6, 0)
at('C7', 37, 24, 90); at('C8', 37, 37.5, 90)
for i, r in enumerate(['C1', 'C2', 'C3', 'C4', 'C5', 'C6']): at(r, 47.5 + 4.6*(i % 2), 13.5 + 7.6*(i//2), 90)
# --- bridge (TI layout: QH1/QL1 left, QL2/QH2 right, L1 across, RSENSE below)
at('Q1', 62, 13, 90); at('Q2', 62, 22.1, 90); at('Q3', 91, 13, 90); at('Q4', 91, 22.1, 90)
at('L1', 76.5, 17.5, 0)
at('R40', 86, 36, 270)
# --- output
for i, r in enumerate(['C10', 'C11', 'C12', 'C13', 'C14', 'C15']): at(r, 93.4 + 3.9*(i % 2), 31 + 7.6*(i//2), 90)
at('C16', 83, 47, 90); at('C17', 83, 60, 90)
at('R42', 95.5, 69, 270); at('C18', 97.8, 76.5, 270)
# --- server interface (bottom right)
at('Q80', 76, 74.5, 180); at('F2', 91, 81, 0)
at('J4', 54, 91.5, 0); at('J5', 84, 91.5, 0)
at('C81', 74.5, 82, 90); at('C82', 74.5, 89, 90)
# --- controller
at('U1', 70, 47, 90); at('NT1', 62, 40, 0); at('D90', 58, 50, 0)
ctrl = ['R60', 'R61', 'R62', 'R63', 'C60', 'C61', 'C62', 'R64', 'C63', 'C64', 'R65', 'R66', 'R67', 'C65',
        'R68', 'R69', 'C66', 'R72']
for i, r in enumerate(ctrl):
    row, col = divmod(i, 10)
    at(r, 41 + 4.0*col, 57 + 4.6*row, 90)
# --- logic / 12VSB
logic_p = ['R80', 'C80', 'R81', 'R82', 'R83', 'R84', 'R85', 'C85', 'D80', 'C86', 'C87', 'R86', 'R88', 'C83', 'C84', 'D81', 'D82', 'R89', 'R90']
for i, r in enumerate(logic_p):
    row, col = divmod(i, 7)
    at(r, 4 + 3.9*col, 70 + 4.8*row, 90)
for i, r in enumerate(['Q81', 'Q82', 'Q83', 'U80', 'U81', 'U82']): at(r, 4 + 5.6*i, 86, 0)
# --- input crowbar (bottom left)
cb = ['R20', 'D20', 'C20', 'R21', 'R22', 'C21', 'U20', 'R23', 'R24', 'Q20', 'R25', 'R26', 'C22']
for i, r in enumerate(cb):
    row, col = divmod(i, 6)
    at(r, 6 + 5.5*col, 58 + 6.0*row, 90 if not r.startswith(('U', 'Q')) else 0)
at('R20', 6, 58, 90); at('Q21', 30, 93, 0)
# --- output crowbar
cc = ['R31', 'R32', 'C31', 'U30', 'R33', 'R34', 'Q30', 'R35', 'R36', 'C32']
for i, r in enumerate(cc):
    row, col = divmod(i, 3)
    at(r, 41 + 5.5*col, 66 + 5.5*row, 90 if not r.startswith(('U', 'Q')) else 0)
at('Q31', 84, 74.5, 0)

for _r in ['R50','R51','R52','R53','C70','C71','C68','C69','R70','R71','C67']: PL[_r] = (50, 90, 0)
# ------------------------------------------------------------------ footprints
def load(fpid):
    lib, name = fpid.split(':')
    d = ROOT + '/dcups.pretty' if lib == 'dcups' else '/usr/share/kicad/footprints/' + lib + '.pretty'
    return pcbnew.FootprintLoad(d, name)
FP = {}; missing = []
for ref, c in comps.items():
    if ref.startswith('#') or ref.startswith('H'): continue
    if ref not in PL: missing.append(ref); continue
    fp = load(c['fp']); fp.SetReference(ref); fp.SetValue(c['value'])
    _lib, _nm = c['fp'].split(':'); fp.SetFPID(pcbnew.LIB_ID(_lib, _nm))
    x, y, rot = PL[ref]; fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
    if c.get('uuid'): fp.SetPath(pcbnew.KIID_PATH('/' + c['uuid']))
    for pad in fp.Pads():
        n = pin2net.get((ref, pad.GetNumber()))
        if n: pad.SetNet(NI[n])
    board.Add(fp); FP[ref] = fp
print('unplaced:', missing)
for k, (hx, hy) in enumerate([(4, 46), (96, 4), (4, 96), (96, 96)]):
    ref = 'H%d' % (k + 1)
    mh = pcbnew.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty', 'MountingHole_3.2mm_M3')
    mh.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_3.2mm_M3'))
    mh.SetPosition(P(hx, hy)); mh.SetReference(ref)
    if ref in comps and comps[ref].get('uuid'): mh.SetPath(pcbnew.KIID_PATH('/' + comps[ref]['uuid']))
    board.Add(mh)

def seg(layer, x1, y1, x2, y2, w=0.1):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
    s.SetStart(P(x1, y1)); s.SetEnd(P(x2, y2)); s.SetWidth(FromMM(w)); board.Add(s)
for a, b in [((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))]: seg(pcbnew.Edge_Cuts, *a, *b)

def text(x, y, s, size=1.2, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetLayer(layer); t.SetPosition(P(x, y))
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(size*0.15)); board.Add(t)
text(30, 97.5, 'DC-UPS rev C  12-40V > 12V/12A', 1.2)
text(4, 24.5, 'VIN', 1.5); text(88, 5, 'VOUT', 1.5)
text(48, 84.8, 'J4: 1=12VSB 2,3,6=GND 4=PWR_OK 5=PS_ON 7,8=12V', 0.8)
text(48, 86.2, 'NOT A GPU CONNECTOR', 1.0)

# ------------------------------------------------------------------ helpers
def padpos(ref, num):
    for p in FP[ref].Pads():
        if p.GetNumber() == str(num):
            q = p.GetPosition(); return ToMM(q.x) - OX, ToMM(q.y) - OY
    raise KeyError((ref, num))
def padsof(netname, refs=None):
    out = []
    for r, p in nets[netname]:
        if refs and r not in refs: continue
        for pad in FP[r].Pads() if r in FP else []:
            if pad.GetNumber() == p:
                bb = pad.GetBoundingBox()
                out.append((ToMM(bb.GetLeft()) - OX, ToMM(bb.GetTop()) - OY, ToMM(bb.GetRight()) - OX, ToMM(bb.GetBottom()) - OY))
    return out
def track(layer, pts, width, net):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetLayer(layer); t.SetStart(P(*a)); t.SetEnd(P(*b))
        t.SetWidth(FromMM(width)); t.SetNet(NI[net]); board.Add(t)
def via(x, y, net, d=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board); v.SetPosition(P(x, y)); v.SetNet(NI[net]); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(pcbnew.F_Cu, FromMM(d)); v.SetDrill(FromMM(drill)); board.Add(v)


# ------------------------------------------------------------------ near-U1 auto placement (datasheet 11.1)
def rect_of(fp, pad=0.0):
    bb = fp.GetBoundingBox(False)
    return [ToMM(bb.GetLeft()) - OX - pad, ToMM(bb.GetTop()) - OY - pad, ToMM(bb.GetRight()) - OX + pad, ToMM(bb.GetBottom()) - OY + pad]
def hit(a, b): return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
NEAR = ['C68', 'C70', 'C71', 'C69', 'R50', 'R53', 'R51', 'R52', 'R70', 'R71', 'C67']
def u1pad(n): return padpos('U1', n)
def mid(a, b): pa, pb = u1pad(a), u1pad(b); return ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
TARGET = {'R50': u1pad(27), 'R51': u1pad(25), 'R52': u1pad(19), 'R53': u1pad(21),
          'C70': mid(26, 28), 'C71': mid(20, 18), 'C68': mid(23, 22), 'C69': u1pad(24),
          'R70': u1pad(16), 'R71': u1pad(15), 'C67': mid(15, 16)}
FORBID = [[57, 24.4, 94.7, 33.6], [30, 4, 66.7, 16.4], [30, 16.4, 56.7, 44.5], [78, 35.8, 99.7, 68.5], [86.3, 4, 99.7, 36]]
placed = [rect_of(f, 0.3) for r, f in FP.items() if r not in NEAR]
for r in NEAR:
    fp = FP[r]; tx, ty = TARGET[r]; best = None
    for rad in [i * 0.4 for i in range(0, 30)]:
        for ang in range(0, 360, 20):
            cx, cy = tx + rad * math.cos(math.radians(ang)), ty + rad * math.sin(math.radians(ang))
            for rot in (0, 90):
                fp.SetPosition(P(round(cx, 1), round(cy, 1))); fp.SetOrientationDegrees(rot)
                rc = rect_of(fp, 0.3)
                if rc[0] < 1.5 or rc[1] < 1.5 or rc[2] > W - 1.5 or rc[3] > H - 1.5: continue
                if any(hit(rc, q) for q in placed) or any(hit(rc, q) for q in FORBID): continue
                best = (round(cx, 1), round(cy, 1), rot, rc); break
            if best: break
        if best: break
    if best is None: print('PLACER FAILED', r); continue
    fp.SetPosition(P(best[0], best[1])); fp.SetOrientationDegrees(best[2]); placed.append(best[3])

# ------------------------------------------------------------------ GND stitching: via beside every GND/GNDA-free SMD pad
def stitch(netname, skip=()):
    for ref, pin in nets.get(netname, []):
        if ref in skip: continue
        fp = FP[ref]
        for p in fp.Pads():
            if p.GetNumber() != pin or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
            px, py = ToMM(p.GetPosition().x) - OX, ToMM(p.GetPosition().y) - OY
            sx_, sy_ = ToMM(p.GetSize().x), ToMM(p.GetSize().y)
            cx, cy = ToMM(fp.GetPosition().x) - OX, ToMM(fp.GetPosition().y) - OY
            dx, dy = px - cx, py - cy
            if abs(dx) >= abs(dy): ux, uy, ext = (1 if dx >= 0 else -1), 0, sx_/2
            else: ux, uy, ext = 0, (1 if dy >= 0 else -1), sy_/2
            off = ext + (1.4 if ref == 'U1' else 0.6)
            vx, vy = px + ux*off, py + uy*off
            track(LF, [(px, py), (vx, vy)], 0.25, netname); via(vx, vy, netname)
            break
stitch('GND')
# big GND pads: extra vias on the shunt and the FET-less heavy returns
for ref in ('R40',):
    x, y = padpos(ref, 2)
    for dx in (-1.2, 0, 1.2): via(x + dx, y + 1.4, 'GND', 0.8, 0.4)
# input path: XT60 (+) -> fuse pad 1, 4 mm wide
(x1, y1), (x2, y2) = padpos('J1', 2), padpos('F1', 1)
track(LF, [(x1, y1), (x2, y1 if abs(y1 - y2) < 0.01 else y1), (x2, y2)], 4.0, 'VIN_RAW')

# ------------------------------------------------------------------ zones
POURS = []
def zone(layer, net, pts, prio=0, full=True, clr=0.3, minw=0.25):
    if layer == LF and net not in ('GND',): POURS.append({'net': net, 'pts': pts})
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(NI[net])
    ol = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts: ol.Append(P(x, y))
    ol.SetClosed(True); z.Outline().AddOutline(ol)
    z.SetAssignedPriority(prio); z.SetLocalClearance(FromMM(clr)); z.SetMinThickness(FromMM(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if full else pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z); return z
def rectpts(x1, y1, x2, y2): return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
FULL = rectpts(0.4, 0.4, W - 0.4, H - 0.4)
zone(L2, 'GND', FULL, 0); zone(LB, 'GND', FULL, 0)
zone(LF, 'GND', rectpts(1, 40, 99, 99), 0, full=False)       # F.Cu ground fill, low-current area
# high-current pours on F.Cu
zone(LF, 'SW1', [(58.2, 16.0), (64.2, 16.0), (64.2, 17.2), (71.5, 17.2), (71.5, 21.5), (58.2, 21.5)], 10)
zone(LF, 'SW2', [(81.5, 17.2), (87.8, 17.2), (87.8, 16.0), (93.8, 16.0), (93.8, 21.5), (81.5, 21.5)], 10)
zone(LF, 'RS',  rectpts(57, 24.6, 94.5, 33.3), 9)
zone(LF, 'VIN', [(30, 4.5), (66.5, 4.5), (66.5, 16.2), (56.5, 16.2), (56.5, 44), (30, 44)], 5)
zone(LF, 'VOUT', [(86.5, 4.5), (99.5, 4.5), (99.5, 68), (78, 68), (78, 36), (93.8, 36), (93.8, 16.2), (86.5, 16.2)], 5)
zone(LF, 'VOUT_L', [(78.4, 70), (99.5, 70), (99.5, 78), (90, 78), (90, 82.8), (87, 82.8), (87, 78), (78.4, 78)], 4)
zone(LF, 'V12_MAIN', [(71.5, 70.5), (77.6, 70.5), (77.6, 94.0), (89.7, 94.0), (89.7, 99.3), (60.9, 99.3), (60.9, 94.0), (71.5, 94.0)], 6)

import json
json.dump({'pours': POURS}, open(ROOT + '/ds/pours.json', 'w'))
board.Save(ROOT + '/dc-ups.kicad_pcb')
print('saved; footprints', len(FP))
