#!/usr/bin/env python3
"""Generate dc-ups.kicad_sch (12-40V -> 12V/12A buck-boost, LM5175, dual crowbar)."""
import sys as _g
if '--force' not in _g.argv:
    _g.exit('REFUSING: the project schematic/PCB are now the user\'s hand-edited files. Run with --force only to regenerate from scratch.')

import math, uuid, copy, os, sys
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools'))
import sx
from sx import Str

OUT = os.path.join(os.path.dirname(__file__), '..')
from lcsc_map import M as LCSC
SYM = '/usr/share/kicad/symbols/'
NS = uuid.UUID('6f1c7b9e-3a52-4d0e-9b7a-0c5e2f4a8d11')
ROOT = str(uuid.uuid5(NS, 'root'))
PROJ = 'dc-ups'
G = 2.54

_cnt = [0]
def uid():
    _cnt[0] += 1
    return str(uuid.uuid5(NS, 'n%d' % _cnt[0]))
def f(v):
    s = ('%.3f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

# ---------------------------------------------------------------- libraries
LM5175_SYM = '''
(symbol "LM5175PWP"
 (pin_names (offset 1.016))
 (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at -10.16 20.32 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Value" "LM5175PWP" (at -10.16 -29.21 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (property "Footprint" "dcups:HTSSOP-28-1EP_PWP0028V" (at 0 -31.75 0) (effects (font (size 1.27 1.27)) hide))
 (property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm5175.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (property "Description" "75V 4-switch synchronous buck-boost controller, HTSSOP-28 (PWP). Pinout per SNVSA37A" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
 (symbol "LM5175PWP_0_1"
  (rectangle (start -10.16 17.78) (end 10.16 -20.32) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "LM5175PWP_1_1"
%s
 ))
'''
# (pin number, name, type, side, slot)  side L/R/B ; slot index from top / left
LP = [
 ('1','EN/UVLO','passive','L',0),('2','VIN','passive','L',1),('3','VISNS','passive','L',2),
 ('4','MODE','passive','L',3),('5','DITH','passive','L',4),('6','RT/SYNC','passive','L',5),
 ('7','SLOPE','passive','L',6),('8','SS','passive','L',7),('9','COMP','passive','L',8),
 ('11','FB','passive','L',9),('12','VOSNS','passive','L',10),('13','ISNS(-)','passive','L',11),
 ('14','ISNS(+)','passive','L',12),
 ('24','BIAS','passive','R',0),('23','VCC','power_out','R',1),('17','PGOOD','open_collector','R',2),
 ('16','CS','passive','R',3),('15','CSG','passive','R',4),
 ('19','HDRV2','output','R',5),('18','SW2','passive','R',6),('20','BOOT2','passive','R',7),('21','LDRV2','output','R',8),
 ('27','HDRV1','output','R',9),('28','SW1','passive','R',10),('26','BOOT1','passive','R',11),('25','LDRV1','output','R',12),
 ('10','AGND','power_in','B',0),('29','PowerPAD','power_in','B',1),('22','PGND','power_in','B',2),
]
def lm5175_text():
    out = []
    for num, name, typ, side, slot in LP:
        if side == 'L': x, y, a = -12.7, 15.24 - 2.54*slot, 0
        elif side == 'R': x, y, a = 12.7, 15.24 - 2.54*slot, 180
        else: x, y, a = -5.08 + 5.08*slot, -22.86, 90
        out.append(f' (pin {typ} line (at {f(x)} {f(y)} {a}) (length 2.54) (name "{name}" (effects (font (size 1.016 1.016)))) (number "{num}" (effects (font (size 1.016 1.016)))))')
    return LM5175_SYM % '\n'.join(out)

LIBCACHE = {}
def lib_symbol(libid):
    """Return flattened symbol sexpr named with libid (Lib:Name)."""
    if libid in LIBCACHE: return LIBCACHE[libid]
    lib, name = libid.split(':')
    if lib == 'dcups':
        s = sx.parse(lm5175_text())
    else:
        file = SYM + lib + '.kicad_sym'
        s = sx.load_lib_symbol(file, name)
        ext = sx.find(s, 'extends')
        if ext:
            parent = copy.deepcopy(sx.load_lib_symbol(file, ext[0][1]))
            pname = parent[1]
            props = {p[1]: p for p in sx.find(s, 'property')}
            newp = []
            for c in parent:
                if isinstance(c, list) and c and c[0] == 'property' and c[1] in props:
                    newp.append(props.pop(c[1]))
                else: newp.append(c)
            for p in props.values(): newp.append(p)
            parent = newp
            def ren(n):
                for i, c in enumerate(n):
                    if isinstance(c, list):
                        if c and c[0] == 'symbol' and isinstance(c[1], str) and c[1].startswith(pname):
                            c[1] = Str(name + c[1][len(pname):])
                        ren(c)
            parent[1] = Str(name); ren(parent)
            s = parent
    s = copy.deepcopy(s)
    s[1] = Str(libid)
    LIBCACHE[libid] = s
    return s

# ---------------------------------------------------------------- emitter
items = []          # schematic body strings
pwr_n = [0]
def eff(sz=1.27, hide=False, just=None, rot=None):
    j = f' (justify {just})' if just else ''
    return f'(effects (font (size {sz} {sz})){j}{" hide" if hide else ""})'

def wire(x1, y1, x2, y2):
    items.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid "{uid()}"))')

