#!/usr/bin/env python3
"""Rev C -> rev D patch of the USER'S schematic (in place, no regeneration).

Rev D = 180 W continuous main + 16 W 12VSB (16.3 A), 12-40 V in (32 V PSU / 24-28 V Pb battery, 12 V bench PSU).
  * Q80 AON6411 is 20 V / VGS +-12 V -> R80 150k / R81 75k  (VGS 8.0 V @12 V, 9.8 V @ crowbar trip)
  * UVLO R61 30.1k (on 11.0 V / off 10.2 V); input crowbar R21 160k (42.4 V)
  * R40 = R42 = 2.5 mR (valley >= 21.3 A, ISNS CC 17-23 A)
  * L1 CYA1265-6R8M (28 A sat, 15 A heat, 7.5/10 mR); F1 0456030.ER (30 A, 500 A@72 VDC, 81 A2s)
  * compensation Rc1 1.2k / Cc1 150 nF, CSLOPE 470 pF  (tools/calc180.py)
  * NEW: output-crowbar latch Q84/Q85/R91-R95/C88 on NB2 -> EN held low until input power is removed.
Run once; it refuses if Q84 already exists.
"""
import sys, os, re, uuid, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOTDIR = os.path.join(HERE, '..')
SCH = os.path.join(ROOTDIR, 'dc-ups.kicad_sch')

# ---- borrow the placement helpers from gen.py WITHOUT running its sheet body
src = open(os.path.join(HERE, 'gen.py')).read()
head = src.split('# =========================================================================\n# SHEET')[0]
sys.argv.append('--force')
g = {'__file__': os.path.join(HERE, 'gen.py'), '__name__': 'genhelpers'}
exec(compile(head, 'gen.py(head)', 'exec'), g)
sys.argv.remove('--force')
g['uid'] = lambda: str(uuid.uuid4())          # never collide with user uuids (helpers look uid up in g)

t = open(SCH).read()
if '"Reference" "Q84"' in t: sys.exit('already patched (Q84 exists)')

def block(text, start):
    """return end index of the s-expression starting at text[start]=='(' (string aware)"""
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

def sym_span(text, ref):
    m = re.search(r'\(property "Reference" "%s"' % re.escape(ref), text)
    if not m: raise KeyError(ref)
    s = text.rfind('(symbol', 0, m.start())
    while not re.match(r'\(symbol\s*\(lib_id', text[s:s+40]): s = text.rfind('(symbol', 0, s)
    return s, block(text, s)

def set_props(ref, **kv):
    global t
    s, e = sym_span(t, ref); b = t[s:e]
    for k, v in kv.items():
        pat = re.compile(r'(\(property "%s" ")((?:[^"\\]|\\.)*)(")' % k)
        if pat.search(b): b = pat.sub(lambda m: m.group(1) + v + m.group(3), b, count=1)
        else:   # add hidden property after Value
            vm = re.search(r'\(property "Value"', b); ve = block(b, vm.start())
            at = re.search(r'\(at ([-\d.]+) ([-\d.]+)', b).group(0)
            b = b[:ve] + f'\n\t\t(property "{k}" "{v}"\n\t\t\t{at} 0)\n\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n\t\t)' + b[ve:]
    t = t[:s] + b + t[e:]

CH = {
 'R21': ('160k 1%', 'C2930068', 'FRC0603F1603TS', None),
 'R61': ('30.1k 1%', 'C23000', '0603WAF3012T5E', None),
 'R80': ('150k 1%', 'C22807', '0603WAF1503T5E', None),
 'R81': ('75k 1%', 'C23242', '0603WAF7502T5E', None),
 'R40': ('2.5mR 1% 3W 2512', 'C49164684', 'JER2512F3R2R5L', None),
 'R42': ('2.5mR 1% 3W 2512', 'C49164684', 'JER2512F3R2R5L', None),
 'R64': ('1.2k 1%', 'C22765', '0603WAF1201T5E', None),
 'C63': ('150nF 50V', 'C513735', 'CC0603KRX7R9BB154', None),
 'C61': ('470pF 50V C0G', 'C106211', 'CC0603JRNPO9BN471', None),
 'L1':  ('CYA1265-6R8M 6.8uH 28A', 'C19268667', 'CYA1265-6.8UH', None),
 'F1':  ('0456030.ER 30A 125V', 'C187558', '0456030.ER', 'dcups:Fuse_4012_Littelfuse0456'),
 'Q80': ('AON6411 P-FET 20V', 'C81007', 'AON6411', None),
}
for ref, (val, lc, mpn, fp) in CH.items():
    kv = {'Value': val, 'LCSC': lc, 'MPN': mpn}
    if fp: kv['Footprint'] = fp
    set_props(ref, **kv)

