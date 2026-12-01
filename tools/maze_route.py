#!/usr/bin/env python3
"""Small 2-layer grid router to finish what the autorouter left.
Board must be zone-filled first (tools/fill.py).  usage: maze_route.py BOARD.kicad_pcb [--dry]
Finds every net whose copper (pads+tracks+vias+zone fill) is split into >1 piece and joins the pieces with A*.
F.Cu zone fills of other nets are hard obstacles (never cut a power pour); B.Cu GND/GNDA fills may be crossed
(the refill flows around the new track).  Clearances follow each net's netclass."""
import sys, math, heapq, collections, time
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
import pcbnew
from pcbnew import ToMM, FromMM, VECTOR2I

BOARD = sys.argv[1]; DRY = '--dry' in sys.argv
RES = float(next((a.split('=')[1] for a in sys.argv if a.startswith('--res=')), 0.05))   # mm per cell
b = pcbnew.LoadBoard(BOARD)
import os as _o; sys.path.insert(0, _o.path.dirname(__file__)); import netclass; NCLS = netclass.load(BOARD)
ds = b.GetDesignSettings()
EDGE = ToMM(ds.m_CopperEdgeClearance); HOLE_CLR = ToMM(ds.m_HoleClearance)
VIA_D, VIA_DR = 0.6, 0.3
RIP = next((a.split('=')[1] for a in sys.argv if a.startswith('--ripup=')), None)
ORDER = next((a.split('=')[1].split(',') for a in sys.argv if a.startswith('--order=')), [])
if RIP:
    zone_nets = {z.GetNetname() for z in b.Zones()}
    ripnets = set()
    for fp in b.GetFootprints():
        if fp.GetReference() == RIP:
            for p in fp.Pads():
                n = p.GetNetname()
                if n and n not in zone_nets and n.lstrip('/') not in ('GND', 'GNDA'): ripnets.add(n)
    dels = [t for t in b.GetTracks() if t.GetNetname() in ripnets]
    for t in dels: b.Remove(t)
    print('ripped up', len(dels), 'track/via items on', len(ripnets), 'nets:', sorted(n.lstrip('/') for n in ripnets))
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = ToMM(bb.GetLeft()), ToMM(bb.GetTop())
NX = int(math.ceil(ToMM(bb.GetWidth()) / RES)) + 1; NY = int(math.ceil(ToMM(bb.GetHeight()) / RES)) + 1
LAYERS = [pcbnew.F_Cu, pcbnew.B_Cu]; LN = {pcbnew.F_Cu: 'F', pcbnew.B_Cu: 'B'}
SOFT_ZONE_NETS = {'GND', 'GNDA'}            # bottom pours that a track may cut through
def sname(n): return n.lstrip('/')
def px(xmm, ymm): return ((xmm - X0) / RES, (ymm - Y0) / RES)

nets = {}                                    # name -> id (1..)
def nid(name):
    if name not in nets: nets[name] = len(nets) + 1
    return nets[name]
clr_of = {}
for name, ni in b.GetNetsByName().items():
    name = str(name)
    if not name: continue
    clr_of[sname(name)] = NCLS(sname(name))[1]
    nid(sname(name))

def polys_of(sps):
    out = []
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i); pts = [(ToMM(ol.CPoint(j).x), ToMM(ol.CPoint(j).y)) for j in range(ol.PointCount())]
        holes = []
        for h in range(sps.HoleCount(i)):
            hl = sps.Hole(i, h); holes.append([(ToMM(hl.CPoint(j).x), ToMM(hl.CPoint(j).y)) for j in range(hl.PointCount())])
        out.append((pts, holes))
    return out

# per layer: net-id raster of hard copper, and of soft (crossable) zone copper; holes raster (all layers)
hard = {L: Image.new('I', (NX, NY), 0) for L in LAYERS}
soft = {L: Image.new('I', (NX, NY), 0) for L in LAYERS}
holes = Image.new('L', (NX, NY), 0)
dh = {L: ImageDraw.Draw(hard[L]) for L in LAYERS}; dsft = {L: ImageDraw.Draw(soft[L]) for L in LAYERS}; dho = ImageDraw.Draw(holes)
def draw(d, polys, val):
    for pts, hs in polys:
        if len(pts) >= 3: d.polygon([px(*p) for p in pts], fill=val)
        for h in hs:
            if len(h) >= 3: d.polygon([px(*p) for p in h], fill=0)
