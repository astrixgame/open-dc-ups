#!/usr/bin/env python3
"""Shrink a placed board while keeping the arrangement: repeatedly pulls one side of the parts' bounding box in by STEP;
small parts that would stick out are relocated to the nearest free spot inside (max MAXD mm away, same spacing rules
as tools/compact.py).  Big / hot parts and connectors never move, so they stop the shrinking on their side.
Then the mounting holes are put into free corner spots (inside the parts area if possible) and Edge.Cuts is redrawn.
python3 tools/shrink.py BOARD.kicad_pcb"""
import sys, math
import pcbnew
PCB = sys.argv[1]
GRID, STEP, MAXD, EDGE = 0.25, 1.0, 18.0, 1.0
GAP, HOT_GAP, CAP_GAP, CONN_GAP = 0.5, 1.5, 2.5, 1.5
HOT = {'L1', 'Q1', 'Q2', 'Q6', 'Q5', 'Q21', 'Q31', 'Q80', 'Q86', 'R42', 'R96', 'F1', 'D1', 'D2', 'R20', 'R106', 'U1', 'U2'}
CAPS = {'C7', 'C8', 'C16', 'C17'}
CONN = {'J1', 'J4', 'J5', 'J6'}
HOLES = ['H1', 'H2', 'H3', 'H4']
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}
def rel(f):
    p = f.GetPosition(); f.BuildCourtyardCaches(); cy = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False, False)
    return (mm(bb.GetLeft() - p.x), mm(bb.GetTop() - p.y), mm(bb.GetRight() - p.x), mm(bb.GetBottom() - p.y))
REL = {r: rel(F[r]) for r in F}
POS = {r: [mm(F[r].GetPosition().x), mm(F[r].GetPosition().y)] for r in F}
PARTS = [r for r in F if r not in HOLES]
def area(r): q = REL[r]; return (q[2] - q[0]) * (q[3] - q[1])
MOVABLE = {r for r in PARTS if r not in HOT | CAPS | CONN and area(r) < 40}
def box(r, x=None, y=None):
    x = POS[r][0] if x is None else x; y = POS[r][1] if y is None else y; q = REL[r]
    return (q[0] + x, q[1] + y, q[2] + x, q[3] + y)
def gap(a, c):
    if a in HOT or c in HOT: return CAP_GAP if (a in CAPS or c in CAPS) else HOT_GAP
    if a in CONN or c in CONN: return CONN_GAP
    return GAP
def free(r, x, y, ignore=()):
    me = box(r, x, y)
    for c in PARTS:
        if c == r or c in ignore: continue
        cb = box(c); g = gap(r, c)
        if not (me[2] + g <= cb[0] or cb[2] + g <= me[0] or me[3] + g <= cb[1] or cb[3] + g <= me[1]): return False
    return True
def bbox(refs):
    bs = [box(r) for r in refs]; return [min(q[0] for q in bs), min(q[1] for q in bs), max(q[2] for q in bs), max(q[3] for q in bs)]
def snap(v): return round(round(v / GRID) * GRID, 4)

def relocate(r, lim):
    """nearest free grid spot fully inside lim (x0,y0,x1,y1), within MAXD; returns True if moved"""
    x0, y0 = POS[r]; q = REL[r]; best = None
    n = int(MAXD / GRID)
    for d in range(1, n + 1):                       # rings of growing radius (Chebyshev), nearest first
        cands = []
        for i in range(-d, d + 1):
            for (dx, dy) in ((i, -d), (i, d), (-d, i), (d, i)):
                cands.append((dx * GRID, dy * GRID))
        cands.sort(key=lambda c: math.hypot(*c))
        for dx, dy in cands:
            x, y = snap(x0 + dx), snap(y0 + dy)
            if x + q[0] < lim[0] or y + q[1] < lim[1] or x + q[2] > lim[2] or y + q[3] > lim[3]: continue
            if free(r, x, y): best = (x, y); break
        if best: break
    if not best: return False
    POS[r] = list(best); return True

lim = bbox(PARTS); start = list(lim)
changed = True
while changed:
    changed = False
    for side in (1, 3, 0, 2):                       # top, bottom, left, right
        trial = list(lim); trial[side] += STEP if side < 2 else -STEP
        out = [r for r in PARTS if (box(r)[side] < trial[side] - 1e-6 if side < 2 else box(r)[side] > trial[side] + 1e-6)]
        if any(r not in MOVABLE for r in out): continue
        saved = {r: list(POS[r]) for r in out}
        if all(relocate(r, trial) for r in out):
            lim = trial; changed = True
        else:
            for r, p in saved.items(): POS[r] = p
print('parts area %.1f x %.1f -> %.1f x %.1f mm' % (start[2] - start[0], start[3] - start[1], lim[2] - lim[0], lim[3] - lim[1]))

# mounting holes: nearest free spot to each corner of the parts area (may sit partly outside it)
X0, Y0, X1, Y1 = lim
for h, (cx, cy) in zip(HOLES, ((X0, Y0), (X1, Y0), (X0, Y1), (X1, Y1))):
    if h not in F: continue
    q = REL[h]; hw, hh = q[2] - q[0], q[3] - q[1]
    sx = -1 if cx == X0 else 1; sy = -1 if cy == Y0 else 1
    best = None
    for i in range(0, 120):                        # walk from 'fully inside the corner' outward diagonally
        for j in range(0, 40):
            for (ux, uy) in ((i, j), (j, i)):
                x = snap(cx - sx * hw / 2 + sx * ux * GRID); y = snap(cy - sy * hh / 2 + sy * uy * GRID)
                hb = box(h, x, y)
                if all(hb[2] + GAP <= box(c)[0] or box(c)[2] + GAP <= hb[0] or hb[3] + GAP <= box(c)[1] or box(c)[3] + GAP <= hb[1] for c in PARTS):
                    grow = max(0, hb[2] - X1) + max(0, X0 - hb[0]) + max(0, hb[3] - Y1) + max(0, Y0 - hb[1])
                    if best is None or grow < best[0]: best = (grow, x, y)
        if best and best[0] == 0: break
    POS[h] = [best[1], best[2]]
bb = bbox(list(F))
X0, Y0, X1, Y1 = snap(bb[0] - EDGE - GRID), snap(bb[1] - EDGE - GRID), snap(bb[2] + EDGE + GRID), snap(bb[3] + EDGE + GRID)
for r, (x, y) in POS.items(): F[r].SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
old = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
rect = pcbnew.PCB_SHAPE(b); rect.SetShape(pcbnew.SHAPE_T_RECT); rect.SetLayer(pcbnew.Edge_Cuts); rect.SetWidth(MM(0.1))
rect.SetStart(pcbnew.VECTOR2I(MM(X0), MM(Y0))); rect.SetEnd(pcbnew.VECTOR2I(MM(X1), MM(Y1))); b.Add(rect)
for d in old: b.Remove(d)
pcbnew.SaveBoard(PCB, b)
print('board outline %.2f x %.2f mm' % (X1 - X0, Y1 - Y0))
