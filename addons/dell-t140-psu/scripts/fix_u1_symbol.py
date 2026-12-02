#!/usr/bin/env python3
"""Redraw the LM5148 symbol with PGND/EP/NC stacked on one GND pin (AGND separate) and re-place U1 in the same spot."""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); AD = os.path.join(HERE, '..'); REPO = os.path.join(AD, '..', '..')
SCH = os.path.join(AD, 'dell-t140-psu.kicad_sch'); LIB = os.path.join(REPO, 'lib', 'dcups.kicad_sym')
sys.path.insert(0, os.path.join(REPO, 'tools')); import sx
src = open(os.path.join(HERE, 'legacy', 'gen.py')).read().split('# =========================================================================\n# SHEET')[0]
sys.argv.append('--force'); g = {'__file__': os.path.join(HERE, 'legacy', 'gen.py'), '__name__': 'h'}
exec(compile(src, 'gen.py(head)', 'exec'), g); sys.argv.remove('--force'); g['uid'] = lambda: str(uuid.uuid4())
t = open(SCH).read()
def block(text, start):
    d = 0; i = start; ins = False
    while True:
        c = text[i]
        if ins:
            if c == '\\': i += 2; continue
            if c == '"': ins = False
        elif c == '"': ins = True
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: return i + 1
        i += 1
def near(a, b): return abs(a - b) < 0.005
def pin(typ, x, y, a, name, num, hide=False):
    h = ' hide' if hide else ''
    return (f'  (pin {typ} line (at {x} {y} {a}) (length 2.54){h} (name "{name}" (effects (font (size 1.016 1.016)))) '
            f'(number "{num}" (effects (font (size 1.016 1.016)))))')
L = [('VIN', 12, 'power_in'), ('EN', 19, 'input'), ('PFM/SYNC', 18, 'input'), ('CNFG', 3, 'input'), ('RT', 4, 'passive'),
     ('EXTCOMP', 5, 'passive'), ('FB', 6, 'input'), ('VCCX', 16, 'power_in')]
R = [('CBOOT', 15, 'passive'), ('HO', 13, 'output'), ('SW', 14, 'passive'), ('LO', 11, 'output'), ('ISNS+', 20, 'input'),
     ('VOUT', 21, 'input'), ('PG', 17, 'open_collector'), ('VCC', 9, 'power_out'), ('VDDA', 8, 'power_out')]
P = [pin(ty, -15.24, 10.16 - 2.54 * i, 0, n, num) for i, (n, num, ty) in enumerate(L)]
P += [pin(ty, 15.24, 10.16 - 2.54 * i, 180, n, num) for i, (n, num, ty) in enumerate(R)]
P += [pin('power_in', -2.54, -15.24, 90, 'AGND', 7), pin('power_in', 2.54, -15.24, 90, 'PGND', 10)]
P += [pin('passive', 2.54, -15.24, 90, n, num, hide=True) for n, num in (('EP', 25), ('NC', 1), ('NC', 2), ('NC', 22), ('NC', 23), ('NC', 24))]
def sym(name):
    short = name.split(':')[-1]
    return f'''(symbol "{name}"
 (pin_names (offset 1.016))
 (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at -12.7 13.97 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Value" "LM5148RGYR" (at 0 -19.05 0) (effects (font (size 1.27 1.27))))
 (property "Footprint" "Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm" (at 0 -21.59 0) (effects (font (size 1.27 1.27)) hide))
 (property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm5148.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (property "Description" "80 V synchronous buck controller, peak current mode, 5 V gate drive, VQFN-24 3.5x5.5. PGND, EP and NC pins (1,2,22,23,24) are stacked on one GND pin." (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (symbol "{short}_0_1"
  (rectangle (start -12.7 12.7) (end 12.7 -12.7) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{short}_1_1"
{chr(10).join(P)}
 )
)'''
# library file
lib = open(LIB).read(); m = re.search(r'\(symbol "LM5148RGYR"', lib)
lib = lib[:m.start()] + sym('LM5148RGYR') + lib[block(lib, m.start()):]; open(LIB, 'w').write(lib)
# old instance: geometry from the OLD embedded symbol, then remove symbol + stubs + end labels/power symbols
old = re.search(r'\(symbol "dcups:LM5148RGYR"', t); oldsym = sx.parse(t[old.start():block(t, old.start())])
m = re.search(r'\(property "Reference" "U1"', t); s = t.rfind('(symbol', 0, m.start())
while not re.match(r'\(symbol\s*\(lib_id', t[s:s+40]): s = t.rfind('(symbol', 0, s)
e = block(t, s); x, y = [float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+)', t[s:s+300]).groups()]
props = {k: v for k, v in re.findall(r'\(property "(LCSC|MPN)" "([^"]*)"', t[s:e])}
cuts = [(s, e)]
for num, name, px, py, dx, dy in g['pin_geom'](oldsym, x, y, 0, None):
    for wm in re.finditer(r'\(wire\s', t):
        ws = wm.start(); we = block(t, ws)
        pts = [tuple(map(float, p)) for p in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', t[ws:we])]
        if not any(near(a, px) and near(b, py) for a, b in pts): continue
        cuts.append((ws, we))
        for ex, ey in pts:
            if near(ex, px) and near(ey, py): continue
            for im in re.finditer(r'\((label "[^"]+"|symbol\s*\(lib_id "power:[^"]+"\))\s*\(at ([-\d.]+) ([-\d.]+)', t):
                if near(float(im.group(2)), ex) and near(float(im.group(3)), ey): cuts.append((im.start(), block(t, im.start())))
for cs, ce in sorted(set(cuts), key=lambda z: -z[0]): t = t[:cs] + t[ce:]
# replace embedded lib symbol
old = re.search(r'\(symbol "dcups:LM5148RGYR"', t); t = t[:old.start()] + sym('dcups:LM5148RGYR') + t[block(t, old.start()):]
# place again (uuid5 'sym/U1' -> same uuid as before, PCB link stays)
g['LIBCACHE']['dcups:LM5148RGYR'] = sx.parse(sym('dcups:LM5148RGYR'))
g['place']('dcups:LM5148RGYR', 'U1', 'LM5148RGYR', 'Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm', x, y,
      {'12': 'VIN', '19': 'EN', '18': 'VDDA', '3': 'LM_CNFG', '4': 'RT', '5': 'COMP', '6': 'FB', '16': 'GND',
       '15': 'BOOT1', '13': 'GH1', '14': 'SW1', '11': 'GL1', '20': 'CS_P', '21': 'VOUT', '17': 'PGOOD', '9': 'VCC', '8': 'VDDA',
       '7': 'GNDA', '10': 'GND', '25': 'GND', '1': 'GND', '2': 'GND', '22': 'GND', '23': 'GND', '24': 'GND'},
      ref_off=(-12.7, -15.5), props=props)
root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', t).group(1)
proj = re.search(r'\(instances\s*\(project "([^"]+)"', t).group(1)
new = '\n'.join(g['items']).replace('(path "/%s"' % g['ROOT'], '(path "/%s"' % root).replace('(project "%s"' % g['PROJ'], '(project "%s"' % proj)
used = set(int(v) for v in re.findall(r'"#PWR(\d+)"', t)); nxt = [max(used) + 1]
def repwr(mm):
    v = '"#PWR%03d"' % nxt[0]; nxt[0] += 1; return v
new = re.sub(r'"#PWR\d+"', repwr, new)
cut = t.rfind('(sheet_instances'); t = t[:cut] + new + '\n\t' + t[cut:]
open(SCH, 'w').write(t); print('U1 re-placed at', x, y)