LJ = {0: 'left bottom', 180: 'right bottom', 90: 'left bottom', 270: 'right bottom'}
def label(x, y, net, ang):
    items.append(f'(label "{net}" (at {f(x)} {f(y)} {ang}) (effects (font (size 1.27 1.27)) (justify {LJ[ang]})) (uuid "{uid()}"))')

def textmm(x, y, s, sz=1.8, bold=False):
    s = s.replace('"', "'").replace('\n', '\\n')
    items.append(f'(text "{s}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {sz} {sz}){" bold" if bold else ""}) (justify left top)) (uuid "{uid()}"))')

def text(x, y, s, sz=1.8, bold=False): textmm(x*G, y*G, s, sz, bold)
def rect(x1, y1, x2, y2):
    x1, y1, x2, y2 = x1*G, y1*G, x2*G, y2*G
    items.append(f'(rectangle (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid "{uid()}"))')

def junction(x, y):
    items.append(f'(junction (at {f(x)} {f(y)}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')

REFS = {}
def pin_geom(sym, x, y, rot, mirror):
    out = []
    for num, name, px, py, ang, typ in sx.pins(sym):
        if mirror == 'x': py, ang = -py, -ang
        c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        rx, ry = px*c - py*s, px*s + py*c
        ao = ang + 180 + rot
        dx, dy = round(math.cos(math.radians(ao))), -round(math.sin(math.radians(ao)))
        out.append((num, name, round(x + rx, 3), round(y - ry, 3), dx, dy))
    return out

def place(libid, ref, value, fp, x, y, nets, rot=0, mirror=None, props=None, lblsz=None,
          ref_off=None, hide_ref=False, stub=2.54):
    props = dict(props or {})
    _k = f"{value}|{(fp or '').split(':')[-1]}"
    if _k in LCSC: props['LCSC'], props['MPN'] = LCSC[_k]
    sym = lib_symbol(libid)
    geom = pin_geom(sym, x, y, rot, mirror)
    done = set()
    for num, name, px, py, dx, dy in geom:
        net = nets.get(num, nets.get(name, None)) if nets else None
        if net == 'SKIP': continue
        key = (px, py)
        if key in done: continue
        done.add(key)
        if net is None:
            items.append(f'(no_connect (at {f(px)} {f(py)}) (uuid "{uid()}"))'); continue
        ex, ey = px + dx*stub, py + dy*stub
        if net in ('GND', 'GNDA') and (dx, dy) == (0, 1):
            wire(px, py, ex, ey); power(net, ex, ey)
        else:
            wire(px, py, ex, ey)
            ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
            label(ex, ey, net, ang)
    # instance
    px_, py_ = (ref_off or (3.0, -1.27))
    mir = f' (mirror {mirror})' if mirror else ''
    pr = [('Reference', ref, (x+px_, y+py_), 'left', hide_ref),
          ('Value', value, (x+px_, y+py_+2.54), 'left', False),
          ('Footprint', fp or '', (x, y), None, True),
          ('Datasheet', (props or {}).get('Datasheet', ''), (x, y), None, True),
          ('Description', (props or {}).get('Description', ''), (x, y), None, True)]
    body = [f'(symbol (lib_id "{libid}") (at {f(x)} {f(y)} {rot}){mir} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uuid.uuid5(NS, "sym/" + ref)}")']
    for k, v, (ax, ay), j, hide in pr:
        body.append(f'  (property "{k}" "{v}" (at {f(ax)} {f(ay)} 0) {eff(1.27, hide, j)})')
    for k, v in (props or {}).items():
        if k in ('Datasheet', 'Description'): continue
        body.append(f'  (property "{k}" "{v}" (at {f(x)} {f(y)} 0) {eff(1.27, True)})')
    seen = []
    for num, *_ in sx.pins(sym):
        if num in seen: continue
        seen.append(num); body.append(f'  (pin "{num}" (uuid "{uuid.uuid5(NS, "pin/" + ref + "/" + num)}"))')
    body.append(f'  (instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit 1))))')
    body.append(')')
    items.append('\n'.join(body))
    REFS[ref] = value