ERR = FromMM(0.005)
for fp in b.GetFootprints():
    for p in fp.Pads():
        n = sname(p.GetNetname()); v = nid(n) if n else -1
        for L in LAYERS:
            if p.IsOnLayer(L):
                sp = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(sp, L, 0, ERR, pcbnew.ERROR_INSIDE)
                draw(dh[L], polys_of(sp), v if v > 0 else 999999)
        if p.GetDrillSize().x > 0:
            c = p.GetPosition(); r = ToMM(p.GetDrillSize().x) / 2 / RES; cx, cy = px(ToMM(c.x), ToMM(c.y))
            dho.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
for t in b.GetTracks():
    n = sname(t.GetNetname()); v = nid(n) if n else 999999
    for L in LAYERS:
        if t.IsOnLayer(L):
            sp = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(sp, L, 0, ERR, pcbnew.ERROR_INSIDE)
            draw(dh[L], polys_of(sp), v)
    if t.Type() == pcbnew.PCB_VIA_T:
        c = t.GetPosition(); r = ToMM(t.GetDrill()) / 2 / RES; cx, cy = px(ToMM(c.x), ToMM(c.y))
        dho.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
for z in b.Zones():
    if z.GetIsRuleArea() or not z.GetNetname(): continue
    n = sname(z.GetNetname()); L = z.GetLayer()
    if L not in LAYERS: continue
    fill = z.GetFilledPolysList(L)
    target = dsft[L] if (L == pcbnew.B_Cu and n in SOFT_ZONE_NETS) else dh[L]
    draw(target, polys_of(fill), nid(n))
H = {L: np.array(hard[L], dtype=np.int32) for L in LAYERS}
S = {L: np.array(soft[L], dtype=np.int32) for L in LAYERS}
HO = np.array(holes) > 0
# board edge: keep copper EDGE mm inside the outline bbox (rectangular board)
edge_ok = np.zeros((NY, NX), bool)
m = int(math.ceil(EDGE / RES)); edge_ok[m:NY - m, m:NX - m] = True
id2net = {v: k for k, v in nets.items()}

# ------------------------------------------------------------- connectivity (pieces per net)
def pieces(netname):
    v = nets[netname]; labs = {}; comps = []
    for L in LAYERS:
        mask = (H[L] == v) | (S[L] == v)
        lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
        labs[L] = lab
        comps += [(L, i) for i in range(1, n + 1)]
    parent = {c: c for c in comps}
    def f(c):
        while parent[c] != c: parent[c] = parent[parent[c]]; c = parent[c]
        return c
    for t in b.GetTracks():                    # vias join layers
        if t.Type() == pcbnew.PCB_VIA_T and sname(t.GetNetname()) == netname:
            c = t.GetPosition(); x, y = map(int, map(round, px(ToMM(c.x), ToMM(c.y))))
            a, bq = labs[LAYERS[0]][y, x], labs[LAYERS[1]][y, x]
            if a and bq: parent[f((LAYERS[0], a))] = f((LAYERS[1], bq))
    for fp in b.GetFootprints():               # through-hole pads join layers
        for p in fp.Pads():
            if sname(p.GetNetname()) == netname and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                c = p.GetPosition(); x, y = map(int, map(round, px(ToMM(c.x), ToMM(c.y))))
                a, bq = labs[LAYERS[0]][y, x], labs[LAYERS[1]][y, x]
                if a and bq: parent[f((LAYERS[0], a))] = f((LAYERS[1], bq))
    groups = collections.defaultdict(list)
    for c in comps: groups[f(c)].append(c)
    masks = []
    for g in groups.values():
        mm = {L: np.zeros((NY, NX), bool) for L in LAYERS}
        for L, i in g: mm[L] |= labs[L] == i
        masks.append(mm)
    masks.sort(key=lambda mm: -sum(int(mm[L].sum()) for L in LAYERS))
    return masks

