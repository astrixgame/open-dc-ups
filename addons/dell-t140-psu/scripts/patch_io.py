#!/usr/bin/env python3
"""Rev G -> rev H, in place on the schematic.  python3 scripts/patch_io.py
  * J1: AMASS XT60PW -> Molex Mini-Fit Jr 2x3 (39-28-1063, C471417): pins 1-3 = VIN_RAW, pins 4-6 = GND (3 x 9 A).
    A 6-pin housing cannot be mixed up with the 4-pin CPU (J5) and 8-pin MB (J4) outputs.
  * J6: JST XH 2-pin for a rear-panel LED, lit while the 12 V converter is in regulation (LM5148 PG):
        V12SB -> R109 1.5k -> J6.1 (LED anode) ... J6.2 (cathode) -> Q88 BSS138 (gate = PGOOD) -> GND   (~6.7 mA)
  * D3 red FAULT (on board): lit while the crowbar latch holds the converter off.  Powered from VIN because 12VSB is dead then:
        VIN -> R106 15k (1210) -> D3 -> Q87 MMBT5551 (160 V) -> GND, base <- R107 47k <- LTC (latch output)   (1.2-3.9 mA)
  * D4 green MAIN ON (on board): V12_MAIN -> R108 4.7k -> D4 -> GND   (~2 mA)
"""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'fix_groups.py')).read().split('# 1. Q6 into the power-stage box')[0]
src = src.replace("if 'H. CROWBAR LATCH' in t: sys.exit('already done')", "")
g = {'__file__': os.path.join(HERE, 'fix_groups.py'), '__name__': 'io'}
exec(compile(src, 'fix_groups(head)', 'exec'), g)
G = g['g']; G['uid'] = lambda: str(uuid.uuid4())
t = g['t']; block = g['block']
if '"Reference" "J6"' in t: sys.exit('already patched (J6 exists)')
def near(a, b): return abs(a - b) < 0.005
def sym_span(ref):
    g['t'] = t; return g['sym_span'](ref)

