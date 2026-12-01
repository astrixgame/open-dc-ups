#!/usr/bin/env python3
"""Rev D -> rev E: hot-plug input stage (LM5069-2 hot-swap controller + CSD19532Q5B), applied in place to the
schematic and the board.  Run once from the add-on folder:  python3 scripts/patch_hotswap.py

New input path:  J1 -> VIN_RAW -> F1 -> VIN_F (D1 TVS, C90, UV/OV dividers, LM5069 VIN)
                 -> R96 2 mR -> HS_SNS -> Q5 (drain) -> Q5 (source) = VIN (LM5175 side, C1-C8, crowbar)
LM5069 PGD drives the LM5175 EN node: the converter stays off until Q5 is fully on, and also during OVLO / faults.
Design numbers: scripts/calc_hotswap.py
"""
import sys, os, re, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); AD = os.path.join(HERE, '..'); REPO = os.path.join(AD, '..', '..')
SCH = os.path.join(AD, 'dell-t140-psu.kicad_sch'); PCB = os.path.join(AD, 'dell-t140-psu.kicad_pcb')
LIB = os.path.join(REPO, 'lib', 'dcups.kicad_sym')
sys.path.insert(0, os.path.join(REPO, 'tools'))
import sx

t = open(SCH).read()
if '"Reference" "U2"' in t: sys.exit('already patched (U2 exists)')

# ---------------------------------------------------------------- LM5069 symbol
def pin(typ, x, y, a, name, num):
    return (f'  (pin {typ} line (at {x} {y} {a}) (length 2.54) (name "{name}" (effects (font (size 1.016 1.016)))) '
            f'(number "{num}" (effects (font (size 1.016 1.016)))))')
PINS = [pin('input', -10.16, 5.08, 0, 'VIN', 2), pin('input', -10.16, 2.54, 0, 'SENSE', 1),
        pin('input', -10.16, 0, 0, 'UVLO', 3), pin('input', -10.16, -2.54, 0, 'OVLO', 4),
        pin('output', 10.16, 5.08, 180, 'GATE', 10), pin('input', 10.16, 2.54, 180, 'OUT', 9),
        pin('open_collector', 10.16, 0, 180, 'PGD', 8), pin('passive', 10.16, -2.54, 180, 'TIMER', 6),
        pin('passive', 10.16, -5.08, 180, 'PWR', 7), pin('power_in', 0, -10.16, 90, 'GND', 5)]
def lm5069(name):
    return f'''(symbol "{name}"
 (pin_names (offset 1.016))
 (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at -7.62 8.89 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Value" "LM5069MM-2" (at 1.27 -8.89 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (property "Footprint" "Package_SO:VSSOP-10_3x3mm_P0.5mm" (at 0 -12.7 0) (effects (font (size 1.27 1.27)) hide))
 (property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm5069.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (property "Description" "9-80 V hot swap controller with power limiting, UVLO/OVLO, PGD; -2 = auto-retry. VSSOP-10" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (symbol "{name.split(':')[-1]}_0_1"
  (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{name.split(':')[-1]}_1_1"
{chr(10).join(PINS)}
 )
)'''
lib = open(LIB).read()
if '"LM5069MM-2"' not in lib:
    lib = lib.rstrip()[:-1].rstrip() + '\n' + lm5069('LM5069MM-2') + '\n)\n'; open(LIB, 'w').write(lib)

