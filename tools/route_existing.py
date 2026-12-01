#!/usr/bin/env python3
"""Prepare an existing (partly hand-made) board for Freerouting.
  1. stitch: GND/GNDA SMD pads on F.Cu get a via into the bottom pour of the same net (collision-checked)
  2. export DSN: existing copper = protected wiring; nets that own a copper zone are routed only for the
     pads OUTSIDE their zone (to one anchor pad inside the zone); all other nets are routed normally.
usage: route_existing.py BOARD.kicad_pcb OUT.dsn [--no-stitch]"""
import sys, collections, math
import pcbnew
from pcbnew import ToMM, FromMM, VECTOR2I
BOARD, OUT = sys.argv[1], sys.argv[2]
STITCH = '--no-stitch' not in sys.argv
b = pcbnew.LoadBoard(BOARD)
NCU = b.GetCopperLayerCount()
LAYERS = [('F.Cu', pcbnew.F_Cu)] + ([('In1.Cu', pcbnew.In1_Cu), ('In2.Cu', pcbnew.In2_Cu)] if NCU == 4 else []) + [('B.Cu', pcbnew.B_Cu)]
LNAME = {v: k for k, v in LAYERS}
CLR = 0.2                      # mm clearance used for the stitching collision check
VIA_D, VIA_DR = 0.6, 0.3
def sname(n): return n.lstrip('/')

zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()]
def in_zone(net, layer, pos):
    for z in zones:
        if sname(z.GetNetname()) == net and z.GetLayer() == layer and z.Outline().Contains(pos):
            return True
    return False

# ------------------------------------------------------------------ 1. GND/GNDA stitching
added = 0
if STITCH:
    obst = []      # (x0,y0,x1,y1, netname) in nm, inflated later
    for fp in b.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox(); obst.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom(), p.GetNetname(), (fp.GetReference(), p.GetNumber(), p.GetPosition().x, p.GetPosition().y)))
    for t in b.GetTracks():
        bb = t.GetBoundingBox(); obst.append((bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom(), t.GetNetname(), None))
    edge = b.GetBoardEdgesBoundingBox()
    def free(x, y, net, own_pad):
        r = FromMM(VIA_D / 2 + CLR)
        if not (edge.GetLeft() + FromMM(0.8) < x < edge.GetRight() - FromMM(0.8) and edge.GetTop() + FromMM(0.8) < y < edge.GetBottom() - FromMM(0.8)): return False
        for x0, y0, x1, y1, n, p in obst:
            if p == own_pad: continue
            if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                return False                                     # never overlap any pad/track/via (even same net)
        return True
    def stub_ok(ax, ay, bx, by, own_pad):
        hw = FromMM(0.15 + CLR)
        for k in range(1, 21):
            x = ax + (bx - ax) * k / 20; y = ay + (by - ay) * k / 20
            for x0, y0, x1, y1, n, p in obst:
                if p == own_pad or p is None: continue
                if x0 - hw < x < x1 + hw and y0 - hw < y < y1 + hw: return False
        return True
    for fp in b.GetFootprints():
        for p in fp.Pads():
            net = p.GetNetname()
            if sname(net) not in ('GND', 'GNDA') or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or not p.IsOnLayer(pcbnew.F_Cu): continue
            pc = p.GetPosition(); sx, sy = p.GetSize(pcbnew.F_Cu).x, p.GetSize(pcbnew.F_Cu).y
            c = fp.GetPosition(); ang0 = math.atan2(pc.y - c.y, pc.x - c.x) if (pc.x, pc.y) != (c.x, c.y) else 0.0
            done = False
            for dist in (0.55, 0.8, 1.1, 1.5):
                for da in (0, 30, -30, 60, -60, 90, -90, 135, -135, 180):
                    a = ang0 + math.radians(da)
                    ext = max(sx, sy) / 2 if da else (abs(math.cos(ang0)) * sx + abs(math.sin(ang0)) * sy) / 2
                    vx = int(pc.x + math.cos(a) * (ext + FromMM(VIA_D / 2 + dist)))
                    vy = int(pc.y + math.sin(a) * (ext + FromMM(VIA_D / 2 + dist)))
                    if not in_zone(sname(net), pcbnew.B_Cu, VECTOR2I(vx, vy)): continue
                    key = (fp.GetReference(), p.GetNumber(), pc.x, pc.y)
                    if not free(vx, vy, net, key) or not stub_ok(pc.x, pc.y, vx, vy, key): continue
                    v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(vx, vy)); v.SetNet(p.GetNet()); v.SetViaType(pcbnew.VIATYPE_THROUGH)
                    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(pcbnew.F_Cu, FromMM(VIA_D)); v.SetDrill(FromMM(VIA_DR)); b.Add(v)
                    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.F_Cu); t.SetStart(pc); t.SetEnd(VECTOR2I(vx, vy)); t.SetWidth(FromMM(0.3)); t.SetNet(p.GetNet()); b.Add(t)
                    obst.append((vx - FromMM(VIA_D / 2 + 0.15), vy - FromMM(VIA_D / 2 + 0.15), vx + FromMM(VIA_D / 2 + 0.15), vy + FromMM(VIA_D / 2 + 0.15), net, None))
                    added += 1; done = True; break
                if done: break
    b.Save(BOARD)
    print('stitching vias added:', added)