# ---- sheet notes
TX = [
 (r'RSENSE = R40 = 4 mR: buck valley limit >= 13.3 A \(min tol\.\), boost peak limit >= 29 A\.',
  'RSENSE = R40 = 2.5 mR: buck valley limit >= 21.3 A (min tol.), boost peak limit >= 47 A.'),
 (r'Miller cap C80 \(100nF gate-drain\) \+ R81 give a ~6 ms ramp \(inrush ~3.8 A into 2 mF\);',
  'Miller cap C80 (100nF gate-drain) + R81 give a ~10 ms ramp (inrush ~2.4 A into 2 mF);'),
 (r'Q80 30 V rating is fine: bus is clamped to ~14.7 V by the output crowbar\.',
  'Q80 AON6411 is 20 V / VGS +-12 V: R80 150k / R81 75k -> VGS 8 V (9.8 V at the 14.7 V crowbar trip).'),
 (r'trips ~43\.8 V on VIN', 'trips ~42.4 V on VIN'),
 (r'Crowbar trip -> EN pulled low \(Q83\): converter stops, SCR unlatches; shorted FET -> F1 opens\.',
  'Crowbar trip -> EN pulled low (Q83) and LATCHED by Q84/Q85 (powered from VREG_IN): converter stays off until VIN is removed; shorted FET -> F1 opens.'),
 (r'Vtrip = 2\.495 V \* \(1 \+ Rtop/10k\) = 43\.8 V\.', 'Vtrip = 2.495 V * (1 + Rtop/10k) = 42.4 V (R21 160k).'),
 (r'conducts only above the 43\.8 V crowbar trip', 'conducts only above the 42.4 V crowbar trip'),
 (r'~ 6 A max \(VIN=24 V, 12 A out\)', '~ 8 A max (VIN=24 V, 16.3 A out)'),
 (r'12 V / 12 A \(140 W peak, 80 W max, 40 W avg\) bus', '12 V / 15 A (180 W continuous rating, 140 W 24/7) bus + 16 W 12VSB'),
 (r'R42 = 3\.5 mR : ISNS slow CC loop @ 50 mV -> ~14\.3 A \(peak load 11\.7 A\)',
  'R42 = 2.5 mR : ISNS slow CC loop @ 50 mV -> 20 A typ / 17 A min (load 15 A + 1.3 A 12VSB)'),
 (r'A trip also pulls EN low \(D81/D82/Q83\): converter stops, SCR unlatches;',
  'A trip pulls EN low (D81/D82/Q83) and the Q84/Q85 latch keeps it low (no restart into the SCR);'),
 (r'TYN1225 ITSM ~250 A \(~310 A2s\) > F1 melting I2t 154 A2s\.', 'TYN1225 ITSM ~250 A (~310 A2s) > F1 0456030 melting I2t 81 A2s.'),
 (r'fbw=3 kHz \(<fRHPZ/3 = 5 kHz\), Vin_min=10 V, Cout~700 uF\.',
  'Rc1 1.2k / Cc1 150 nF, CSLOPE 470 pF (tools/calc180.py): fbw 2.7-3.7 kHz (<fRHPZ/3 = 4.1 kHz @10.2 V), Io 16.3 A, Cout~700 uF.'),
 (r'UVLO on/off = 10\.4 V / 9\.5 V\.', 'UVLO on/off = 11.0 V / 10.2 V (R61 30.1k).'),
]
for a, b in TX:
    t, n = re.subn(a, b.replace('\\', '\\\\'), t)
    if n == 0: print('note not found:', a[:60])