def power(name, x, y, flag=False):
    pwr_n[0] += 1
    libid = 'power:' + name
    lib_symbol(libid)
    ref = f'#PWR{pwr_n[0]:03d}' if not flag else f'#FLG{pwr_n[0]:03d}'
    items.append(f'''(symbol (lib_id "{libid}") (at {f(x)} {f(y)} 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board yes) (dnp no) (uuid "{uid()}")
  (property "Reference" "{ref}" (at {f(x)} {f(y+3)} 0) {eff(1.27, True)})
  (property "Value" "{name}" (at {f(x)} {f(y+3)} 0) {eff(1.27)})
  (property "Footprint" "" (at {f(x)} {f(y)} 0) {eff(1.27, True)})
  (property "Datasheet" "" (at {f(x)} {f(y)} 0) {eff(1.27, True)})
  (pin "1" (uuid "{uid()}"))
  (instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))''')

def flag(net, x, y):
    """PWR_FLAG sitting on a net via short stub + label (flag above, label below)."""
    place('power:PWR_FLAG', f'#FLG{len(items):04d}', 'PWR_FLAG', '', x, y, {'1': net}, ref_off=(2.0, -1.5), hide_ref=True)

# --- convenience wrappers --------------------------------------------------
def pv(kx, ky): return (kx*G, ky*G + 1.27)       # origin for vertical 2-pin parts (pins land on grid)
def R(ref, val, kx, ky, n1, n2, fp='Resistor_SMD:R_0603_1608Metric', **kw):
    place('Device:R', ref, val, fp, *pv(kx, ky), {'1': n1, '2': n2}, **kw)
def C(ref, val, kx, ky, n1, n2, fp='Capacitor_SMD:C_0603_1608Metric', **kw):
    place('Device:C', ref, val, fp, *pv(kx, ky), {'1': n1, '2': n2}, **kw)
def CP(ref, val, kx, ky, n1, n2, fp='Capacitor_SMD:CP_Elec_10x10', **kw):
    place('Device:C_Polarized', ref, val, fp, *pv(kx, ky), {'1': n1, '2': n2}, **kw)

# =========================================================================
# SHEET
# =========================================================================
text(8, 8, 'SERVER POWER BOARD : 12-40 V in  ->  12 V / 12 A (140 W peak, 80 W max, 40 W avg) bus, CPU 4-pin + MB 8-pin, PS_ON / PWR_OK, 12VSB, crowbar + fuse OVP', 3.5, True)
text(8, 14, 'Controller: TI LM5175 (75 V 4-switch synchronous buck-boost), fsw = 200 kHz, DCM at light load, hiccup.  '
            'Nets are connected by labels; same name = same net.', 1.8)

# ---- A. INPUT -------------------------------------------------------------
rect(6, 20, 232, 54)
text(8, 21, 'A. INPUT  (fuse -> TVS -> bulk/ceramic input caps)', 2.2, True)
place('Connector_Generic:Conn_01x02', 'J1', 'XT60PW-M VIN 12-40V', 'Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal',
      16*G, 32*G, {'1': 'GND', '2': 'VIN_RAW'}, ref_off=(3, -3), props={'Description': 'AMASS XT60PW-M: pad1 = -, pad2 = +'})
place('Device:Fuse', 'F1', '0451020.MRL 20A 65V', 'dcups:Fuse_2410_Littelfuse0451', *pv(26, 30), {'1': 'VIN_RAW', '2': 'VIN'})
place('Device:D_Zener', 'D1', 'SMCJ43A (uni TVS)', 'Diode_SMD:D_SMC', *pv(36, 33), {'1': 'VIN', '2': 'GND'}, rot=270)
for i in range(6):
    C(f'C{1+i}', '4.7uF 100V X7R', 44+4*i, 33, 'VIN', 'GND', fp='Capacitor_SMD:C_1210_3225Metric', ref_off=(1.5, -1.27))
CP('C7', '100uF 63V', 70, 33, 'VIN', 'GND')
CP('C8', '100uF 63V', 76, 33, 'VIN', 'GND')
flag('VIN', 86*G, 30*G); flag('GND', 92*G, 30*G)
text(8, 50, 'F1 blows if a crowbar fires into a stiff source.  SMCJ43A: stand-off 43 V, V(BR) 47.8-52.8 V -> conducts only above the 43.8 V crowbar trip (fast spikes only; check Vc vs LM5175 60 V abs max).\n'
            'Ceramic ripple current: Icin_rms ~ Iout*sqrt(D(1-D)) ~ 6 A max (VIN=24 V, 12 A out).  Add reverse-polarity FET if the source can be miswired.', 1.5)

