#!/usr/bin/env python3
"""Write a Specctra DSN for Freerouting (pcbnew's own exporter crashes headless here).
Routes only SIGNAL nets; pour/ground nets are left out of the network so their pads act as obstacles.
Existing tracks/vias are exported as protected wiring."""
import sys, os, math, collections
import pcbnew
from pcbnew import ToMM
import os; ROOT = os.getcwd()  # run from the board folder
SKIP = {'GND', 'VIN', 'VOUT', 'VOUT_L', 'V12_MAIN', 'SW1', 'SW2', 'RS', 'VIN_RAW'}      # stripped names
WIDTH = {'V12SB': 800, 'V5SB': 400, 'HDRV1': 450, 'HDRV2': 450, 'LDRV1': 450, 'LDRV2': 450, 'GH1': 450, 'GH2': 450, 'GL1': 450, 'GL2': 450, 'BOOT1': 400, 'BOOT2': 400, 'SW1': 400, 'SW2': 400}                                                     # um, special classes
b = pcbnew.LoadBoard(ROOT + '/dc-ups.kicad_pcb')
LAYERS = [('F.Cu', pcbnew.F_Cu), ('In2.Cu', pcbnew.In2_Cu), ('B.Cu', pcbnew.B_Cu)]   # In1 = unbroken GND plane, never routed
bb = b.GetBoardEdgesBoundingBox()
x0, y0, x1, y1 = ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())
def X(mm): return round((mm - x0) * 1000)
def Y(mm): return round(-(mm - y0) * 1000)
def sname(n): return n.lstrip('/')

out = []
w = out.append
w('(pcb dc-ups\n  (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "KiCad") (host_version "9.0"))')
w('  (resolution um 1)\n  (unit um)')
w('  (structure')
for i, (n, _) in enumerate(LAYERS): w(f'    (layer {n} (type signal) (property (index {i})))')
W_, H_ = X(x1), Y(y1)
w(f'    (boundary (path pcb 0 0 0 {W_} 0 {W_} {H_} 0 {H_} 0 0))')
w('    (via VIA600)')
w('    (rule (width 250) (clearance 200) (clearance 200 (type default_smd)) (clearance 200 (type smd_smd)))')
w('  )')

# ---------------------------------------------------------------- library
padstacks = {}
images = {}
def pad_key(p, fp):
    shp = p.GetShape(); sx_, sy_ = ToMM(p.GetSize(pcbnew.F_Cu).x), ToMM(p.GetSize(pcbnew.F_Cu).y)
    rel = (p.GetOrientationDegrees() - fp.GetOrientationDegrees()) % 180
    if abs(rel - 90) < 1: sx_, sy_ = sy_, sx_
    drill = ToMM(p.GetDrillSize().x)
    tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
    side = 'F' if p.IsOnLayer(pcbnew.F_Cu) else 'B'
    circ = shp == pcbnew.PAD_SHAPE_CIRCLE
    return (circ, round(sx_, 3), round(sy_, 3), tht, side)
def pad_shape(key, layer):
    circ, sx_, sy_, tht, side = key
    if circ: return f'(circle {layer} {round(sx_*1000)} 0 0)'
    return f'(rect {layer} {-round(sx_*500)} {-round(sy_*500)} {round(sx_*500)} {round(sy_*500)})'
def padstack_for(key):
    if key in padstacks: return padstacks[key][0]
    circ, sx_, sy_, tht, side = key
    name = 'PS_%s_%d_%d_%s%s' % ('C' if circ else 'R', round(sx_*1000), round(sy_*1000), 'T' if tht else 'S', side)
    layers = [n for n, _ in LAYERS] if tht else (['F.Cu'] if side == 'F' else ['B.Cu'])
    padstacks[key] = (name, '    (padstack %s\n      %s\n      (attach off))' % (name, '\n      '.join('(shape ' + pad_shape(key, l) + ')' for l in layers)))
    return name

fpinfo = {}
for fp in b.GetFootprints():
    fid = str(fp.GetFPID().GetUniStringLibId()) or fp.GetReference()
    if fp.GetReference().startswith('H'): fid = 'MH_' + fid
    pins = []
    counts = collections.Counter()
    for p in fp.Pads():
        if not p.IsOnCopperLayer(): continue
        num = p.GetNumber() or ''
        if num == '' and p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: continue
        pname = num if num else 'x%d' % len(pins)
        counts[pname] += 1
        if counts[pname] > 1: pname = '%s@%d' % (pname, counts[pname] - 1)
        pos = p.GetFPRelativePosition()
        pins.append((pname, padstack_for(pad_key(p, fp)), round(ToMM(pos.x)*1000), round(-ToMM(pos.y)*1000), num, p))
    fpinfo[fp.GetReference()] = (fid, pins)
    if fid not in images:
        images[fid] = '    (image "%s"\n%s\n    )' % (fid, '\n'.join('      (pin %s %s %d %d)' % (ps, n, px, py) for n, ps, px, py, _, _ in pins))