# ---- new latch block (free sheet area right of Q83)
items = g['items']; R = g['R']; C = g['C']; place = g['place']; text = g['text']
KX, KY = 20, 192
text(KX, KY - 6, 'D. CROWBAR LATCH (rev D): any crowbar trip (NB2) latches Q84/Q85 from VREG_IN -> NB2 held high -> Q83 holds EN low.\n'
     'Converter stays off (no CC restart into the SCR) until VIN is removed (C20 bleeds in a few s).  C88 = noise filter.', 1.4)
R('R94', '1k 1%', KX, KY, 'NB2', 'LTB')
R('R95', '100k 1%', KX + 4, KY + 6, 'LTB', 'GND')
C('C88', '1nF 50V C0G', KX + 8, KY + 6, 'LTB', 'GND')
place('Transistor_BJT:MMBT3904', 'Q84', 'MMBT3904', 'Package_TO_SOT_SMD:SOT-23', (KX + 16) * 2.54, (KY + 2) * 2.54,
      {'B': 'LTB', 'E': 'GND', 'C': 'LTK'}, ref_off=(5, -2))
R('R92', '47k 1%', KX + 24, KY, 'LTK', 'LTP')
R('R93', '100k 1%', KX + 28, KY - 6, 'VREG_IN', 'LTP')
place('Transistor_BJT:Q_PNP_BEC', 'Q85', 'MMBT3906', 'Package_TO_SOT_SMD:SOT-23', (KX + 36) * 2.54, (KY + 2) * 2.54,
      {'B': 'LTP', 'E': 'VREG_IN', 'C': 'LTC'}, ref_off=(5, -2))
R('R91', '47k 1%', KX + 44, KY + 6, 'LTC', 'NB2')

# LCSC for new parts (place() reads lcsc_map by value|footprint; set explicitly to be safe)
NEWP = {'R94': ('C21190', '0603WAF1001T5E'), 'R95': ('C25803', '0603WAF1003T5E'), 'R93': ('C25803', '0603WAF1003T5E'),
        'R91': ('C25819', '0603WAF4702T5E'), 'R92': ('C25819', '0603WAF4702T5E'), 'C88': ('C106246', 'CC0603JRNPO9BN102'),
        'Q84': ('C20526', 'MMBT3904'), 'Q85': ('C53444', 'MMBT3906LT1G')}
# the symbol instance path must use the user's root uuid
root = re.search(r'\(kicad_sch\s*\(version \d+\)\s*\(generator "[^"]*"\)\s*\(generator_version "[^"]*"\)\s*\(uuid "([^"]+)"\)', t).group(1)
proj = re.search(r'\(instances\s*\(project "([^"]+)"', t).group(1)
new = '\n'.join(items).replace('(path "/%s"' % g['ROOT'], '(path "/%s"' % root).replace('(project "%s"' % g['PROJ'], '(project "%s"' % proj)
# power symbol refs must not clash with the user's #PWR numbers
used = set(int(x) for x in re.findall(r'"#PWR(\d+)"', t)); nxt = [max(used) + 1 if used else 1]
def repwr(m):
    v = '"#PWR%03d"' % nxt[0]; nxt[0] += 1; return v
new = re.sub(r'"#PWR\d+"', repwr, new)
t = t.rstrip()
cut = t.rfind('(sheet_instances')
t = t[:cut] + new + '\n\t' + t[cut:] + '\n'
# fix LCSC/MPN of new parts
for ref, (lc, mpn) in NEWP.items(): set_props(ref, LCSC=lc, MPN=mpn)
# title block rev
t = re.sub(r'\(rev "[^"]*"\)', '(rev "D")', t, count=1)
open(SCH, 'w').write(t)
print('patched', SCH)
