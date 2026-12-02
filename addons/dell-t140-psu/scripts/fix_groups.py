#!/usr/bin/env python3
"""Tidy the rev F sheet: move Q6 into the power-stage box and R103/C91 into the hot-plug group, give the three
added groups (crowbar latch, hot-plug input, LM5148) their own dashed boxes and unique letters H / I / J.
Run once from the add-on folder: python3 scripts/fix_groups.py"""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); AD = os.path.join(HERE, '..')
SCH = os.path.join(AD, 'dell-t140-psu.kicad_sch')
src = open(os.path.join(HERE, 'legacy', 'gen.py')).read().split('# =========================================================================\n# SHEET')[0]
sys.argv.append('--force')
g = {'__file__': os.path.join(HERE, 'legacy', 'gen.py'), '__name__': 'genhelpers'}
exec(compile(src, 'gen.py(head)', 'exec'), g)
sys.argv.remove('--force')
t = open(SCH).read()
if 'H. CROWBAR LATCH' in t: sys.exit('already done')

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
def fmt(v): return ('%.4f' % v).rstrip('0').rstrip('.')

def sym_span(ref):
    m = re.search(r'\(property "Reference" "%s"' % re.escape(ref), t); s = t.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', t[s:s+40]): s = t.rfind('(symbol', 0, s)
    return s, block(t, s)

def shift_ats(seg, dx, dy):
    return re.sub(r'\(at ([-\d.]+) ([-\d.]+)', lambda m: '(at %s %s' % (fmt(float(m.group(1)) + dx), fmt(float(m.group(2)) + dy)), seg)

def move_part(ref, dx, dy):
    """move a symbol with its pin stubs and the labels / power symbols at the stub ends"""
    global t
    s, e = sym_span(ref); h = t[s:s+400]
    lib = re.search(r'lib_id "([^"]+)"', h).group(1)
    x, y, r = [float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', h).groups()]
    mir = re.search(r'\(mirror (\w)\)', h)
    geom = g['pin_geom'](g['lib_symbol'](lib), x, y, int(r), mir.group(1) if mir else None)
    edits = [(s, e, shift_ats(t[s:e], dx, dy))]
    W = [(m.start(), block(t, m.start())) for m in re.finditer(r'\(wire\s', t)]
    ends = []
    for num, name, px, py, ddx, ddy in geom:
        for ws, we in W:
            pts = [tuple(map(float, p)) for p in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', t[ws:we])]
            if any(near(a, px) and near(b, py) for a, b in pts):
                seg = re.sub(r'\(xy ([-\d.]+) ([-\d.]+)\)', lambda m: '(xy %s %s)' % (fmt(float(m.group(1)) + dx), fmt(float(m.group(2)) + dy)), t[ws:we])
                edits.append((ws, we, seg))
                ends += [p for p in pts if not (near(p[0], px) and near(p[1], py))]
    for ex, ey in ends:
        for m in re.finditer(r'\((label|symbol\s*\(lib_id "power:[^"]+"\))\s*[^(]*\(at ([-\d.]+) ([-\d.]+)', t):
            if near(float(m.group(2)), ex) and near(float(m.group(3)), ey):
                ls = m.start(); le = block(t, ls); edits.append((ls, le, shift_ats(t[ls:le], dx, dy)))
    edits = sorted(set(edits), key=lambda z: -z[0])
    for s2, e2, rep in edits: t = t[:s2] + rep + t[e2:]

# 1. Q6 into the power-stage box (old Q4 spot, free since rev F) ; R103/C91 next to D2 in the hot-plug group
def pos(ref):
    s, e = sym_span(ref); return [float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+)', t[s:s+400]).groups()]
qx, qy = pos('Q6'); move_part('Q6', 391.16 - qx, 213.36 - qy)
for ref, (tx, ty) in (('R103', (350.52, 529.59)), ('C91', (350.52, 554.99))):
    x, y = pos(ref); move_part(ref, tx - x, ty - y)

# 2. titles: unique letters + cross references
REN = [('D. CROWBAR LATCH (rev D): any crowbar trip', 'H. CROWBAR LATCH: any crowbar trip'),
       ('E. HOT-PLUG INPUT (rev F):', 'I. HOT-PLUG INPUT:'),
       ('F. BUCK CONVERTER (rev F, 20-60 V in):', 'J. BUCK CONTROLLER (20-60 V in):'),
       ('E. CONTROLLER SUPPORT (rev F: the LM5148 itself is in sheet block F)', 'E. CONTROLLER SUPPORT (EN / RT / compensation / bias for the LM5148 in block J)'),
       ('LM5069 hot-swap (sheet block E)', 'LM5069 hot-swap (block I)')]
for a, b in REN:
    assert t.count(a) == 1, a; t = t.replace(a, b)

# 3. dashed boxes around the three groups (same style as the existing ones)
def rect(x1, y1, x2, y2):
    return ('\t(rectangle\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(stroke\n\t\t\t(width 0.2)\n\t\t\t(type dash)\n\t\t)\n'
            '\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (fmt(x1), fmt(y1), fmt(x2), fmt(y2), uuid.uuid4()))
BOXES = rect(15.24, 452.12, 182.88, 520.7) + rect(185.42, 495.3, 360.68, 568.96) + rect(370.84, 495.3, 589.28, 579.12)
cut = t.rfind('(sheet_instances')
t = t[:cut] + BOXES + '\t' + t[cut:]
open(SCH, 'w').write(t)
print('done')
