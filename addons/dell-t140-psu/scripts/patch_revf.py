#!/usr/bin/env python3
"""Rev E -> rev F: 20-60 V input.  The LM5175 4-switch buck-boost is replaced by an LM5148 80 V synchronous buck,
applied in place to the user's schematic and board.  python3 scripts/patch_revf.py [--dry]

Power stage: VIN -> Q1 BSC070N10LS5 (HS) -> SW1 -> L1 CYA1265-6R8M -> CS_P -> R42 2 mR -> VOUT (former VOUT_L merged)
             SW1 -> Q2 + Q6 BSC070N10LS5 (LS, parallel) -> GND
Hot-swap: OVLO 63 V, UVLO 14.6/13.6 V, dv/dt start (C91 10 nF + R103 1k), TIMER 47 nF, PLIM 126 W, RS 2.5 mR.
Numbers: scripts/calc_revf.py
"""
import sys, os, re, uuid, math
DRY = '--dry' in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__)); AD = os.path.join(HERE, '..'); REPO = os.path.join(AD, '..', '..')
SCH = os.path.join(AD, 'dell-t140-psu.kicad_sch'); PCB = os.path.join(AD, 'dell-t140-psu.kicad_pcb')
LIB = os.path.join(REPO, 'lib', 'dcups.kicad_sym')
sys.path.insert(0, os.path.join(REPO, 'tools'))
import sx

t = open(SCH).read()
if '"LM5148' in t: sys.exit('already patched (LM5148 present)')

# ---------------------------------------------------------------- helpers from gen.py (no sheet body)
src = open(os.path.join(HERE, 'legacy', 'gen.py')).read().split('# =========================================================================\n# SHEET')[0]
sys.argv.append('--force')
g = {'__file__': os.path.join(HERE, 'legacy', 'gen.py'), '__name__': 'genhelpers'}
exec(compile(src, 'gen.py(head)', 'exec'), g)
sys.argv.remove('--force')
g['uid'] = lambda: str(uuid.uuid4())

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