# ------------------------------------------------------------- A*
def blocked_maps(netname, w):
    v = nets[netname]; c_own = clr_of.get(netname, 0.2); out = {}
    for L in LAYERS:
        other = (H[L] != 0) & (H[L] != v)
        # clearance to other copper: use the larger of own/other netclass clearance (approximate: power nets 0.3)
        pw = np.isin(H[L], [nets[n] for n, c in clr_of.items() if c > 0.25 and n in nets]) & other
        d_other = ndimage.distance_transform_edt(~other) * RES
        d_pw = ndimage.distance_transform_edt(~pw) * RES if pw.any() else np.full((NY, NX), 1e9)
        d_hole = ndimage.distance_transform_edt(~HO) * RES
        r = w / 2 + RES * 0.75                            # grid-rounding margin
        blk = (d_other < max(c_own, 0.2) + r) | (d_pw < max(c_own, 0.3) + r) | (d_hole < HOLE_CLR + r) | ~edge_ok
        # stay clear of the board edge by EDGE + half width
        e = int(math.ceil((EDGE + w / 2) / RES)); em = np.ones((NY, NX), bool); em[e:NY - e, e:NX - e] = False
        blk |= em
        out[L] = blk
    # vias: need VIA_D/2 + clearance on both layers, and hole-to-hole spacing
    rv = VIA_D / 2 + RES * 0.75
    vblk = np.zeros((NY, NX), bool)
    pwids = [nets[n] for n, c in clr_of.items() if c > 0.25 and n in nets]
    for L in LAYERS:
        other = (H[L] != 0) & (H[L] != v)
        pw = np.isin(H[L], pwids) & other
        vblk |= ndimage.distance_transform_edt(~other) * RES < max(c_own, 0.2) + rv
        if pw.any(): vblk |= ndimage.distance_transform_edt(~pw) * RES < max(c_own, 0.3) + rv
    vblk |= ndimage.distance_transform_edt(~HO) * RES < ToMM(ds.m_HoleToHoleMin) + VIA_DR / 2 + RES
    e = int(math.ceil((EDGE + VIA_D / 2) / RES)); vblk[:e, :] = vblk[-e:, :] = True; vblk[:, :e] = vblk[:, -e:] = True
    return out, vblk

N8 = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
def astar(src, dst, blk, vblk, soft_pen, viacost=25.0, max_expand=3_000_000, w=0.25):
    """src/dst: {L: bool mask}. returns list of (L,x,y)"""
    li = {L: k for k, L in enumerate(LAYERS)}
    er = max(1, int(math.ceil(w / 2 / RES)))
    ex = {L: ndimage.binary_erosion(src[L] | dst[L], iterations=er) for L in LAYERS}   # track fully inside own copper
    src = {L: src[L] & (ex[L] | ~blk[L]) for L in LAYERS}
    dst = {L: dst[L] & (ex[L] | ~blk[L]) for L in LAYERS}
    if not any(src[L].any() for L in LAYERS) or not any(dst[L].any() for L in LAYERS): return None
    dmask = dst[LAYERS[0]] | dst[LAYERS[1]]
    hmap = ndimage.distance_transform_edt(~dmask)          # admissible heuristic (cells)
    g = np.full((2, NY, NX), np.inf, np.float32); came = {}
    pq = []
    for L in LAYERS:
        ys, xs = np.nonzero(src[L])
        for y, x in zip(ys, xs):
            g[li[L], y, x] = 0; heapq.heappush(pq, (hmap[y, x], 0.0, li[L], y, x))
    done = np.zeros((2, NY, NX), bool); n = 0
    while pq:
        f, gc, l, y, x = heapq.heappop(pq)
        if done[l, y, x]: continue
        done[l, y, x] = True; n += 1
        if n > max_expand: return None
        L = LAYERS[l]
        if dst[L][y, x]:
            path = [(l, y, x)]
            while (l, y, x) in came:
                l, y, x = came[(l, y, x)]; path.append((l, y, x))
            return path[::-1]
        for dx, dy, c in N8:
            xx, yy = x + dx, y + dy
            if not (0 <= xx < NX and 0 <= yy < NY): continue
            if blk[L][yy, xx] and not ex[L][yy, xx]: continue
            ng = gc + c * (1 + soft_pen[L][yy, xx])
            if ng < g[l, yy, xx]:
                g[l, yy, xx] = ng; came[(l, yy, xx)] = (l, y, x); heapq.heappush(pq, (ng + hmap[yy, xx], ng, l, yy, xx))
        if not vblk[y, x] and not blk[LAYERS[1 - l]][y, x]:
            ng = gc + viacost
            if ng < g[1 - l, y, x]:
                g[1 - l, y, x] = ng; came[(1 - l, y, x)] = (l, y, x); heapq.heappush(pq, (ng + hmap[y, x], ng, 1 - l, y, x))
    return None