# ---- B/C. CROWBARS --------------------------------------------------------
def crowbar(p, ky0, vsup, rtop, rtopv, title, dropper):
    """p: ref prefix number base; rail = net being protected."""
    rail = vsup[0]
    sup = vsup[1]
    b = p
    rect(6, ky0, 96, ky0+34)
    text(8, ky0+1, title, 2.2, True)
    kx = 10
    if dropper:
        R(f'R{b}', '4.7k 0.5W', kx, ky0+10, rail, sup, fp='Resistor_SMD:R_1210_3225Metric')
        place('Device:D_Zener', f'D{b}', 'BZT52C12 12V', 'Diode_SMD:D_SOD-123', *pv(kx+5, ky0+12), {'1': sup, '2': 'GND'}, rot=270)
        C(f'C{b}', '22uF 25V X7R', kx+10, ky0+12, sup, 'GND', fp='Capacitor_SMD:C_1210_3225Metric')
        kx += 14
    refd = f'REF{b}'; kk = f'K{b}'; bb = f'B{b}'; cc = f'CC{b}'; gg = f'GATE{b}'
    R(f'R{b+1}', rtopv, kx+6, ky0+10, rail, refd)
    R(f'R{b+2}', '10k 1%', kx+6, ky0+16, refd, 'GND')
    C(f'C{b+1}', '10nF', kx+11, ky0+16, refd, 'GND')
    place('Reference_Voltage:TL431DBZ', f'U{b}', 'TL431', 'Package_TO_SOT_SMD:SOT-23', (kx+18)*G, (ky0+14)*G,
          {'2': refd, '1': kk, '3': 'GND'}, ref_off=(3, 3))
    R(f'R{b+3}', '2.2k 1%', kx+24, ky0+10, sup, kk)
    R(f'R{b+4}', '2.2k 1%', kx+29, ky0+10, kk, bb)
    place('Transistor_BJT:Q_PNP_BEC', f'Q{b}', 'MMBT3906', 'Package_TO_SOT_SMD:SOT-23', (kx+38)*G, (ky0+14)*G,
          {'1': bb, '2': sup, '3': cc}, mirror='x')
    R(f'R{b+5}', '150R 1%', kx+42, ky0+20, cc, gg)
    R(f'R{b+6}', '1k 1%', kx+47, ky0+20, gg, 'GND')
    C(f'C{b+2}', '10nF', kx+52, ky0+20, gg, 'GND')
    anode = rail
    place('Device:Q_SCR_KAG', f'Q{b+1}', 'TYN1225RG SCR 25A', 'Package_TO_SOT_THT:TO-220-3_Vertical', (kx+60)*G, (ky0+18)*G,
          {'G': gg, 'A': anode, 'K': 'GND'})
    return kx

crowbar(20, 66, ('VIN', 'VREG_IN'), 'R21', '165k 1%', 'B. INPUT CROWBAR  (trips ~43.8 V on VIN, latches via SCR -> F1 opens)', True)
crowbar(30, 108, ('VOUT_L', 'VOUT_L'), 'R31', '48.7k 1%', 'C. OUTPUT CROWBAR  (trips ~14.7 V on 12 V rail, protects load if a bridge FET shorts)', False)
text(8, 101, 'Vtrip = 2.495 V * (1 + Rtop/10k) = 43.8 V.  Zener+4.7k make a 12 V housekeeping rail so the TL431 (Vka<=37 V) never sees VIN directly.\n'
            'Gate drive is stolen from the 22 uF reservoir: ~70 mA for >1 ms, SCR latches in microseconds.', 1.5)
text(8, 143, 'Vtrip = 2.495 V * (1 + 48.7k/10k) = 14.7 V.  Gate current ~85 mA from the output caps.  A trip also pulls EN low (D81/D82/Q83): converter stops, SCR unlatches;\n'
             'a shorted bridge FET (VIN->SCR) is cleared by F1.  TYN1225 ITSM ~250 A (~310 A2s) > F1 melting I2t 154 A2s.', 1.5)

# ---- D. POWER STAGE -------------------------------------------------------
# power stage sits top-right of the lower half; coordinates in mm
PX0, PY0 = 100*G, 68*G
rect(100, 66, 232, 104)
text(102, 67, 'D. POWER STAGE  (4-switch bridge: QH1/QL1 buck leg, QH2/QL2 boost leg)', 2.2, True)
def fet(ref, x, y, d, s, g):
    place('Transistor_FET:BSC030N08NS5', ref, 'BSC030N08NS5', 'Package_TO_SOT_SMD:TDSON-8-1', x, y,
          {'D': d, 'S': s, 'G': g}, props={'MPN': 'BSC030N08NS5'})