def sym_span(ref):
    m = re.search(r'\(property "Reference" "%s"' % re.escape(ref), t)
    if not m: raise KeyError(ref)
    s = t.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', t[s:s+40]): s = t.rfind('(symbol', 0, s)
    return s, block(t, s)

def sym_geom(ref):
    s, e = sym_span(ref); h = t[s:s+400]
    lib = re.search(r'lib_id "([^"]+)"', h).group(1)
    x, y, r = [float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', h).groups()]
    mir = re.search(r'\(mirror (\w)\)', h)
    return lib, g['pin_geom'](g['lib_symbol'](lib), x, y, int(r), mir.group(1) if mir else None)

def near(a, b): return abs(a - b) < 0.005
WIRE = re.compile(r'\(wire\s*\(pts\s*\(xy ([-\d.]+) ([-\d.]+)\)\s*\(xy ([-\d.]+) ([-\d.]+)\)\s*\)')
def wires():
    out = []
    for m in WIRE.finditer(t):
        s = t.rfind('(wire', 0, m.end()); out.append((s, block(t, s), [float(v) for v in m.groups()]))
    return out
def items_at(kind, x, y):
    """labels / power symbols / no_connects whose (at x y) matches"""
    res = []
    if kind == 'label':
        for m in re.finditer(r'\(label "([^"]+)"\s*\(at ([-\d.]+) ([-\d.]+)', t):
            if near(float(m.group(2)), x) and near(float(m.group(3)), y): res.append((m.start(), block(t, m.start()), m.group(1)))
    elif kind == 'power':
        for m in re.finditer(r'\(symbol\s*\(lib_id "power:([^"]+)"\)\s*\(at ([-\d.]+) ([-\d.]+)', t):
            if near(float(m.group(2)), x) and near(float(m.group(3)), y): res.append((m.start(), block(t, m.start()), m.group(1)))
    elif kind == 'nc':
        for m in re.finditer(r'\(no_connect\s*\(at ([-\d.]+) ([-\d.]+)', t):
            if near(float(m.group(1)), x) and near(float(m.group(2)), y): res.append((m.start(), block(t, m.start()), 'NC'))
    return res

CUTS = []   # (start, end, why)
def plan_remove(ref):
    lib, geom = sym_geom(ref)
    s, e = sym_span(ref); CUTS.append((s, e, 'symbol ' + ref))
    W = wires(); seen = set()
    for num, name, px, py, dx, dy in geom:
        if (px, py) in seen: continue
        seen.add((px, py))
        for c in items_at('nc', px, py): CUTS.append((c[0], c[1], ref + ' nc'))
        for ws, we, (x1, y1, x2, y2) in W:
            if near(x1, px) and near(y1, py): ex, ey = x2, y2
            elif near(x2, px) and near(y2, py): ex, ey = x1, y1
            else: continue
            others = [w for w in W if w[0] != ws and ((near(w[2][0], ex) and near(w[2][1], ey)) or (near(w[2][2], ex) and near(w[2][3], ey)))]
            CUTS.append((ws, we, '%s.%s stub' % (ref, num)))
            if others: continue
            for kind in ('label', 'power'):
                for c in items_at(kind, ex, ey): CUTS.append((c[0], c[1], '%s.%s %s %s' % (ref, num, kind, c[2])))

def stub_label(ref, pinnum):
    """(label start, end, name) at the stub end of a pin"""
    lib, geom = sym_geom(ref)
    for num, name, px, py, dx, dy in geom:
        if num != pinnum: continue
        for ws, we, (x1, y1, x2, y2) in wires():
            if near(x1, px) and near(y1, py): ex, ey = x2, y2
            elif near(x2, px) and near(y2, py): ex, ey = x1, y1
            else: continue
            L = items_at('label', ex, ey)
            if L: return L[0], (ex, ey)
    raise KeyError((ref, pinnum))

REMOVE = ['U1', 'Q3', 'Q4', 'R40', 'R50', 'R51', 'R52', 'R53', 'C71', 'C60', 'C61', 'C62', 'R62', 'R65', 'R66',
          'R67', 'D90', 'C65', 'C66', 'R68', 'R69', 'C67', 'R70', 'R71']
for r in REMOVE: plan_remove(r)

# relabels at specific pins (before cutting: label positions are absolute)
RELABEL = []
for ref, pin, new in (('L1', '2', 'CS_P'), ('R42', '1', 'CS_P'), ('Q1', '4', 'GH1'), ('Q2', '4', 'GL1')):
    (ls, le, old), _ = stub_label(ref, pin); RELABEL.append((ls, le, old, new, ref + '.' + pin))
# Q2 source (RS) -> GND power symbol
(qs, qe, qold), (qx, qy) = stub_label('Q2', '1')

if DRY:
    for s, e, why in sorted(CUTS): print('CUT', why, '|', re.sub(r'\s+', ' ', t[s:min(e, s + 90)]))
    for r in RELABEL: print('RELABEL', r[4], r[2], '->', r[3])
    print('Q2 source label', qold, 'at', qx, qy, '-> power:GND')
    sys.exit(0)

# ---------------------------------------------------------------- apply cuts + relabels (descending offsets)
edits = [(s, e, '') for s, e, _ in CUTS]
edits += [(ls, le, re.sub(r'\(label "[^"]+"', '(label "%s"' % new, t[ls:le], count=1)) for ls, le, old, new, _ in RELABEL]
edits.append((qs, qe, ''))
edits = sorted(set(edits), key=lambda x: -x[0])
for i in range(len(edits) - 1):
    assert edits[i + 1][1] <= edits[i][0], ('overlap', edits[i], edits[i + 1])
for s, e, rep in edits: t = t[:s] + rep + t[e:]
g['power']('GND', qx, qy)                                     # Q2 source -> GND
# merge VOUT_L into VOUT, rename the remaining LM5175 nets to the LM5148 ones
t = t.replace('(label "VOUT_L"', '(label "VOUT"')

# ---------------------------------------------------------------- values / parts
def set_props(ref, **kv):
    global t
    s, e = sym_span(ref); b = t[s:e]
    for k, v in kv.items():
        b, n = re.subn(r'(\(property "%s" ")[^"]*(")' % k, lambda mm: mm.group(1) + v + mm.group(2), b, count=1)
        if n == 0:
            vm = re.search(r'\(property "Value"', b); ve = block(b, vm.start())
            at = re.search(r'\(at ([-\d.]+) ([-\d.]+)', b).group(0)
            b = b[:ve] + f'\n\t\t(property "{k}" "{v}"\n\t\t\t{at} 0)\n\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n\t\t)' + b[ve:]
    t = t[:s] + b + t[e:]

VAL = {
 'Q1': ('BSC070N10LS5', 'C3278731', 'BSC070N10LS5ATMA1'), 'Q2': ('BSC070N10LS5', 'C3278731', 'BSC070N10LS5ATMA1'),
 'R42': ('2mR 1% 3W 2512', 'C2994640', 'HoLLR2512-3W-2mR-1%'),
 'R60': ('100k 1%', 'C25803', '0603WAF1003T5E'), 'R61': ('6.65k 1%', 'C60344', '0603WAF6651T5E'),
 'R63': ('110k 1%', 'C25805', '0603WAF1103T5E'), 'R64': ('11k 1%', 'C2906986', 'FRC0603F1102TS'),
 'C63': ('15nF 50V', 'C107076', 'CC0603KRX7R9BB153'), 'C68': ('2.2uF 16V', 'C23630', 'CL10A225KO8NNNC'),
 'C7': ('68uF 100V polymer', 'C55109800', 'MA100V68M10X13'), 'C8': ('68uF 100V polymer', 'C55109800', 'MA100V68M10X13'),
 'D1': ('SMCJ60A (uni TVS)', 'C438118', 'SMCJ60A'),
 'R20': ('15k 0.5W', 'C407212', '1210W2F1502T5E'), 'R21': ('267k 1%', 'C22963', '0603WAF2673T5E'),
 'R96': ('2.5mR 1% 3W 2512', 'C49164684', 'JER2512F3R2R5L'), 'R98': ('10.7k 1%', 'C22857', '0603WAF1072T5E'),
 'R100': ('1.96k 1%', 'C22854', '0603WAF1961T5E'), 'R101': ('31.6k 1%', 'C25967', '0603WAF3162T5E'),
 'C89': ('47nF 50V', 'C107093', 'CC0603KRX7R9BB473'),
}
for ref, (v, lc, mpn) in VAL.items(): set_props(ref, Value=v, LCSC=lc, MPN=mpn)
set_props('C7', Footprint='Capacitor_SMD:CP_Elec_10x12.5'); set_props('C8', Footprint='Capacitor_SMD:CP_Elec_10x12.5')

# ---------------------------------------------------------------- LM5148 symbol
def pin(typ, x, y, a, name, num):
    return (f'  (pin {typ} line (at {x} {y} {a}) (length 2.54) (name "{name}" (effects (font (size 1.016 1.016)))) '
            f'(number "{num}" (effects (font (size 1.016 1.016)))))')
L = [('VIN', 12, 'power_in'), ('EN', 19, 'input'), ('PFM/SYNC', 18, 'input'), ('CNFG', 3, 'input'), ('RT', 4, 'passive'),
     ('EXTCOMP', 5, 'passive'), ('FB', 6, 'input'), ('VCCX', 16, 'power_in')]
Rr = [('CBOOT', 15, 'passive'), ('HO', 13, 'output'), ('SW', 14, 'passive'), ('LO', 11, 'output'), ('ISNS+', 20, 'input'),
      ('VOUT', 21, 'input'), ('PG', 17, 'open_collector'), ('VCC', 9, 'power_out'), ('VDDA', 8, 'power_out')]
B = [('NC', 24, 'passive'), ('AGND', 7, 'power_in'), ('PGND', 10, 'power_in'), ('EP', 25, 'passive'), ('NC', 1, 'passive'),
     ('NC', 2, 'passive'), ('NC', 22, 'passive'), ('NC', 23, 'passive')]
P = [pin(ty, -15.24, 10.16 - 2.54 * i, 0, n, num) for i, (n, num, ty) in enumerate(L)]
P += [pin(ty, 15.24, 10.16 - 2.54 * i, 180, n, num) for i, (n, num, ty) in enumerate(Rr)]
P += [pin(ty, -7.62 + 2.54 * i, -15.24, 90, n, num) for i, (n, num, ty) in enumerate(B)]
def lm5148(name):
    short = name.split(':')[-1]
    return f'''(symbol "{name}"
 (pin_names (offset 1.016))
 (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at -12.7 13.97 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Value" "LM5148RGYR" (at 0 -19.05 0) (effects (font (size 1.27 1.27))))
 (property "Footprint" "Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm" (at 0 -21.59 0) (effects (font (size 1.27 1.27)) hide))
 (property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm5148.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (property "Description" "80 V synchronous buck controller, peak current mode, 5 V gate drive, VQFN-24 3.5x5.5" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (symbol "{short}_0_1"
  (rectangle (start -12.7 12.7) (end 12.7 -12.7) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{short}_1_1"
{chr(10).join(P)}
 )
)'''
lib = open(LIB).read()
if '"LM5148RGYR"' not in lib:
    lib = lib.rstrip()[:-1].rstrip() + '\n' + lm5148('LM5148RGYR') + '\n)\n'; open(LIB, 'w').write(lib)
g['LIBCACHE']['dcups:LM5148RGYR'] = sx.parse(lm5148('dcups:LM5148RGYR'))

# ---------------------------------------------------------------- new parts
R, C, place, text = g['R'], g['C'], g['place'], g['text']
KX, KY = 150, 212
text(KX - 4, KY - 14, 'F. BUCK CONVERTER (rev F, 20-60 V in): LM5148 80 V sync buck, 200 kHz (RT 110k), fixed 12 V (FB 49.9k to VDDA), PFM at light load,\n'
     'DRSS spread spectrum (CNFG 41.2k).  Q1 HS + Q2/Q6 LS = BSC070N10LS5 (100 V, 8.5 mR @4.5 V, 16 nC).  L1 6.8 uH, RS R42 2 mR:\n'
     'peak limit 24.5/30/36.5 A (49/60/73 mV), hiccup after 512 cycles.  Type II comp: R64 11k, C63 15 nF, C64 100 pF (fc ~10 kHz).\n'
     'EN: R60 100k / R61 6.65k -> on 16.0 V / off 15.0 V; also pulled low by LM5069 PGD and the crowbar latch (Q83).  VCCX = PGND (internal VCC).', 1.4)
place('dcups:LM5148RGYR', 'U1', 'LM5148RGYR', 'Package_DFN_QFN:Texas_RGY_R-PVQFN-N24_EP2.05x3.1mm', (KX + 14) * 2.54, (KY + 2) * 2.54,
      {'12': 'VIN', '19': 'EN', '18': 'VDDA', '3': 'LM_CNFG', '4': 'RT', '5': 'COMP', '6': 'FB', '16': 'GND',
       '15': 'BOOT1', '13': 'GH1', '14': 'SW1', '11': 'GL1', '20': 'CS_P', '21': 'VOUT', '17': 'PGOOD', '9': 'VCC', '8': 'VDDA',
       '7': 'GNDA', '10': 'GND', '25': 'GND', '24': 'GND', '1': 'GND', '2': 'GND', '22': 'GND', '23': 'GND'}, ref_off=(-12.7, -15.5))
R('R104', '41.2k 1%', KX - 2, KY + 10, 'LM_CNFG', 'GNDA')
R('R105', '49.9k 1%', KX + 2, KY + 10, 'FB', 'VDDA')
C('C92', '100nF 50V', KX + 26, KY + 10, 'VDDA', 'GNDA')
C('C93', '100nF 100V', KX + 30, KY + 10, 'VIN', 'GND')
place('Transistor_FET:BSC030N08NS5', 'Q6', 'BSC070N10LS5', 'Package_TO_SOT_SMD:TDSON-8-1', (KX + 38) * 2.54, (KY + 2) * 2.54,
      {'D': 'SW1', 'S': 'GND', 'G': 'GL1'}, ref_off=(5, -2))
# hot-swap dv/dt network (GATE -> R103 -> C91 -> GND)
R('R103', '1k 1%', KX + 46, KY - 2, 'HS_G', 'HS_DV')
C('C91', '10nF 100V', KX + 46, KY + 6, 'HS_DV', 'GND')

NEW = {'U1': ('C7470701', 'LM5148RGYR'), 'Q6': ('C3278731', 'BSC070N10LS5ATMA1'), 'R104': ('C23166', '0603WAF4122T5E'),
       'R105': ('C23184', '0603WAF4992T5E'), 'C92': ('C14663', 'CC0603KRX7R9BB104'), 'C93': ('C113803', 'CC0603KRX7R0BB104'),
       'R103': ('C21190', '0603WAF1001T5E'), 'C91': ('C282516', 'TCC0603X7R103K101CT')}
root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', t).group(1)
proj = re.search(r'\(instances\s*\(project "([^"]+)"', t).group(1)
new = '\n'.join(g['items']).replace('(path "/%s"' % g['ROOT'], '(path "/%s"' % root).replace('(project "%s"' % g['PROJ'], '(project "%s"' % proj)
used = set(int(x) for x in re.findall(r'"#PWR(\d+)"', t)); nxt = [max(used) + 1]
def repwr(m):
    v = '"#PWR%03d"' % nxt[0]; nxt[0] += 1; return v
new = re.sub(r'"#PWR\d+"', repwr, new)
# the new U1 keeps the deleted U1's symbol uuid (uuid5 'sym/U1'), so the board footprint link stays valid
ls = t.find('(lib_symbols'); le = block(t, ls)
t = t[:le - 1] + '\n' + lm5148('dcups:LM5148RGYR') + '\n' + t[le - 1:]
# drop the now-unused LM5175 library symbol
m = re.search(r'\(symbol "dcups:LM5175PWP"', t)
if m: t = t[:m.start()] + t[block(t, m.start()):]
cut = t.rfind('(sheet_instances')
t = t[:cut] + new + '\n\t' + t[cut:]
for ref, (lc, mpn) in NEW.items(): set_props(ref, LCSC=lc, MPN=mpn)
t = re.sub(r'\(rev "[^"]*"\)', '(rev "F")', t, count=1)
open(SCH, 'w').write(t)
print('schematic patched')