def commit(path, netname, w):
    """path -> tracks + vias on the board and into the rasters"""
    ni = b.FindNet('/' + netname) or b.FindNet(netname)
    v = nets[netname]; segs = []; vias = []
    def mm(y, x): return (float(X0 + x * RES), float(Y0 + y * RES))
    run = [path[0]]
    for a, c in zip(path, path[1:]):
        if a[0] != c[0]:
            segs.append(run); vias.append(c); run = [c]; continue
        run.append(c)
    segs.append(run)
    added = 0
    for run in segs:
        if len(run) < 2: continue
        pts = [run[0]]
        for i in range(1, len(run) - 1):          # keep only direction changes
            d1 = (run[i][1] - run[i - 1][1], run[i][2] - run[i - 1][2]); d2 = (run[i + 1][1] - run[i][1], run[i + 1][2] - run[i][2])
            if d1 != d2: pts.append(run[i])
        pts.append(run[-1])
        L = LAYERS[run[0][0]]
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetLayer(L); t.SetWidth(FromMM(w)); t.SetNet(ni)
            t.SetStart(VECTOR2I(FromMM(mm(a[1], a[2])[0]), FromMM(mm(a[1], a[2])[1])))
            t.SetEnd(VECTOR2I(FromMM(mm(c[1], c[2])[0]), FromMM(mm(c[1], c[2])[1])))
            b.Add(t); added += 1
            hard_tmp = Image.fromarray(H[L]); dd = ImageDraw.Draw(hard_tmp); rr = w / 2 / RES + 0.5
            dd.line([(a[2], a[1]), (c[2], c[1])], fill=v, width=max(1, int(math.ceil(w / RES)) + 1))
            for q in (a, c): dd.ellipse([q[2] - rr, q[1] - rr, q[2] + rr, q[1] + rr], fill=v)     # round caps like KiCad
            H[L] = np.array(hard_tmp, dtype=np.int32)
    for (l, y, x) in vias:
        p = VECTOR2I(FromMM(mm(y, x)[0]), FromMM(mm(y, x)[1]))
        vv = pcbnew.PCB_VIA(b); vv.SetPosition(p); vv.SetNet(ni); vv.SetViaType(pcbnew.VIATYPE_THROUGH)
        vv.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); vv.SetWidth(pcbnew.F_Cu, FromMM(VIA_D)); vv.SetDrill(FromMM(VIA_DR)); b.Add(vv)
        r = VIA_D / 2 / RES
        for L in LAYERS:
            im = Image.fromarray(H[L]); ImageDraw.Draw(im).ellipse([x - r, y - r, x + r, y + r], fill=v); H[L] = np.array(im, dtype=np.int32)
        ImageDraw.Draw(him := Image.fromarray((HO * 255).astype(np.uint8))).ellipse([x - VIA_DR / 2 / RES, y - VIA_DR / 2 / RES, x + VIA_DR / 2 / RES, y + VIA_DR / 2 / RES], fill=255)
        globals()['HO'] = np.array(him) > 0
    return added, len(vias)

POWER = {'VIN', 'VOUT', 'VOUT_L', 'V12_MAIN', 'RS', 'SW1', 'SW2', 'VIN_RAW', 'V12SB'}
GATE = {'HDRV1', 'HDRV2', 'LDRV1', 'LDRV2', 'GH1', 'GH2', 'GL1', 'GL2', 'BOOT1', 'BOOT2'}
todo = []
for name in [n for n in ORDER if n in nets] + sorted(n for n in nets if n not in ORDER):
    if name.startswith('unconnected-') or name not in clr_of: continue
    pc = pieces(name)
    if len(pc) > 1: todo.append((name, pc))
print('nets split into pieces:', [(n, len(p)) for n, p in todo])
report = []
for name, pc0 in todo:
    widths = [1.0, 0.5, 0.25] if name in POWER else ([0.45, 0.3, 0.2] if name in GATE else [0.25, 0.2])
    for it in range(12):
        pc = pieces(name) if it else pc0
        if len(pc) <= 1: break
        tree, rest = pc[0], pc[1:]
        ok = False
        for w in widths:
            blk, vblk = blocked_maps(name, w)
            soft_pen = {L: ((S[L] != 0) & (S[L] != nets[name])).astype(np.float32) * 2.0 for L in LAYERS}
            dst = {L: np.zeros((NY, NX), bool) for L in LAYERS}
            for r in rest:
                for L in LAYERS: dst[L] |= r[L]
            t0 = time.time(); path = astar(tree, dst, blk, vblk, soft_pen, w=w)
            if path:
                if DRY: report.append((name, w, len(path), 'dry')); ok = 'dry'; break
                a_, nv = commit(path, name, w); report.append((name, w, a_, nv, round(time.time() - t0, 1))); ok = True; break
        if ok == 'dry': break
        if not ok: report.append((name, 'FAILED', len(rest), 'pieces left')); break
for r in report: print(r)
if not DRY:
    b.Save(BOARD); print('saved', BOARD)