w('  (placement')
for fp in b.GetFootprints():
    fid, _ = fpinfo[fp.GetReference()]
    pos = fp.GetPosition()
    w('    (component "%s" (place "%s" %d %d front %g))' % (fid, fp.GetReference(), X(ToMM(pos.x)), Y(ToMM(pos.y)), fp.GetOrientationDegrees() % 360))
w('  )')
w('  (library')
for im in images.values(): w(im)
for _, txt in padstacks.values(): w(txt)
w('    (padstack VIA600\n      ' + '\n      '.join('(shape (circle %s 600 0 0))' % n for n, _ in LAYERS) + '\n      (attach off))')
w('  )')

# ---------------------------------------------------------------- network
import json
POURS = json.load(open(ROOT + '/ds/pours.json'))['pours']
def inside(pt, poly):
    x, y = pt; c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
netpins = collections.defaultdict(list)
anch = collections.defaultdict(list)       # pour nets: pads inside / outside their F.Cu pour
for fp in b.GetFootprints():
    ref = fp.GetReference(); _, pins = fpinfo[ref]
    for n, ps, px, py, num, p in pins:
        net = sname(p.GetNetname())
        if not net or net.startswith('unconnected-'): continue
        if net not in SKIP:
            netpins[net].append('%s-%s' % (ref, n))
        elif net not in ('GND', 'VIN_RAW'):
            pos = (ToMM(p.GetPosition().x) - ToMM(bb.GetLeft()) + 0, ToMM(p.GetPosition().y) - ToMM(bb.GetTop()) + 0)
            bx_, by_ = ToMM(p.GetPosition().x) - 50.0, ToMM(p.GetPosition().y) - 50.0      # board mm (page origin 50,50)
            polys = [q['pts'] for q in POURS if q['net'] == net]
            on_top = p.IsOnLayer(pcbnew.F_Cu)
            ins = on_top and any(inside((bx_, by_), poly) for poly in polys)
            anch[net].append((('%s-%s' % (ref, n)), ins))
for net, lst in anch.items():
    inn = [x for x, i in lst if i]; out_ = [x for x, i in lst if not i]
    if inn and out_: netpins[net] = [inn[0]] + out_      # route outside pads to one anchor pad in the pour
w('  (network')
for net, pins in sorted(netpins.items()):
    if len(pins) < 2: continue
    w('    (net "%s" (pins %s))' % (net, ' '.join(pins)))
sig = [n for n, p in netpins.items() if len(p) >= 2]
std = [n for n in sig if n not in WIDTH]
w('    (class default "" %s\n      (circuit (use_via VIA600))\n      (rule (width 250) (clearance 200)))' % ' '.join('"%s"' % n for n in sorted(std)))
for n, wd in WIDTH.items():
    if n in sig: w('    (class pwr_%s "%s"\n      (circuit (use_via VIA600))\n      (rule (width %d) (clearance 200)))' % (n, n, wd))
w('  )')

# ---------------------------------------------------------------- existing copper = protected wiring
w('  (wiring')
lname = {pcbnew.F_Cu: 'F.Cu', pcbnew.In1_Cu: 'In1.Cu', pcbnew.In2_Cu: 'In2.Cu', pcbnew.B_Cu: 'B.Cu'}
for t in b.GetTracks():
    nm = sname(t.GetNetname()) or 'NONE'
    if t.Type() == pcbnew.PCB_VIA_T:
        p = t.GetPosition()
        w('    (via VIA600 %d %d (net "%s") (type protect))' % (X(ToMM(p.x)), Y(ToMM(p.y)), nm))
    else:
        a, e = t.GetStart(), t.GetEnd()
        w('    (wire (path %s %d %d %d %d %d) (net "%s") (type protect))' % (lname[t.GetLayer()], round(ToMM(t.GetWidth())*1000), X(ToMM(a.x)), Y(ToMM(a.y)), X(ToMM(e.x)), Y(ToMM(e.y)), nm))
w('  )')
w(')')
open(ROOT + '/dc-ups.dsn', 'w').write('\n'.join(out) + '\n')
print('DSN written: %d nets to route, %d images, %d padstacks' % (len(sig), len(images), len(padstacks)))