X1, X2 = 118*G, 154*G
Y1, Y2 = 80*G, 80*G + 10.16
fet('Q1', X1, Y1, 'VIN', 'SW1', 'GH1')
fet('Q2', X1, Y2, 'SW1', 'RS', 'GL1')
fet('Q3', X2, Y1, 'VOUT', 'SW2', 'GH2')
fet('Q4', X2, Y2, 'SW2', 'RS', 'GL2')
place('Device:L', 'L1', 'SRP1265A-6R8M 6.8uH 18A', 'Inductor_SMD:L_Bourns_SRP1245A', (X1+X2)/2 + 1.27, Y1 + 5.08, {'1': 'SW1', '2': 'SW2'}, rot=90, ref_off=(-4, -5.0))
textmm(X1+6, Y1-9, 'QH1', 1.5); textmm(X1+6, Y2+9, 'QL1', 1.5); textmm(X2+6, Y1-9, 'QH2', 1.5); textmm(X2+6, Y2+9, 'QL2', 1.5)
# current-sense shunts (low side, both legs return through RS)
R('R40', '4mR 1% 3W 2512', 134, 90, 'RS', 'GND', fp='Resistor_SMD:R_2512_6332Metric')
textmm(126*G, 98*G, 'RSENSE = R40 = 4 mR: buck valley limit >= 13.3 A (min tol.), boost peak limit >= 29 A.  Kelvin-route CS/CSG', 1.5)
# output cap bank
for i in range(6):
    C(f'C{10+i}', '22uF 25V X7R', 164+4*i, 86, 'VOUT', 'GND', fp='Capacitor_SMD:C_1210_3225Metric', ref_off=(1.5, -1.27))
CP('C16', '330uF 25V', 190, 86, 'VOUT', 'GND', fp='Capacitor_SMD:CP_Elec_8x10.5')
CP('C17', '330uF 25V', 196, 86, 'VOUT', 'GND', fp='Capacitor_SMD:CP_Elec_8x10.5')
# output current shunt (ISNS) + output connector
R('R42', '3.5mR 1% 3W 2512', 206, 84, 'VOUT', 'VOUT_L', fp='Resistor_SMD:R_2512_6332Metric')
C('C18', '22uF 25V X7R', 214, 86, 'VOUT_L', 'GND', fp='Capacitor_SMD:C_1210_3225Metric')
textmm(203*G, 93*G, 'R42 = 3.5 mR : ISNS slow CC loop @ 50 mV -> ~14.3 A (peak load 11.7 A)', 1.5)
flag('VOUT', 188*G, 76*G); flag('VOUT_L', 220*G, 76*G)
text(102, 101, 'Gates are driven through R50-R53 (2.2R) located next to each FET.  60 V-class would be marginal on SW1/SW2 ringing; 80 V parts used.', 1.5)

# gate resistors
R('R50', '2.2R 1%', 108, 76, 'HDRV1', 'GH1'); R('R51', '2.2R 1%', 108, 84, 'LDRV1', 'GL1')
R('R52', '2.2R 1%', 144, 76, 'HDRV2', 'GH2'); R('R53', '2.2R 1%', 144, 84, 'LDRV2', 'GL2')

# ---- E. CONTROLLER ---------------------------------------------------------
rect(100, 108, 232, 190)
text(102, 109, 'E. LM5175 CONTROLLER AND SUPPORT NETWORKS', 2.2, True)
place('dcups:LM5175PWP', 'U1', 'LM5175PWP', 'dcups:HTSSOP-28-1EP_PWP0028V', 160*G, 138*G, {
    '1': 'EN', '2': 'VIN_IC', '3': 'VIN', '4': 'MODE', '5': 'DITH', '6': 'RT', '7': 'SLOPE', '8': 'SS', '9': 'COMP',
    '11': 'FB', '12': 'VOUT', '13': 'ISNS_N', '14': 'ISNS_P',
    '24': 'VOUT', '23': 'VCC', '17': 'PGOOD', '16': 'CS', '15': 'CSG',
    '19': 'HDRV2', '18': 'SW2', '20': 'BOOT2', '21': 'LDRV2',
    '27': 'HDRV1', '28': 'SW1', '26': 'BOOT1', '25': 'LDRV1',
    '10': 'GNDA', '29': 'GNDA', '22': 'GND'}, props={'MPN': 'LM5175PWPR'}, ref_off=(-10, -22))