# ---- remove old J1 (symbol + pin stubs + labels / power symbols at the stub ends), remember where it was
s, e = sym_span('J1'); h = t[s:s+400]
lid = re.search(r'lib_id "([^"]+)"', h).group(1)
x, y, r = [float(v) for v in re.search(r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', h).groups()]
mir = re.search(r'\(mirror (\w)\)', h)
emb = re.search(r'\(symbol "%s"' % re.escape(lid), t); esym = G['sx'].parse(t[emb.start():block(t, emb.start())])
cuts = [(s, e)]
for num, nm, px, py, dx, dy in G['pin_geom'](esym, x, y, int(r), mir.group(1) if mir else None):
    for wm in re.finditer(r'\(wire\s', t):
        ws = wm.start(); we = block(t, ws)
        pts = [tuple(map(float, q)) for q in re.findall(r'\(xy ([-\d.]+) ([-\d.]+)\)', t[ws:we])]
        if not any(near(a, px) and near(b, py) for a, b in pts): continue
        cuts.append((ws, we))
        for ex, ey in pts:
            if near(ex, px) and near(ey, py): continue
            for im in re.finditer(r'\((label "[^"]+"|symbol\s*\(lib_id "power:[^"]+"\))\s*\(at ([-\d.]+) ([-\d.]+)', t):
                if near(float(im.group(2)), ex) and near(float(im.group(3)), ey): cuts.append((im.start(), block(t, im.start())))
for cs, ce in sorted(set(cuts), key=lambda z: -z[0]): t = t[:cs] + t[ce:]
print('removed old J1 at', x, y)

# ---- new parts
G['items'].clear()
P, R, C, text = G['place'], G['R'], G['C'], G['text']
P('Connector_Generic:Conn_02x03_Top_Bottom', 'J1', 'Mini-Fit Jr 2x3 VIN 20-60V (1-3 +, 4-6 GND)',
  'Connector_Molex:Molex_Mini-Fit_Jr_5566-06A_2x03_P4.20mm_Vertical', x, y,
  {'1': 'VIN_RAW', '2': 'VIN_RAW', '3': 'VIN_RAW', '4': 'GND', '5': 'GND', '6': 'GND'}, ref_off=(-4, -6))
KX, KY = 240, 148                      # new box K (below block G)
text(KX + 2, KY + 2, 'K. STATUS LEDS + REAR-PANEL LED HEADER', 1.8, True)
text(KX + 2, KY + 5, 'J6 rear LED: lit while the 12 V converter is in regulation (PG). ~6.7 mA from 12VSB via R109 (use a plain LED, no built-in resistor).\n'
     'D3 red FAULT: a crowbar has fired and the latch holds the converter off (powered from VIN: 12VSB is dead then; 1.2-3.9 mA over 20-60 V).\n'
     'D4 green MAIN ON: the switched 12 V rail (PS_ON) is on.', 1.4)
R('R109', '1.5k 1%', KX + 4, KY + 14, 'V12SB', 'LED_A')
P('Connector_Generic:Conn_01x02', 'J6', 'Rear LED (JST XH 2p)', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical',
  (KX + 10) * 2.54, (KY + 15) * 2.54, {'1': 'LED_A', '2': 'LED_K'}, ref_off=(4, -2))
P('Transistor_FET:BSS138', 'Q88', 'BSS138', 'Package_TO_SOT_SMD:SOT-23', (KX + 18) * 2.54, (KY + 22) * 2.54,
  {'G': 'PGOOD', 'S': 'GND', 'D': 'LED_K'}, ref_off=(5, -2))
R('R106', '15k 0.5W', KX + 34, KY + 14, 'VIN', 'FLT_A', fp='Resistor_SMD:R_1210_3225Metric')
P('Device:LED', 'D3', 'RED FAULT', 'LED_SMD:LED_0603_1608Metric', (KX + 34) * 2.54, (KY + 20) * 2.54 + 1.27,
  {'2': 'FLT_A', '1': 'FLT_K'}, rot=90, ref_off=(3, -1))
P('Transistor_BJT:MMBT5551L', 'Q87', 'MMBT5551', 'Package_TO_SOT_SMD:SOT-23', (KX + 36) * 2.54, (KY + 27) * 2.54,
  {'B': 'FLT_B', 'E': 'GND', 'C': 'FLT_K'}, ref_off=(5, -2))
R('R107', '47k 1%', KX + 28, KY + 26, 'LTC', 'FLT_B')
R('R108', '4.7k 1%', KX + 52, KY + 14, 'V12_MAIN', 'MAIN_A')
P('Device:LED', 'D4', 'GREEN MAIN ON', 'LED_SMD:LED_0603_1608Metric', (KX + 52) * 2.54, (KY + 20) * 2.54 + 1.27,
  {'2': 'MAIN_A', '1': 'GND'}, rot=90, ref_off=(3, -1))
G['rect'](KX, KY, KX + 92, KY + 33)

NEW = {'J1': ('C471417', '39281063'), 'J6': ('C158012', 'B2B-XH-A(LF)(SN)'), 'Q88': ('C78284', 'BSS138'),
       'R109': ('C22843', '0603WAF1501T5E'), 'R106': ('C407212', '1210W2F1502T5E'), 'D3': ('C2286', 'KT-0603R'),
       'Q87': ('C2145', 'MMBT5551'), 'R107': ('C25819', '0603WAF4702T5E'), 'R108': ('C23162', '0603WAF4701T5E'),
       'D4': ('C12624', 'KT-0603G')}
root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', t).group(1)
proj = re.search(r'\(instances\s*\(project "([^"]+)"', t).group(1)
new = '\n'.join(G['items']).replace('(path "/%s"' % G['ROOT'], '(path "/%s"' % root).replace('(project "%s"' % G['PROJ'], '(project "%s"' % proj)
new = new.replace('(uuid "%s")' % uuid.uuid5(G['NS'], 'sym/J1'), '(uuid "%s")' % uuid.uuid5(G['NS'], 'sym/J1'))
used = set(int(v) for v in re.findall(r'"#PWR(\d+)"', t)); nxt = [max(used) + 1]
def repwr(mm):
    v = '"#PWR%03d"' % nxt[0]; nxt[0] += 1; return v
new = re.sub(r'"#PWR\d+"', repwr, new)
# library symbols used by the new parts must be embedded
ls = t.find('(lib_symbols'); le = block(t, ls)
for lid in ('Connector_Generic:Conn_02x03_Top_Bottom', 'Device:LED', 'Transistor_BJT:MMBT5551L', 'Connector_Generic:Conn_01x02', 'Transistor_FET:BSS138'):
    if '(symbol "%s"' % lid not in t[ls:le]:
        t = t[:le - 1] + '\n' + G['sx'].dump(G['lib_symbol'](lid), 2) + '\n' + t[le - 1:]; ls = t.find('(lib_symbols'); le = block(t, ls)
cut = t.rfind('(sheet_instances'); t = t[:cut] + new + '\n\t' + t[cut:]
for ref, (lc, mpn) in NEW.items():
    s, e = sym_span(ref)
    if '"LCSC"' in t[s:e]:
        t = t[:s] + re.sub(r'(\(property "LCSC" ")[^"]*', lambda m: m.group(1) + lc, t[s:e], count=1) + t[e:]
        s, e = sym_span(ref); t = t[:s] + re.sub(r'(\(property "MPN" ")[^"]*', lambda m: m.group(1) + mpn, t[s:e], count=1) + t[e:]
    else:
        vm = re.search(r'\(property "Value"', t[s:e]); ve = s + block(t[s:e], vm.start())
        t = t[:ve] + '\n\t\t(property "LCSC" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))\n\t\t(property "MPN" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (lc, mpn) + t[ve:]
REP = [('A. INPUT  (fuse -> TVS', 'A. INPUT  (J1 Mini-Fit Jr 2x3: pins 1-3 VIN, 4-6 GND -> fuse -> TVS')]
for a, b2 in REP:
    assert t.count(a) == 1, a; t = t.replace(a, b2)
t = re.sub(r'\(rev "[^"]*"\)', '(rev "H")', t, count=1)
open(g['SCH'], 'w').write(t)
print('patched: J1 Mini-Fit 2x3, J6 rear LED, D3 fault, D4 main-on')
