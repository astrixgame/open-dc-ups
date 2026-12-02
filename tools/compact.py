#!/usr/bin/env python3
"""Compact a hand placement without changing it: parts slide toward an anchor footprint along X, then Y (several rounds),
processed nearest-first, so no part ever passes another (the arrangement is kept, the gaps shrink).
Courtyard spacing rules: base GAP; HOT parts (power / high current) keep HOT_GAP from everything; electrolytics keep
CAP_GAP from HOT parts; connectors keep CONN_GAP.  Then same-type neighbours are aligned, origins snapped to a 0.25 mm grid,
the Edge.Cuts outline is shrunk to the parts + margin and the mounting holes go to the new corners.
python3 tools/compact.py BOARD.kicad_pcb [ANCHOR_REF]"""
import sys, statistics
import pcbnew
PCB = sys.argv[1]; ANCHOR = sys.argv[2] if len(sys.argv) > 2 else 'L1'
GRID, GAP, HOT_GAP, CAP_GAP, CONN_GAP, EDGE = 0.25, 0.5, 1.5, 2.5, 1.5, 1.0
HOT = {'L1', 'Q1', 'Q2', 'Q6', 'Q5', 'Q21', 'Q31', 'Q80', 'Q86', 'R42', 'R96', 'F1', 'D1', 'D2', 'R20', 'R106', 'U1', 'U2'}
CAPS = {'C7', 'C8', 'C16', 'C17'}
CONN = {'J1', 'J4', 'J5', 'J6'}
HOLES = [r for r in ('H1', 'H2', 'H3', 'H4')]
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(PCB)
F = {f.GetReference(): f for f in b.GetFootprints()}
REFS = [r for r in F if r not in HOLES]

def rel(f):
    p = f.GetPosition(); f.BuildCourtyardCaches(); cy = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False, False)
    return (mm(bb.GetLeft() - p.x), mm(bb.GetTop() - p.y), mm(bb.GetRight() - p.x), mm(bb.GetBottom() - p.y))
REL = {r: rel(F[r]) for r in F}
POS = {r: [mm(F[r].GetPosition().x), mm(F[r].GetPosition().y)] for r in F}
def box(r, x=None, y=None):
    x = POS[r][0] if x is None else x; y = POS[r][1] if y is None else y; q = REL[r]
    return (q[0] + x, q[1] + y, q[2] + x, q[3] + y)
def gap(a, c):
    if a in HOT or c in HOT:
        return CAP_GAP if (a in CAPS or c in CAPS) else HOT_GAP
    if a in CONN or c in CONN: return CONN_GAP
    return GAP
def snap(v): return round(round(v / GRID) * GRID, 4)

def compact(axis, rounds=1):
    ax = POS[ANCHOR][axis]
    for _ in range(rounds):
        for r in sorted(REFS, key=lambda r: abs(POS[r][axis] - ax)):
            if r == ANCHOR: continue
            d = ax - POS[r][axis]
            if abs(d) < GRID: continue
            sgn = 1 if d > 0 else -1; me = box(r); o = 1 - axis
            best = abs(d)                       # never move past the anchor line
            for c in REFS:
                if c == r: continue
                cb = box(c); g = gap(r, c)
                if me[o] >= cb[o + 2] + g or cb[o] >= me[o + 2] + g: continue   # no overlap on the other axis
                cc, mc = (cb[axis] + cb[axis + 2]) / 2, (me[axis] + me[axis + 2]) / 2
                if sgn > 0 and cc > mc: free = cb[axis] - me[axis + 2] - g          # anything ahead blocks,
                elif sgn < 0 and cc < mc: free = me[axis] - cb[axis + 2] - g        # even if already touching
                else: continue
                best = min(best, free)
            step = max(0.0, best)
            step = int(step / GRID) * GRID      # stay on the grid, never into the gap
            if step > 0: POS[r][axis] = round(POS[r][axis] + sgn * step, 4)

for rnd in range(4):
    compact(0); compact(1)

# align same-footprint neighbours (only if the move collides with nothing)
def collides(r, x, y):
    me = box(r, x, y)
    for c in REFS:
        if c == r: continue
        cb = box(c); g = gap(r, c)
        if not (me[2] + g <= cb[0] or cb[2] + g <= me[0] or me[3] + g <= cb[1] or cb[3] + g <= me[1]): return True
    return False
fpid = {r: F[r].GetFPIDAsString() for r in REFS}
for axis in (0, 1):
    o = 1 - axis
    for r in REFS:
        grp = [q for q in REFS if fpid[q] == fpid[r] and abs(POS[q][axis] - POS[r][axis]) <= 0.8 and abs(POS[q][o] - POS[r][o]) <= 10]
        if len(grp) < 2: continue
        v = snap(statistics.median(POS[q][axis] for q in grp))
        for q in grp:
            nx, ny = (v, POS[q][1]) if axis == 0 else (POS[q][0], v)
            if not collides(q, nx, ny): POS[q][axis] = v
for r in REFS:
    x, y = snap(POS[r][0]), snap(POS[r][1])
    if not collides(r, x, y): POS[r] = [x, y]

# new outline = parts bbox + margin; holes into the corners (pushed outward until free)
bx = [box(r) for r in REFS]
X0, Y0, X1, Y1 = min(q[0] for q in bx) - EDGE, min(q[1] for q in bx) - EDGE, max(q[2] for q in bx) + EDGE, max(q[3] for q in bx) + EDGE
corners = {'H1': (X0, Y0, -1, -1), 'H2': (X1, Y0, 1, -1), 'H3': (X0, Y1, -1, 1), 'H4': (X1, Y1, 1, 1)}
for h, (cx, cy, sx, sy) in corners.items():
    if h not in F: continue
    w = REL[h]; hw, hh = w[2] - w[0], w[3] - w[1]
    hx, hy = cx - sx * (hw / 2 + 0.5), cy - sy * (hh / 2 + 0.5)    # hole tucked into the corner
    for _ in range(200):
        hb = box(h, hx, hy)
        if not any(not (hb[2] + GAP <= q[0] or q[2] + GAP <= hb[0] or hb[3] + GAP <= q[1] or q[3] + GAP <= hb[1]) for q in bx): break
        hx += sx * GRID; hy += sy * GRID
    POS[h] = [snap(hx), snap(hy)]
allb = [box(r) for r in F]
X0, Y0 = min(q[0] for q in allb) - EDGE, min(q[1] for q in allb) - EDGE
X1, Y1 = max(q[2] for q in allb) + EDGE, max(q[3] for q in allb) + EDGE
X0, Y0, X1, Y1 = snap(X0 - GRID), snap(Y0 - GRID), snap(X1 + GRID), snap(Y1 + GRID)

for r, (x, y) in POS.items(): F[r].SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
old = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
rect = pcbnew.PCB_SHAPE(b); rect.SetShape(pcbnew.SHAPE_T_RECT); rect.SetLayer(pcbnew.Edge_Cuts); rect.SetWidth(MM(0.1))
rect.SetStart(pcbnew.VECTOR2I(MM(X0), MM(Y0))); rect.SetEnd(pcbnew.VECTOR2I(MM(X1), MM(Y1))); b.Add(rect)
for d in old: b.Remove(d)
pcbnew.SaveBoard(PCB, b)
print('board %.2f x %.2f mm (outline at %.2f, %.2f)' % (X1 - X0, Y1 - Y0, X0, Y0))
