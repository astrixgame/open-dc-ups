#!/usr/bin/env python3
"""Rev F -> rev G (high efficiency), in place on the schematic.  python3 scripts/patch_he.py
  * L1 -> COILMX MTP2915-6R8MC (2 mR max, 30 A heat, 40 A sat, 28x27x16 mm), footprint dcups:L_COILMX_MTP2915
  * fsw 200 -> 150 kHz (R63 147k)
  * LM5148 VCCX -> V5SB (gate drive from the 5 V rail instead of the VIN LDO) + C94 2.2 uF
  * Q86 = second AON6411 in parallel with Q80 (PS_ON load switch)
  R42 2 mR shunt kept: DCR sensing on a 2.0 mR-max inductor would spread the current limit over ~19-50 A (Isat 40 A).
Numbers: scripts/calc_efficiency.py (variant 'rev G')."""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'fix_groups.py')).read().split('# 1. Q6 into the power-stage box')[0]
src = src.replace("if 'H. CROWBAR LATCH' in t: sys.exit('already done')", "")
g = {'__file__': os.path.join(HERE, 'fix_groups.py'), '__name__': 'he'}
exec(compile(src, 'fix_groups(head)', 'exec'), g)
G = g['g']; G['uid'] = lambda: str(uuid.uuid4())
t = g['t']
if '"Reference" "Q86"' in t: sys.exit('already patched (Q86 exists)')
block, sym_span = g['block'], g['sym_span']

def set_props(ref, **kv):
    global t
    g['t'] = t; s, e = sym_span(ref); b = t[s:e]
    for k, v in kv.items():
        b, n = re.subn(r'(\(property "%s" ")[^"]*(")' % k, lambda mm: mm.group(1) + v + mm.group(2), b, count=1)
        assert n == 1, (ref, k)
    t = t[:s] + b + t[e:]

set_props('L1', Value='MTP2915-6R8MC 6.8uH 40A', Footprint='dcups:L_COILMX_MTP2915', LCSC='C881788', MPN='MTP2915-6R8MC')
set_props('R63', Value='147k 1%', LCSC='C22878', MPN='0603WAF1473T5E')

# U1 VCCX (pin 16): stub label GND -> V5SB
g['t'] = t; s, e = sym_span('U1'); h = t[s:s+400]
x, y = [float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+)', h).groups()]
lid = re.search(r'lib_id "([^"]+)"', h).group(1)
emb = re.search(r'\(symbol "%s"' % re.escape(lid), t); esym = G['sx'].parse(t[emb.start():block(t, emb.start())])
(px, py) = [(px, py) for num, nm, px, py, dx, dy in G['pin_geom'](esym, x, y, 0, None) if num == '16'][0]
done = False
for wm in re.finditer(r'\(wire\s', t):
    ws = wm.start(); we = block(t, ws)
    pts = [tuple(map(float, q)) for q in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', t[ws:we])]
    if not any(abs(a - px) < .005 and abs(b - py) < .005 for a, b in pts): continue
    ex, ey = [q for q in pts if not (abs(q[0] - px) < .005 and abs(q[1] - py) < .005)][0]
    lm = [m for m in re.finditer(r'\(label "GND"\s*\(at ([-\d.]+) ([-\d.]+)', t) if abs(float(m.group(1)) - ex) < .005 and abs(float(m.group(2)) - ey) < .005]
    assert len(lm) == 1, lm
    t = t[:lm[0].start()] + '(label "V5SB"' + t[lm[0].start() + len('(label "GND"'):]; done = True; break
assert done, 'VCCX stub not found'

# new parts
G['items'].clear()
G['C']('C94', '2.2uF 16V', 157, 222, 'V5SB', 'GND')                           # VCCX bypass next to U1 (block J)
G['place']('Transistor_FET:AON6411', 'Q86', 'AON6411 P-FET 20V', 'Package_DFN_QFN:AO_DFN-8-1EP_5.55x5.2mm_P1.27mm_EP4.12x4.6mm',
           650.24, 124.46, {'S': 'VOUT', 'D': 'V12_MAIN', 'G': 'GSW'}, ref_off=(5, -2))
root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', t).group(1)
proj = re.search(r'\(instances\s*\(project "([^"]+)"', t).group(1)
new = '\n'.join(G['items']).replace('(path "/%s"' % G['ROOT'], '(path "/%s"' % root).replace('(project "%s"' % G['PROJ'], '(project "%s"' % proj)
used = set(int(v) for v in re.findall(r'"#PWR(\d+)"', t)); nxt = [max(used) + 1]
def repwr(mm):
    v = '"#PWR%03d"' % nxt[0]; nxt[0] += 1; return v
new = re.sub(r'"#PWR\d+"', repwr, new)
cut = t.rfind('(sheet_instances'); t = t[:cut] + new + '\n\t' + t[cut:]
g['t'] = t; s, e = sym_span('C94')
if '"LCSC"' not in t[s:e]:
    vm = re.search(r'\(property "Value"', t[s:e]); ve = s + block(t[s:e], vm.start())
    t = t[:ve] + '\n\t\t(property "LCSC" "C23630" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n\t\t(property "MPN" "CL10A225KO8NNNC" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))' + t[ve:]
g['t'] = t; s, e = sym_span('Q86')
if '"LCSC"' not in t[s:e]:
    vm = re.search(r'\(property "Value"', t[s:e]); ve = s + block(t[s:e], vm.start())
    t = t[:ve] + '\n\t\t(property "LCSC" "C81007" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n\t\t(property "MPN" "AON6411" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))' + t[ve:]

# sheet notes
REP = [('LM5148: VCC 2.2 uF (C68), VDDA 100 nF (C92), VIN bypass 100 nF/100 V (C93) at the IC, CBOOT 100 nF (C70). VCCX tied to PGND.',
        'LM5148: VCC 2.2 uF (C68), VDDA 100 nF (C92), VIN bypass 100 nF/100 V (C93) at the IC, CBOOT 100 nF (C70). VCCX = V5SB (C94 2.2 uF).'),
       ('fsw = 200 kHz, PFM at light load', 'fsw = 150 kHz, PFM at light load'),
       ('VCC from the internal LDO (VCCX = PGND): ~0.36 W at 32 V / 0.67 W at 60 V gate-drive loss in U1.',
        'VCCX = V5SB (AP2204K 5 V rail, ~11 mA gate drive): the VIN LDO is off, saving ~0.2 W at 32 V / ~0.5 W at 60 V. V5SB always collapses before VIN.'),
       ('RT 110k = 200 kHz.', 'RT 147k = 150 kHz.'),
       ('200 kHz (RT 110k)', '150 kHz (RT 147k)'),
       ('L1 6.8 uH, RS R42 2 mR:', 'L1 MTP2915 6.8 uH 2 mR, RS R42 2 mR:'),
       ('VCCX = PGND (internal VCC).', 'VCCX = V5SB.'),
       ('Q81 pulls Q80 gate low', 'Q81 pulls the Q80 + Q86 (parallel) gates low')]
for a, b in REP:
    n = t.count(a); assert n >= 1, a; t = t.replace(a, b)
t = re.sub(r'\(rev "[^"]*"\)', '(rev "G")', t, count=1)
t = t.replace('dual crowbar, rev F (JLCPCB-stock BOM)', 'dual crowbar, rev G high efficiency (JLCPCB-stock BOM)')
open(g['SCH'], 'w').write(t)
print('patched: L1, R63, VCCX, C94, Q86')