place('Device:NetTie_2', 'NT1', 'AGND-PGND star', 'NetTie:NetTie-2_SMD_Pad0.5mm', 160*G+25.4, 138*G+38.1, {'1': 'GNDA', '2': 'GND'}, rot=0, ref_off=(-2, -4))
flag('GNDA', 148*G, 176*G)

# left column (control / setpoints) -----------------------------------------
text(102, 112, 'UVLO / mode / timing', 1.8, True)
R('R60', '249k 1%', 105, 120, 'VIN', 'EN');         R('R61', '34.8k 1%', 109, 120, 'EN', 'GNDA')
R('R62', '49.9k 1%', 113, 120, 'MODE', 'GNDA');     R('R63', '133k 1%', 117, 120, 'RT', 'GNDA')
C('C60', '100nF 50V', 121, 120, 'DITH', 'GNDA');     C('C61', '330pF 50V C0G', 125, 120, 'SLOPE', 'GNDA')
text(102, 127, 'UVLO on/off = 10.4 V / 9.5 V.  MODE 49.9k = DCM + hiccup (light-load efficiency, converter is always on for 12VSB).  RT 133k = 200 kHz.  100 nF dither = +/-5 % @ 420 Hz.', 1.4)
text(102, 130, 'Soft-start / compensation / feedback', 1.8, True)
C('C62', '100nF 50V', 105, 138, 'SS', 'GNDA')
R('R64', '2.37k 1%', 109, 138, 'COMP', 'COMP_R'); C('C63', '100nF 50V', 113, 138, 'COMP_R', 'GNDA'); C('C64', '100pF 50V C0G', 117, 138, 'COMP', 'GNDA')
R('R65', '280k 1%', 121, 138, 'VOUT', 'FB');  R('R66', '20k 1%', 125, 138, 'FB', 'GNDA')
text(102, 145, 'Vout = 0.8 V*(1+280k/20k) = 12.0 V.  tss = 0.8V*0.1uF/5uA = 16 ms.  Rc1/Cc1 from datasheet eq.43/44: fbw=3 kHz (<fRHPZ/3 = 5 kHz), Vin_min=10 V, Cout~700 uF. Verify with a Bode plot.', 1.4)
text(102, 148, 'Filters / bias', 1.8, True)
R('R67', '10R 1%', 105, 156, 'VIN_D', 'VIN_IC'); place('Device:D_Schottky', 'D90', 'SS14', 'Diode_SMD:D_SMA', *pv(101, 156), {'1': 'VIN_D', '2': 'VIN'}, rot=270); C('C65', '100nF 50V', 109, 156, 'VIN_IC', 'GNDA')
R('R68', '100R 1%', 113, 156, 'ISNS_P', 'VOUT');   R('R69', '100R 1%', 117, 156, 'ISNS_N', 'VOUT_L'); C('C66', '1uF 16V X7R', 121, 156, 'ISNS_P', 'ISNS_N')
R('R70', '100R 1%', 125, 156, 'CS', 'RS');         R('R71', '100R 1%', 129, 156, 'CSG', 'GND');       C('C67', '47pF 50V C0G', 133, 156, 'CS', 'CSG')
R('R72', '10k 1%', 105, 168, 'PGOOD', 'V5SB'); C('C68', '1uF 16V X7R', 109, 168, 'VCC', 'GND'); C('C69', '100nF 50V', 113, 168, 'VOUT', 'GND')
C('C70', '100nF 50V', 117, 168, 'BOOT1', 'SW1'); C('C71', '100nF 50V', 121, 168, 'BOOT2', 'SW2')
text(102, 172, 'D90 blocks VCC back-feeding the input rail when VIN < VCC (datasheet 11.1, external BIAS).', 1.4)
text(102, 175, 'BIAS pin = VOUT (12 V): VCC regulator runs off the output after start-up, saving ~1 W of gate-drive loss at 40 V in.', 1.4)
text(102, 178, 'CS/CSG: 100R + 47 pF filter per datasheet; ISNS(+)->ISNS(-) is the output-side slow current-limit loop.', 1.4)


# ---- F. SERVER INTERFACE ----------------------------------------------------
rect(236, 20, 328, 70)
text(238, 21, 'F. SERVER INTERFACE : main 12 V load switch (PS_ON) + connectors', 2.2, True)
place('Transistor_FET:AON6411', 'Q80', 'AON6411 P-FET 30V', 'Package_DFN_QFN:AO_DFN-8-1EP_5.55x5.2mm_P1.27mm_EP4.12x4.6mm',
      256*G, 40*G, {'S': 'VOUT_L', 'D': 'V12_MAIN', 'G': 'GSW'}, ref_off=(5, -6))
