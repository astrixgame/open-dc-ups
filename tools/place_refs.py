#!/usr/bin/env python3
"""Place every reference designator on F.Silkscreen where it is readable, WITHOUT moving any footprint.
For each part, candidate spots around its courtyard are tried (above, below, left, right, corners; 0 or 90 deg;
1.0 mm text, falling back to 0.8 mm, JLCPCB's minimum) and the first one that is free is taken.  "Free" means
off every pad (0.25 mm margin), off other parts' courtyards (so it is not hidden under a part), clear of all
silkscreen lines (0.15 mm) and of the references already placed, and inside the board edge (0.5 mm).
python3 tools/place_refs.py BOARD.kicad_pcb"""
import sys, math
import pcbnew
PCB = sys.argv[1]
mm, MM = pcbnew.ToMM, pcbnew.FromMM
PAD_M, SILK_M, TXT_M, EDGE_M = 0.25, 0.15, 0.2, 0.5
b = pcbnew.LoadBoard(PCB)
FP = list(b.GetFootprints())
E = b.GetBoardEdgesBoundingBox(); EX0, EY0, EX1, EY1 = mm(E.GetLeft()) + EDGE_M, mm(E.GetTop()) + EDGE_M, mm(E.GetRight()) - EDGE_M, mm(E.GetBottom()) - EDGE_M
def R(bb): return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
def hit(a, c, m=0.0): return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])

pads, crt, segs = [], {}, []
for f in FP:
    for p in f.Pads(): pads.append(R(p.GetBoundingBox()))
    f.BuildCourtyardCaches(); cy = f.GetCourtyard(pcbnew.F_CrtYd)
    crt[f.GetReference()] = R(cy.BBox()) if cy.OutlineCount() else R(f.GetBoundingBox(False, False))
    for g in f.GraphicalItems():                      # the footprint's own silkscreen drawing (outlines, pin-1 marks)
        if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == 'PCB_SHAPE':
            w = mm(g.GetWidth()) / 2
            if g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
                s, e = g.GetStart(), g.GetEnd(); segs.append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), w))
            else:
                bb = R(g.GetBoundingBox()); segs += [(bb[0], bb[1], bb[2], bb[1], w), (bb[2], bb[1], bb[2], bb[3], w),
                                                     (bb[2], bb[3], bb[0], bb[3], w), (bb[0], bb[3], bb[0], bb[1], w)]
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.F_SilkS and d.GetClass() == 'PCB_SHAPE':
        s, e = d.GetStart(), d.GetEnd(); segs.append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(d.GetWidth()) / 2))

def seg_hits(t, sg, m):
    x0, y0, x1, y1, w = sg; m += w
    if max(x0, x1) < t[0] - m or min(x0, x1) > t[2] + m or max(y0, y1) < t[1] - m or min(y0, y1) > t[3] + m: return False
    n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.2))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; y = y0 + (y1 - y0) * i / n
        if t[0] - m <= x <= t[2] + m and t[1] - m <= y <= t[3] + m: return True
    return False

placed, report = [], {'ok': 0, 'small': 0, 'compromise': 0, 'kept': 0}
def text_box(ref, x, y, ang, size):
    ref.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); ref.SetTextThickness(MM(0.15 if size >= 1.0 else 0.13))
    ref.SetTextAngleDegrees(ang); ref.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    return R(ref.GetBoundingBox())
def ok(t, me, strict=True):
    if t[0] < EX0 or t[1] < EY0 or t[2] > EX1 or t[3] > EY1: return False
    if any(hit(t, p, PAD_M) for p in pads): return False
    if any(hit(t, q, TXT_M if strict else 0.05) for q in placed): return False
    if any(seg_hits(t, s, SILK_M if strict else 0.02) for s in segs): return False
    if strict and any(hit(t, c, 0.0) for r, c in crt.items() if r != me): return False
    if hit(t, crt[me], 0.0): return False
    return True