# ---------------------------------------------------------------- placement helpers from gen.py (no sheet body)
src = open(os.path.join(HERE, 'legacy', 'gen.py')).read().split('# =========================================================================\n# SHEET')[0]
sys.argv.append('--force')
g = {'__file__': os.path.join(HERE, 'legacy', 'gen.py'), '__name__': 'genhelpers'}
exec(compile(src, 'gen.py(head)', 'exec'), g)
sys.argv.remove('--force')
g['uid'] = lambda: str(uuid.uuid4())
g['LIBCACHE']['dcups:LM5069MM-2'] = sx.parse(lm5069('dcups:LM5069MM-2'))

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
def set_props(ref, **kv):
    global t
    m = re.search(r'\(property "Reference" "%s"' % ref, t); s = t.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', t[s:s+40]): s = t.rfind('(symbol', 0, s)
    e = block(t, s); b = t[s:e]
    for k, v in kv.items():
        b, n = re.subn(r'(\(property "%s" ")[^"]*(")' % k, lambda mm: mm.group(1) + v + mm.group(2), b, count=1)
        if n == 0:
            vm = re.search(r'\(property "Value"', b); ve = block(b, vm.start())
            at = re.search(r'\(at ([-\d.]+) ([-\d.]+)', b).group(0)
            b = b[:ve] + f'\n\t\t(property "{k}" "{v}"\n\t\t\t{at} 0)\n\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n\t\t)' + b[ve:]
    t = t[:s] + b + t[e:]

# ---------------------------------------------------------------- 1. move F1 pin 2 and D1 pin 1 onto VIN_F
def relabel(x, y, old, new):
    global t
    pat = re.compile(r'\(label "%s"(\s*\(at %s %s )' % (old, re.escape(x), re.escape(y)))
    t, n = pat.subn(lambda m: '(label "%s"%s' % (new, m.group(1)), t)
    assert n == 1, (x, y, n)
relabel('66.04', '83.82', 'VIN', 'VIN_F')     # F1 pin 2
relabel('91.44', '78.74', 'VIN', 'VIN_F')     # D1 (SMCJ43A) cathode -> connector side
# crowbar now backs up a shorted Q5 only: trip above the LM5069 OVLO maximum (44.6 V)
set_props('R21', Value='178k 1%', LCSC='C217820', MPN='ARG03FTC1783')

# ---------------------------------------------------------------- 2. new block
R, C, place, text = g['R'], g['C'], g['place'], g['text']
KX, KY = 80, 212
text(KX, KY - 14, 'E. HOT-PLUG INPUT (rev E): LM5069-2 + Q5 CSD19532Q5B (100 V).  Inrush limited by power limit (~105 W at 42 V, about 2 ms into ~230 uF).\n'
     'ILIM = 55 mV / 2 mR = 27.5 A (24.3 A min), circuit breaker 105 mV.  UVLO 10.5 V on / 9.5 V off, OVLO 42.9 V (41.2-44.6 V), 1 V hyst.\n'
     'TIMER 100 nF: insertion delay ~73 ms, fault time 2.8-9 ms, auto-retry.  PGD holds LM5175 EN low until Q5 is fully on (and on OVLO/fault).\n'
     'Kelvin-route SENSE/VIN to R96; C90 next to R96; D1 TVS at the connector absorbs the turn-off spike; D2 clamps VIN below GND.', 1.4)
R('R96', '2mR 1% 3W 2512', KX, KY, 'VIN_F', 'HS_SNS', fp='Resistor_SMD:R_2512_6332Metric')
C('C90', '100nF 100V', KX - 5, KY + 4, 'VIN_F', 'GND')
R('R97', '47.5k 1%', KX + 5, KY - 4, 'VIN_F', 'HS_UV')
R('R98', '16.9k 1%', KX + 5, KY + 6, 'HS_UV', 'GND')
R('R99', '47.5k 1%', KX + 9, KY - 4, 'VIN_F', 'HS_OV')
R('R100', '2.94k 1%', KX + 9, KY + 6, 'HS_OV', 'GND')
place('dcups:LM5069MM-2', 'U2', 'LM5069MM-2', 'Package_SO:VSSOP-10_3x3mm_P0.5mm', (KX + 22) * 2.54, (KY + 1) * 2.54,
      {'2': 'VIN_F', '1': 'HS_SNS', '3': 'HS_UV', '4': 'HS_OV', '10': 'HS_G', '9': 'VIN', '8': 'EN', '6': 'HS_TMR',
       '7': 'HS_PWR', '5': 'GND'}, ref_off=(-7.6, -10.5))
C('C89', '100nF 50V', KX + 33, KY + 6, 'HS_TMR', 'GND')
R('R101', '21k 1%', KX + 37, KY + 6, 'HS_PWR', 'GND')
R('R102', '10R 1%', KX + 33, KY - 4, 'HS_G', 'HS_GQ')
place('Transistor_FET:BSC030N08NS5', 'Q5', 'CSD19532Q5B', 'Package_TO_SOT_SMD:TDSON-8-1', (KX + 44) * 2.54, (KY - 2) * 2.54,
      {'D': 'HS_SNS', 'S': 'VIN', 'G': 'HS_GQ'}, ref_off=(5, -2))
place('Device:D_Schottky', 'D2', 'SS310B 100V 3A', 'Diode_SMD:D_SMB', (KX + 52) * 2.54, (KY + 2) * 2.54 + 1.27,
      {'1': 'VIN', '2': 'GND'}, rot=90)

NEW = {'U2': ('C111822', 'LM5069MM-2/NOPB'), 'Q5': ('C473333', 'CSD19532Q5B'), 'R96': ('C2994640', 'HoLLR2512-3W-2mR-1%'),
       'R97': ('C23061', '0603WAF4752T5E'), 'R99': ('C23061', '0603WAF4752T5E'), 'R98': ('C25954', '0603WAF1692T5E'),
       'R100': ('C2933190', 'FRC0603F2941TS'), 'R101': ('C22956', '0603WAF2102T5E'), 'R102': ('C22859', '0603WAF100JT5E'),
       'C89': ('C14663', 'CC0603KRX7R9BB104'), 'C90': ('C113803', 'CC0603KRX7R0BB104'), 'D2': ('C14281', 'SS310B')}

root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', t).group(1)
proj = re.search(r'\(instances\s*\(project "([^"]+)"', t).group(1)
new = '\n'.join(g['items']).replace('(path "/%s"' % g['ROOT'], '(path "/%s"' % root).replace('(project "%s"' % g['PROJ'], '(project "%s"' % proj)
used = set(int(x) for x in re.findall(r'"#PWR(\d+)"', t)); nxt = [max(used) + 1]
def repwr(m):
    v = '"#PWR%03d"' % nxt[0]; nxt[0] += 1; return v
new = re.sub(r'"#PWR\d+"', repwr, new)
# embed the LM5069 symbol (and any library symbol the new parts need) into lib_symbols
ls = t.find('(lib_symbols'); le = block(t, ls)
emb = '\n' + lm5069('dcups:LM5069MM-2') + '\n'
for lid in ('Device:D_Schottky', 'Transistor_FET:BSC030N08NS5', 'Device:R', 'Device:C', 'power:GND'):
    assert '(symbol "%s"' % lid in t[ls:le], lid
t = t[:le - 1] + emb + t[le - 1:]
cut = t.rfind('(sheet_instances')
t = t[:cut] + new + '\n\t' + t[cut:]
for ref, (lc, mpn) in NEW.items(): set_props(ref, LCSC=lc, MPN=mpn)
t = re.sub(r'\(rev "[^"]*"\)', '(rev "E")', t, count=1)
open(SCH, 'w').write(t)
print('schematic patched')

# ---------------------------------------------------------------- 3. board
import pcbnew
b = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in b.GetFootprints()}
def net(name):
    full = name if name == 'GND' else '/' + name
    n = b.FindNet(full)
    if n is None: n = pcbnew.NETINFO_ITEM(b, full); b.Add(n)
    return n