R('R80', '470k 1%', 244, 33, 'VOUT_L', 'GSW')
C('C80', '100nF 50V', 249, 33, 'GSW', 'V12_MAIN')
R('R81', '47k 1%', 266, 33, 'QBD', 'GSW')
place('Transistor_FET:BSS138', 'Q81', 'BSS138', 'Package_TO_SOT_SMD:SOT-23', 274*G, 40*G,
      {'G': 'ON', 'D': 'QBD', 'S': 'GND'}, ref_off=(5, -2))
C('C81', '22uF 25V X7R', 286, 36, 'V12_MAIN', 'GND', fp='Capacitor_SMD:C_1210_3225Metric')
C('C82', '22uF 25V X7R', 291, 36, 'V12_MAIN', 'GND', fp='Capacitor_SMD:C_1210_3225Metric')
place('Connector_Generic:Conn_02x02_Odd_Even', 'J5', 'CPU 4-pin (ATX12V)', 'Connector_Molex:Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical',
      310*G, 36*G, {'1': 'GND', '2': 'GND', '3': 'V12_MAIN', '4': 'V12_MAIN'}, ref_off=(-8, -6))
place('Connector_Generic:Conn_02x04_Odd_Even', 'J4', 'MB 8-pin (Mini-Fit Jr)', 'Connector_Molex:Molex_Mini-Fit_Jr_5566-08A_2x04_P4.20mm_Vertical',
      310*G, 52*G, {'1': 'V12SB', '2': 'GND', '3': 'GND', '4': 'PWR_OK', '5': 'PS_ON', '6': 'GND', '7': 'V12_MAIN', '8': 'V12_MAIN'}, ref_off=(-8, -9))
text(238, 55, 'Load switch: PS_ON low (MB pulls to GND) -> Q82 off -> ON=5V -> Q81 pulls Q80 gate low -> main 12 V on.  Miller cap C80 (100nF gate-drain) + R81 give a ~6 ms ramp (inrush ~3.8 A into 2 mF);\n'
              'tune for the real load capacitance.  Turn-off is slow (~50 ms, R80) but PWR_OK drops first.  Q80 30 V rating is fine: bus is clamped to ~14.7 V by the output crowbar.\n'
              'J5 (ATX12V 4-pin): pins 1,2 GND / 3,4 +12 V.  J4 (MB, GPU-style housing): 1 12VSB, 2 GND, 3 GND, 4 PWR_OK(5V), 5 PS_ON, 6 GND, 7-8 +12V.  WARNING: looks like a PCIe 8-pin - label it, never plug a GPU in.', 1.4)
flag('V12_MAIN', 300*G, 28*G)

# ---- G. ALWAYS-ON 12VSB + 5 V LOGIC ------------------------------------------
rect(236, 74, 328, 140)
text(238, 75, 'G. 12VSB (always on), 5 V logic rail, PS_ON / PWR_OK logic', 2.2, True)
place('Device:Fuse', 'F2', '0451003.MRL 3A 65V', 'dcups:Fuse_2410_Littelfuse0451', *pv(244, 85), {'1': 'VOUT_L', '2': 'V12SB'})
C('C83', '100nF 50V', 249, 85, 'V12SB', 'GND')
place('Regulator_Linear:AP2204K-5.0', 'U82', 'AP2204K-5.0', 'Package_TO_SOT_SMD:SOT-23-5', 262*G, 86*G,
      {'1': 'V12SB', '3': 'V12SB', '2': 'GND', '5': 'V5SB', '4': None}, ref_off=(-6, -8))
C('C84', '1uF 16V X7R', 272, 85, 'V5SB', 'GND')
flag('V12SB', 282*G, 80*G)
# PS_ON input conditioning + load-switch enable
R('R82', '10k 1%', 244, 100, 'V5SB', 'PS_ON'); R('R83', '10k 1%', 249, 100, 'PS_ON', 'NB')
place('Transistor_BJT:MMBT3904', 'Q82', 'MMBT3904', 'Package_TO_SOT_SMD:SOT-23', 262*G, 104*G, {'B': 'NB', 'E': 'GND', 'C': 'ON'}, ref_off=(5, -2))
R('R84', '10k 1%', 270, 100, 'V5SB', 'ON')
# PWR_OK: ON delayed ~130 ms, ANDed with LM5175 PGOOD
R('R85', '330k 1%', 244, 116, 'ON', 'ON_DLY'); C('C85', '1uF 16V X7R', 249, 116, 'ON_DLY', 'GND')
place('Device:D', 'D80', '1N4148W', 'Diode_SMD:D_SOD-123', *pv(254, 116), {'1': 'ON', '2': 'ON_DLY'}, rot=0)
place('74xGxx:74LVC1G17', 'U80', '74LVC1G17', 'Package_TO_SOT_SMD:SOT-23-5', 270*G, 120*G,
      {'2': 'ON_DLY', '4': 'ON_S', '5': 'V5SB', '3': 'GND', '1': None}, ref_off=(5, -6))