# small, crowded parts first; big parts have room around them
order = sorted(FP, key=lambda f: (crt[f.GetReference()][2] - crt[f.GetReference()][0]) * (crt[f.GetReference()][3] - crt[f.GetReference()][1]))
for f in order:
    ref = f.Reference(); me = f.GetReference()
    if not ref.IsVisible(): continue
    x0, y0, x1, y1 = crt[me]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    old = (ref.GetPosition(), ref.GetTextAngleDegrees(), ref.GetTextSize(), ref.GetTextThickness())
    done = None
    for strict in (True, False):
        for size in (1.0, 0.8):
            for g in (0.15, 0.6, 1.2, 2.0, 3.0):
                for ang in (0, 90):
                    t0 = text_box(ref, 0, 0, ang, size); w, h = t0[2] - t0[0], t0[3] - t0[1]
                    cands = [(cx, y0 - g - h / 2), (cx, y1 + g + h / 2), (x0 + w / 2, y0 - g - h / 2), (x1 - w / 2, y0 - g - h / 2),
                             (x0 + w / 2, y1 + g + h / 2), (x1 - w / 2, y1 + g + h / 2), (x0 - g - w / 2, cy), (x1 + g + w / 2, cy),
                             (x0 - g - w / 2, y0 + h / 2), (x1 + g + w / 2, y0 + h / 2), (x0 - g - w / 2, y1 - h / 2), (x1 + g + w / 2, y1 - h / 2)]
                    if ang == 90: cands = cands[6:] + cands[:6]          # vertical text: prefer the sides
                    for (x, y) in cands:
                        x, y = round(x * 20) / 20, round(y * 20) / 20
                        t = text_box(ref, x, y, ang, size)
                        if ok(t, me, strict): done = (t, size, strict); break
                    if done: break
                if done: break
            if done: break
        if done: break
    if not done:                                     # last resort: on the part's own body, between its pads
        for size in (1.0, 0.8):
            for ang in (0, 90):
                t = text_box(ref, round(cx * 20) / 20, round(cy * 20) / 20, ang, size)
                if not (t[0] < EX0 or t[1] < EY0 or t[2] > EX1 or t[3] > EY1) and not any(hit(t, p, PAD_M) for p in pads) \
                   and not any(hit(t, q, TXT_M) for q in placed):
                    done = (t, size, False); report.setdefault('on body', 0); report['on body'] += 1; break
            if done: break
        if done: placed.append(done[0]); continue
    if not done:                                     # least-bad spot: never on a pad / off the board, fewest overlaps
        best = None
        for size in (0.8, 1.0):
            for g in (0.15, 0.6, 1.2, 2.0):
                for ang in (0, 90):
                    t0 = text_box(ref, 0, 0, ang, size); w, h = t0[2] - t0[0], t0[3] - t0[1]
                    for (x, y) in [(cx, y0 - g - h / 2), (cx, y1 + g + h / 2), (x0 - g - w / 2, cy), (x1 + g + w / 2, cy),
                                   (x0 + w / 2, y0 - g - h / 2), (x1 - w / 2, y1 + g + h / 2)]:
                        x, y = round(x * 20) / 20, round(y * 20) / 20; t = text_box(ref, x, y, ang, size)
                        if t[0] < EX0 or t[1] < EY0 or t[2] > EX1 or t[3] > EY1 or any(hit(t, p, PAD_M) for p in pads): continue
                        pen = 3 * sum(hit(t, q, 0.05) for q in placed) + 2 * sum(seg_hits(t, s2, 0.02) for s2 in segs) + \
                              sum(hit(t, c, 0.0) for r2, c in crt.items() if r2 != me) + 0.1 * g
                        if best is None or pen < best[0]: best = (pen, x, y, ang, size)
        if best:
            t = text_box(ref, best[1], best[2], best[3], best[4]); done = (t, best[4], False)
            report.setdefault('least-bad', 0); report['least-bad'] += 1; placed.append(t); continue
    if done:
        placed.append(done[0]); report['ok' if done[2] and done[1] == 1.0 else ('small' if done[2] else 'compromise')] += 1
    else:
        ref.SetPosition(old[0]); ref.SetTextAngleDegrees(old[1]); ref.SetTextSize(old[2]); ref.SetTextThickness(old[3])
        placed.append(R(ref.GetBoundingBox())); report['kept'] += 1; print('no free spot:', me)
pcbnew.SaveBoard(PCB, b)
print(report)