# ------------------------------------------------------------------ 2. DSN export
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())
def X(mm): return round((mm - x0) * 1000)
def Y(mm): return round(-(mm - y0) * 1000)
out = []; w = out.append
w('(pcb board\n  (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "KiCad") (host_version "9.0"))\n  (resolution um 1)\n  (unit um)\n  (structure')
for i, (n, _) in enumerate(LAYERS): w(f'    (layer {n} (type signal) (property (index {i})))')
ec = ToMM(b.GetDesignSettings().m_CopperEdgeClearance) + 0.15     # keep routed copper off the board edge
w(f'    (boundary (path pcb 0 {X(x0+ec)} {Y(y0+ec)} {X(x1-ec)} {Y(y0+ec)} {X(x1-ec)} {Y(y1-ec)} {X(x0+ec)} {Y(y1-ec)} {X(x0+ec)} {Y(y0+ec)}))')
w('    (via VIA600)\n    (rule (width 250) (clearance 200) (clearance 200 (type default_smd)) (clearance 200 (type smd_smd)))\n  )')
padstacks, images, fpinfo = {}, {}, {}
def pkey(p, fp):
    sx_, sy_ = ToMM(p.GetSize(pcbnew.F_Cu).x), ToMM(p.GetSize(pcbnew.F_Cu).y)
    if abs((p.GetOrientationDegrees() - fp.GetOrientationDegrees()) % 180 - 90) < 1: sx_, sy_ = sy_, sx_
    tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
    return (p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE, round(sx_, 3), round(sy_, 3), tht, 'F' if p.IsOnLayer(pcbnew.F_Cu) else 'B')
def pstack(k):
    if k in padstacks: return padstacks[k][0]
    circ, sx_, sy_, tht, side = k
    name = 'PS_%s_%d_%d_%s%s' % ('C' if circ else 'R', round(sx_ * 1000), round(sy_ * 1000), 'T' if tht else 'S', side)
    lays = [n for n, _ in LAYERS] if tht else (['F.Cu'] if side == 'F' else ['B.Cu'])
    shp = lambda l: (f'(circle {l} {round(sx_ * 1000)} 0 0)' if circ else f'(rect {l} {-round(sx_ * 500)} {-round(sy_ * 500)} {round(sx_ * 500)} {round(sy_ * 500)})')
    padstacks[k] = (name, '    (padstack %s\n      %s\n      (attach off))' % (name, '\n      '.join('(shape ' + shp(l) + ')' for l in lays)))
    return name
for fp in b.GetFootprints():
    fid = (str(fp.GetFPID().GetUniStringLibId()) or fp.GetReference()) + ('_MH' if fp.GetReference().startswith('H') else '')
    pins, cnt = [], collections.Counter()
    for p in fp.Pads():
        if not p.IsOnCopperLayer(): continue
        num = p.GetNumber() or ''
        if num == '' and p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: continue
        pn = num if num else 'x%d' % len(pins); cnt[pn] += 1
        if cnt[pn] > 1: pn = '%s@%d' % (pn, cnt[pn] - 1)
        rp = p.GetFPRelativePosition()
        pins.append((pn, pstack(pkey(p, fp)), round(ToMM(rp.x) * 1000), round(-ToMM(rp.y) * 1000), p))
    fpinfo[fp.GetReference()] = (fid, pins)
    if fid not in images:
        images[fid] = '    (image "%s"\n%s\n    )' % (fid, '\n'.join('      (pin %s %s %d %d)' % (ps, n, px, py) for n, ps, px, py, _ in pins))
w('  (placement')
for fp in b.GetFootprints():
    pos = fp.GetPosition()
    w('    (component "%s" (place "%s" %d %d front %g))' % (fpinfo[fp.GetReference()][0], fp.GetReference(), X(ToMM(pos.x)), Y(ToMM(pos.y)), fp.GetOrientationDegrees() % 360))
w('  )\n  (library')
for im in images.values(): w(im)
for _, txt in padstacks.values(): w(txt)
w('    (padstack VIA600\n      ' + '\n      '.join('(shape (circle %s %d 0 0))' % (n, VIA_D * 1000) for n, _ in LAYERS) + '\n      (attach off))\n  )')
# connectivity already provided by zones / existing copper
zone_nets = {sname(z.GetNetname()) for z in zones}
pins_by_net = collections.defaultdict(list)
for fp in b.GetFootprints():
    for pn, ps, px, py, p in fpinfo[fp.GetReference()][1]:
        net = sname(p.GetNetname())
        if not net or net.startswith('unconnected-'): continue
        on_zone = (p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and any(in_zone(net, l, p.GetPosition()) for _, l in LAYERS)) or \
                  any(p.IsOnLayer(l) and in_zone(net, l, p.GetPosition()) for _, l in LAYERS)
        pins_by_net[net].append(('%s-%s' % (fp.GetReference(), pn), on_zone, p))