place('74xGxx:74LVC1G08', 'U81', '74LVC1G08', 'Package_TO_SOT_SMD:SOT-23-5', 292*G, 120*G,
      {'1': 'ON_S', '2': 'PGOOD', '4': 'PWR_OK_I', '5': 'V5SB', '3': 'GND'}, ref_off=(5, -6))
C('C86', '100nF 50V', 276, 128, 'V5SB', 'GND'); C('C87', '100nF 50V', 281, 128, 'V5SB', 'GND')
R('R86', '100R 1%', 300, 108, 'PWR_OK_I', 'PWR_OK'); R('R88', '100k 1%', 305, 108, 'PWR_OK', 'GND')
text(238, 133, 'PWR_OK = (PS_ON asserted for ~170-300 ms, R85*C85 / Schmitt threshold) AND LM5175 PGOOD, 5 V push-pull.\n'
               'ON_DLY discharges instantly through D80 when PS_ON is released.  12VSB comes straight from the always-running bus through F2 (no active limiter).', 1.4)


# ---- crowbar trip -> converter shutdown (EN pull-down) so a healthy converter cannot feed a latched SCR forever
place('Device:D', 'D81', '1N4148W', 'Diode_SMD:D_SOD-123', *pv(60, 118), {'1': 'NB2', '2': 'CC20'}, rot=0)
place('Device:D', 'D82', '1N4148W', 'Diode_SMD:D_SOD-123', *pv(60, 123), {'1': 'NB2', '2': 'CC30'}, rot=0)
R('R89', '10k 1%', 68, 120, 'NB2', 'NB3'); R('R90', '100k 1%', 72, 120, 'NB2', 'GND')
place('Transistor_BJT:MMBT3904', 'Q83', 'MMBT3904', 'Package_TO_SOT_SMD:SOT-23', 80*G, 122*G, {'B': 'NB3', 'E': 'GND', 'C': 'EN'}, ref_off=(5, -2))
text(58, 112, 'Crowbar trip -> EN pulled low (Q83): converter stops, SCR unlatches; shorted FET -> F1 opens.', 1.4)


for _k in range(4):
    place('Mechanical:MountingHole', 'H%d' % (_k + 1), 'MountingHole', 'MountingHole:MountingHole_3.2mm_M3', (296 + 6*_k)*G, 8*G, {})

# ---- title block / notes ---------------------------------------------------

# =========================================================================
# WRITE
# =========================================================================
def build():
    libs = '\n'.join(sx.dump(v, 2) for v in LIBCACHE.values())
    tb = ('(title_block (title "Server power board 12-40V to 12V 180W") (date "2026-11-29") (rev "C") '
          '(company "") (comment 1 "LM5175 buck-boost, PS_ON load switch, 12VSB, PWR_OK, dual crowbar, rev C (JLCPCB-stock BOM)") '
          '(comment 2 "Prototype - verify with WEBENCH / bench loop measurement before release"))')
    out = f'''(kicad_sch
	(version 20250114)
	(generator "eeschema")
	(generator_version "9.0")
	(uuid "{ROOT}")
	(paper "A1")
	{tb}
	(lib_symbols
{libs}
	)
{chr(10).join(items)}
	(sheet_instances (path "/" (page "1")))
	(embedded_fonts no)
)
'''
    open(os.path.join(OUT, 'dc-ups.kicad_sch'), 'w').write(out)

# make sure library symbols referenced by power helper exist before build
for n in ('power:GND', 'power:GNDA', 'power:PWR_FLAG'): lib_symbol(n)
build()
lib = ('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n'
       + lm5175_text().strip() + ')\n')
open(os.path.join(OUT, 'dcups.kicad_sym'), 'w').write(lib)
open(os.path.join(OUT, 'sym-lib-table'), 'w').write('(sym_lib_table\n  (version 7)\n  (lib (name "dcups")(type "KiCad")(uri "${KIPRJMOD}/dcups.kicad_sym")(options "")(descr "Project symbols (LM5175)"))\n)\n')
open(os.path.join(OUT, 'dc-ups.kicad_pro'), 'w').write('{\n  "meta": {"filename": "dc-ups.kicad_pro", "version": 3},\n  "schematic": {"drawing": {"default_text_size": 50.0}}\n}\n')
print('parts:', len(REFS))
