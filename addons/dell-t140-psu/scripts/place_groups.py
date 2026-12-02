#!/usr/bin/env python3
"""Initial placement by functional group (power flows left -> right).  Keeps J1 and H1-H4 where the user put them,
packs every group into its own area in tidy rows (courtyards never overlap, origins on a 0.25 mm grid).
python3 scripts/place_groups.py [BOARD]   (default: dell-t140-psu.kicad_pcb)"""
import sys, os, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'dell-t140-psu.kicad_pcb')
G, GAP = 0.25, 0.6
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}
FIXED = ['H1', 'H2', 'H3', 'H4']
mm = pcbnew.ToMM; MM = pcbnew.FromMM
def snap(v): return round(round(v / G) * G, 4)

_REL = {}
def rel_box(f, rot):
    """courtyard bbox relative to the footprint origin at rotation rot (cached; one pcbnew call per footprint)"""
    k = (f.GetReference(), rot)
    if k not in _REL:
        f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(0, 0))
        f.BuildCourtyardCaches(); cy = f.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False, False)
        _REL[k] = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
    return _REL[k]
def box_at(f, x, y, rot):
    r = rel_box(f, rot); return (r[0] + x, r[1] + y, r[2] + x, r[3] + y)
def cur_box(f):
    x, y, rot = mm(f.GetPosition().x), mm(f.GetPosition().y), f.GetOrientationDegrees()
    bx = box_at(f, x, y, rot); f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); return bx
def hit(a, c, gap=GAP):
    return not (a[2] + gap <= c[0] or c[2] + gap <= a[0] or a[3] + gap <= c[1] or c[3] + gap <= a[1])

E = b.GetBoardEdgesBoundingBox(); EX0, EY0, EX1, EY1 = mm(E.GetLeft()) + 1, mm(E.GetTop()) + 1, mm(E.GetRight()) - 1, mm(E.GetBottom()) - 1
OBST = [cur_box(F[r]) for r in FIXED]

# group -> (area x0, y0, x1, y1), ordered parts, rotation overrides
GROUPS = [
 ('input conn', (EX0, 50, 79, 84),  ['J1']),
 ('hot-swap',   (80, EY0, 127, 57),  ['F1', 'D1', 'R96', 'Q5', 'D2', 'C90', 'U2', 'R97', 'R98', 'R99', 'R100', 'R101', 'R102', 'R103', 'C89', 'C91']),
 ('input caps', (80, 58, 111, 84),   ['C7', 'C8', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C93']),
 ('buck',       (111, 58, 129, 84),  ['Q1', 'Q2', 'Q6', 'U1', 'C70', 'C68', 'C94', 'C92', 'R105', 'R104', 'R63', 'R64', 'C63', 'C64', 'R60', 'R61', 'NT1', 'R72']),
 ('inductor',   (129, EY0, 162, 72), ['L1']),
 ('output',     (162, EY0, 199, 72), ['R42', 'C16', 'C17', 'C10', 'C11', 'C12', 'C13', 'C14', 'C15', 'C18', 'C69', 'F2']),
 ('in crowbar', (EX0, 85, 129, EY1), ['Q21', 'Q20', 'U20', 'D20', 'R20', 'C20', 'R21', 'R22', 'C21', 'R23', 'R24', 'R25', 'R26', 'C22', 'D81']),
 ('out crowbar + latch', (129, 73, 199, EY1), ['Q31', 'Q30', 'U30', 'R31', 'R32', 'C31', 'R33', 'R34', 'R35', 'R36', 'C32', 'D82',
                                               'Q83', 'R89', 'R90', 'Q84', 'R94', 'R95', 'C88', 'Q85', 'R92', 'R93', 'R91', 'R107', 'Q87', 'R106', 'D3']),
 ('server I/F', (199, EY0, EX1, EY1), ['J4', 'J5', 'Q80', 'Q86', 'C80', 'R80', 'R81', 'Q81', 'Q82', 'R82', 'R83', 'R84', 'C81', 'C82',
                                       'F2x', 'U82', 'C83', 'C84', 'C86', 'C87', 'U80', 'U81', 'R85', 'C85', 'D80', 'R86', 'R88', 'R108', 'D4', 'J6', 'Q88', 'R109']),
]
ROT = {'J4': None, 'J5': None, 'J1': 90}                     # None = keep the user's rotation
placed, report = set(FIXED), []
for name, (x0, y0, x1, y1), refs in GROUPS:
    refs = [r for r in refs if r in F and r not in placed]
    cx, cy, rowh = x0, y0, 0.0
    for r in refs:
        f = F[r]; rot = f.GetOrientationDegrees() if ROT.get(r, 0) is None else ROT.get(r, 0)
        bx = rel_box(f, rot); w, h = bx[2] - bx[0], bx[3] - bx[1]
        if r == 'R42':                              # sits right at L1 pad 2 (CS_P) so the output path stays short
            L = F['L1']; p2 = [pd for pd in L.Pads() if pd.GetNumber() == '2'][0].GetPosition()
            px, py = snap(mm(p2.x) + 10.5), snap(mm(p2.y)); cand = box_at(f, px, py, 0)
            if not [o for o in OBST if hit(cand, o)]:
                f.SetOrientationDegrees(0); f.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py))); OBST.append(cand); placed.add(r); continue
        ok = False
        while cy + h <= y1 + 1e-6:
            if cx + w > x1 + 1e-6:
                cx, cy, rowh = x0, cy + rowh + GAP, 0.0; continue
            px, py = snap(cx - bx[0]), snap(cy - bx[1])
            cand = box_at(f, px, py, rot)
            blk = [o for o in OBST if hit(cand, o)]
            if not blk:
                f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
                OBST.append(cand); placed.add(r); ok = True
                cx = cand[2] + GAP; rowh = max(rowh, cand[3] - cy); break
            cx = max(cx + G, max(o[2] for o in blk) + GAP)
        if not ok: report.append((name, r))
# anything not in a group stays where it is but must not overlap
left = [r for r in F if r not in placed]
pcbnew.SaveBoard(PCB, b)
print('placed %d footprints; did not fit: %s; untouched: %s' % (len(placed) - len(FIXED), report, left))