for ref, pad in (('F1', '2'), ('D1', '1')):
    for p in fps[ref].Pads():
        if p.GetNumber() == pad: p.SetNet(net('VIN_F'))
fps['R21'].SetValue('178k 1%'); fps['R21'].SetField('LCSC', 'C217820'); fps['R21'].SetField('MPN', 'ARG03FTC1783')
sym_uuid = {}
for m in re.finditer(r'\(property "Reference" "(U2|Q5|D2|R9[6-9]|R10[0-2]|C89|C90)"', t):
    s = t.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', t[s:s+40]): s = t.rfind('(symbol', 0, s)
    sym_uuid[m.group(1)] = re.search(r'\(uuid "([^"]+)"\)', t[s:m.start() + 4000]).group(1)
PARTS = [('U2', 'Package_SO:VSSOP-10_3x3mm_P0.5mm', 'LM5069MM-2',
          {'1': 'HS_SNS', '2': 'VIN_F', '3': 'HS_UV', '4': 'HS_OV', '5': 'GND', '6': 'HS_TMR', '7': 'HS_PWR', '8': 'EN', '9': 'VIN', '10': 'HS_G'}),
         ('Q5', 'Package_TO_SOT_SMD:TDSON-8-1', 'CSD19532Q5B', {'1': 'VIN', '2': 'VIN', '3': 'VIN', '4': 'HS_GQ', '5': 'HS_SNS'}),
         ('R96', 'Resistor_SMD:R_2512_6332Metric', '2mR 1% 3W 2512', {'1': 'VIN_F', '2': 'HS_SNS'}),
         ('R97', 'Resistor_SMD:R_0603_1608Metric', '47.5k 1%', {'1': 'VIN_F', '2': 'HS_UV'}),
         ('R98', 'Resistor_SMD:R_0603_1608Metric', '16.9k 1%', {'1': 'HS_UV', '2': 'GND'}),
         ('R99', 'Resistor_SMD:R_0603_1608Metric', '47.5k 1%', {'1': 'VIN_F', '2': 'HS_OV'}),
         ('R100', 'Resistor_SMD:R_0603_1608Metric', '2.94k 1%', {'1': 'HS_OV', '2': 'GND'}),
         ('R101', 'Resistor_SMD:R_0603_1608Metric', '21k 1%', {'1': 'HS_PWR', '2': 'GND'}),
         ('R102', 'Resistor_SMD:R_0603_1608Metric', '10R 1%', {'1': 'HS_G', '2': 'HS_GQ'}),
         ('C89', 'Capacitor_SMD:C_0603_1608Metric', '100nF 50V', {'1': 'HS_TMR', '2': 'GND'}),
         ('C90', 'Capacitor_SMD:C_0603_1608Metric', '100nF 100V', {'1': 'VIN_F', '2': 'GND'}),
         ('D2', 'Diode_SMD:D_SMB', 'SS310B 100V 3A', {'1': 'VIN', '2': 'GND'})]
bb = b.GetBoardEdgesBoundingBox()
x0 = pcbnew.ToMM(bb.GetRight()) + 30; y0 = pcbnew.ToMM(bb.GetTop()) + 5
for i, (ref, fpid, val, nets) in enumerate(PARTS):
    lib, name = fpid.split(':')
    fp = pcbnew.FootprintLoad('/usr/share/kicad/footprints/%s.pretty' % lib, name)
    fp.SetReference(ref); fp.SetValue(val); fp.SetFPIDAsString(fpid)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + (i % 3) * 9), pcbnew.FromMM(y0 + (i // 3) * 8)))
    fp.SetPath(pcbnew.KIID_PATH('/' + sym_uuid[ref])); fp.SetSheetname('/'); fp.SetSheetfile('dell-t140-psu.kicad_sch')
    b.Add(fp)
    lc, mpn = NEW[ref]; fp.SetField('LCSC', lc); fp.SetField('MPN', mpn)
    for k in ('LCSC', 'MPN'): fp.GetFieldByName(k).SetVisible(False)
    for p in fp.Pads():
        if p.GetNumber() in nets: p.SetNet(net(nets[p.GetNumber()]))
        elif ref == 'Q5' and p.GetNumber() in ('6', '7', '8'): p.SetNet(net('HS_SNS'))
b.BuildConnectivity(); pcbnew.SaveBoard(PCB, b)
print('board patched; new parts at x=%.1f mm (right of the latch parts)' % x0)
