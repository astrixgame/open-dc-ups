#!/usr/bin/env python3
"""Import a Freerouting .ses into a KiCad board (inverse of dsn_export coordinate mapping)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import sx, pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM
ROOT = os.getcwd()
if len(sys.argv) < 3: sys.exit('usage: ses_import.py SESSION.ses BOARD.kicad_pcb')
ses = sys.argv[1]
BOARD = sys.argv[2]
b = pcbnew.LoadBoard(BOARD)
bb = b.GetBoardEdgesBoundingBox()
x0, y0 = ToMM(bb.GetLeft()), ToMM(bb.GetTop())
LAY = {'F.Cu': pcbnew.F_Cu, 'In2.Cu': pcbnew.In2_Cu, 'B.Cu': pcbnew.B_Cu}
def pt(x, y, res): return VECTOR2I(FromMM(x0 + float(x) / res / 1000.0 * (1000.0 / 1.0) / 1000.0 * 1.0 if False else x0 + float(x) / res / 1000.0), FromMM(y0 - float(y) / res / 1000.0))
t = sx.parse(open(ses).read())
routes = sx.find(t, 'routes')[0]
res = float(sx.find(routes, 'resolution')[0][2])
# resolution "um N": coordinates are in units of 1/N um
net_by_name = {}
for n in b.GetNetsByName().items():
    net_by_name[str(n[0]).lstrip('/')] = n[1]
ntr = nvia = 0
have_via = [(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
have_trk = set()
for tk in b.GetTracks():
    if tk.Type() != pcbnew.PCB_VIA_T:
        a_, e_ = (tk.GetStart().x, tk.GetStart().y), (tk.GetEnd().x, tk.GetEnd().y)
        have_trk.add((tk.GetLayer(), min(a_, e_), max(a_, e_)))
def near(pt): return any(abs(pt[0] - q[0]) < 50000 and abs(pt[1] - q[1]) < 50000 for q in have_via)
for net in sx.find(sx.find(routes, 'network_out')[0], 'net'):
    name = str(net[1]).strip('"')
    ni = net_by_name.get(name)
    if ni is None: print('unknown net', name); continue
    for item in net[2:]:
        if not isinstance(item, list) or not item: continue
        if item[0] == 'wire':
            pl = sx.find(item, 'path')
            if not pl: continue                       # polygon wires = our own fixed pours echoed back
            path = pl[0]
            layer, width = LAY[path[1]], float(path[2]) / res / 1000.0
            coords = [float(v) for v in path[3:]]
            pts = [(coords[i], coords[i + 1]) for i in range(0, len(coords) - 1, 2)]
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                sp = VECTOR2I(FromMM(x0 + ax / res / 1000.0), FromMM(y0 - ay / res / 1000.0))
                ep = VECTOR2I(FromMM(x0 + bx / res / 1000.0), FromMM(y0 - by / res / 1000.0))
                if sp == ep: continue
                key = (layer, min((sp.x, sp.y), (ep.x, ep.y)), max((sp.x, sp.y), (ep.x, ep.y)))
                if key in have_trk: continue
                have_trk.add(key)
                tr = pcbnew.PCB_TRACK(b); tr.SetLayer(layer); tr.SetStart(sp); tr.SetEnd(ep)
                tr.SetWidth(FromMM(width)); tr.SetNet(ni); b.Add(tr); ntr += 1
        elif item[0] == 'via':
            vx, vy = float(item[2]), float(item[3])
            vp = VECTOR2I(FromMM(x0 + vx / res / 1000.0), FromMM(y0 - vy / res / 1000.0))
            if near((vp.x, vp.y)): continue
            have_via.append((vp.x, vp.y))
            v = pcbnew.PCB_VIA(b); v.SetPosition(vp)
            v.SetNet(ni); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetWidth(pcbnew.F_Cu, FromMM(0.6)); v.SetDrill(FromMM(0.3)); b.Add(v); nvia += 1
b.Save(BOARD)
print('imported %d track segments, %d vias' % (ntr, nvia))