# pads already joined to a zone through a stitching via/track count as "in zone"
via_at = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T and any(in_zone(sname(t.GetNetname()), l, t.GetPosition()) for _, l in LAYERS):
        via_at[sname(t.GetNetname())].append(t.GetPosition())
trk_ends = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T: trk_ends[sname(t.GetNetname())] += [t.GetStart(), t.GetEnd()]
netpins, skipped = {}, []
for net, lst in pins_by_net.items():
    if net in zone_nets:
        def joined(p):
            return any(p.HitTest(e) for e in trk_ends[net]) and any(any((v - e).EuclideanNorm() < FromMM(0.05) for e in trk_ends[net]) for v in via_at[net])
        inn = [n for n, oz, p in lst if oz or joined(p)]; outp = [n for n, oz, p in lst if not (oz or joined(p))]
        if not outp: continue
        netpins[net] = ([inn[0]] if inn else []) + outp
    else:
        netpins[net] = [n for n, _, _ in lst]
netpins = {k: v for k, v in netpins.items() if len(v) >= 2}
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(__file__)); import netclass
NC = netclass.load(BOARD)
WIDTH = {'V12SB': 800, 'V5SB': 400, 'GND': 400, 'GNDA': 300}       # extra overrides (um)
def rule_of(net):
    cname, clr, tw = NC(net)
    if cname == 'Power': tw = 0.4                                   # pour taps only; current flows in the pours
    wd = max(int(round(tw * 1000)), WIDTH.get(net, 0))
    return (wd, int(round(clr * 1000)))
groups = collections.defaultdict(list)
for n in netpins: groups[rule_of(n)].append(n)
w('  (network')
for net, pins in sorted(netpins.items()): w('    (net "%s" (pins %s))' % (net, ' '.join(pins)))
for k, (wd, cl) in enumerate(sorted(groups)):
    w('    (class c%d "" %s\n      (circuit (use_via VIA600))\n      (rule (width %d) (clearance %d)))' % (k, ' '.join('"%s"' % n for n in sorted(groups[(wd, cl)])), wd, cl))
# items NOT routed (pour nets' copper) still need their class clearance: declare them in a power class too
pour_power = sorted(n for n in zone_nets if NC(n)[0] == 'Power' and n not in netpins)
cls_names = ['c%d' % k for k in range(len(groups))]
if pour_power: w('    (class cpour "" %s\n      (rule (width 400) (clearance 300)))' % ' '.join('"%s"' % n for n in pour_power)); cls_names.append('cpour')
# KiCad uses the larger clearance of the two nets: emit class-pair rules against every class that holds Power nets
power_cls = [('c%d' % k) for k, g in enumerate(sorted(groups)) if any(NC(n)[0] == 'Power' for n in groups[g])] + (['cpour'] if pour_power else [])
for a in cls_names:
    for pc in power_cls:
        if a < pc or a not in power_cls:
            w('    (class_class (classes %s %s) (rule (clearance 300)))' % (a, pc))
w('  )\n  (wiring')
# top-side pours (already filled) are fixed copper the router must respect; bottom GND/GNDA pours stay crossable
for z in zones:
    if z.GetLayer() != pcbnew.F_Cu: continue
    fp_ = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(pcbnew.F_Cu)); fp_.Fracture()
    for i in range(fp_.OutlineCount()):
        ol = fp_.Outline(i); n_ = ol.PointCount()
        if n_ < 3: continue
        pts = ' '.join('%d %d' % (X(ToMM(ol.CPoint(j).x)), Y(ToMM(ol.CPoint(j).y))) for j in list(range(n_)) + [0])
        w('    (wire (polygon F.Cu 0 %s) (net "%s") (type protect))' % (pts, sname(z.GetNetname())))
for t in b.GetTracks():
    nm = sname(t.GetNetname()) or 'NONE'
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition(); w('    (via VIA600 %d %d (net "%s") (type protect))' % (X(ToMM(p.x)), Y(ToMM(p.y)), nm))
    elif t.GetLayer() in LNAME:
        a, e = t.GetStart(), t.GetEnd()
        w('    (wire (path %s %d %d %d %d %d) (net "%s") (type protect))' % (LNAME[t.GetLayer()], round(ToMM(t.GetWidth()) * 1000), X(ToMM(a.x)), Y(ToMM(a.y)), X(ToMM(e.x)), Y(ToMM(e.y)), nm))
w('  )\n)')
open(OUT, 'w').write('\n'.join(out) + '\n')
print('DSN: %d nets / %d connections to route; zone nets handled as pours: %s' % (len(netpins), sum(len(v) - 1 for v in netpins.values()), ', '.join(sorted(zone_nets))))
