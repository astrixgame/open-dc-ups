"""Rev F efficiency model (hand loss budget) - current design vs a high-efficiency variant.
Typical values (25 C datasheet Rds x ~1.35 for hot); switching from Vin*I*(tr+tf)/2*fsw with ~8 ns edges (5 V LM5148 drive,
BSC070N10LS5 Qgd small), body-diode Qrr ~40 nC, 2x20 ns dead time.  +-1 % absolute accuracy at best - measure on the bench."""
import math
VO = 12.0
def losses(Pmain, Vin, v):
    Isb = 16 / VO * (Pmain / 180) ** 0  # 12VSB: assume 1.3 A load only at the 196 W point, else 0.5 A typical
    Isb = 1.33 if Pmain >= 180 else 0.5
    Imain = Pmain / VO; Io = Imain + Isb; Pout = Io * VO
    f = v['fsw']; D = VO / Vin; dI = VO * (1 - D) / (v['L'] * f); Irms2 = Io**2 + dI**2 / 12
    hot = 1.35
    p = {}
    p['HS cond'] = D * Irms2 * 7.7e-3 * hot
    p['HS switch+Coss'] = 0.5 * Vin * Io * 16e-9 * f + 0.5 * 400e-12 * Vin**2 * f
    p['LS cond'] = (1 - D) * Irms2 * 7.7e-3 * hot / v['nLS']
    p['Qrr+deadtime'] = 40e-9 * Vin * f * v['nLS'] / 2 + 2 * 20e-9 * 0.8 * Io * f
    p['gate drive'] = (18e-9 * (1 + v['nLS']) * f) * (v['vcc_from']) + 1.5e-3 * Vin
    p['L1 DCR'] = Irms2 * v['dcr'] * 1.25
    p['L1 core'] = v['core'] * (dI / 5.5) ** 2 * (f / 200e3) ** 0.3
    p['current shunt R42'] = Irms2 * v['rsh']
    Iin = (Pout + sum(p.values())) / Vin
    p['input path (F1, R96, Q5, XT60, Cu)'] = Iin**2 * (1.32e-3 + 2.5e-3 + 4.0e-3 * 1.3 + 1.0e-3 + 1.0e-3)
    p['input caps ESR'] = (Io * math.sqrt(D * (1 - D)))**2 * 1.5e-3
    p['load switch Q80'] = Imain**2 * 2.0e-3 * 1.3 / v['nQ80']
    p['output path (Mini-Fit, Cu)'] = Imain**2 * 1.5e-3
    p['housekeeping (LM5069, dividers, 5 V logic)'] = 1.3e-3 * Vin + (Vin - 12) / 15e3 * Vin + 0.06
    Pl = sum(p.values())
    return Pout, Pl, p
CUR = dict(name='rev F (200 kHz, CYA1265 7.5 mR, VIN LDO, 1x Q80)', fsw=200e3, L=6.8e-6, dcr=7.5e-3, core=0.4, rsh=2e-3, nLS=2, nQ80=1, vcc_from=None)
HI = dict(name='rev G high efficiency (150 kHz, MTP2915 2 mR, VCCX from 5 V, 2x Q80, R42 2 mR kept)', fsw=150e3, L=6.8e-6, dcr=2.0e-3, core=0.35, rsh=2e-3, nLS=2, nQ80=2, vcc_from=12.0)
def run(v):
    print('\n== %s ==' % v['name'])
    print('  load      ' + ''.join('   %2d V  ' % V for V in (24, 32, 48, 60)))
    for P in (40, 80, 140, 180):
        row = []
        for V in (24, 32, 48, 60):
            vv = dict(v); vv['vcc_from'] = V if v['vcc_from'] is None else v['vcc_from']
            Po, Pl, _ = losses(P, V, vv); row.append('%5.1f %%  ' % (100 * Po / (Po + Pl)))
        print('  %3d W   ' % P + ''.join(row))
    vv = dict(v); vv['vcc_from'] = 32 if v['vcc_from'] is None else v['vcc_from']
    Po, Pl, p = losses(180, 32, vv)
    print('  loss breakdown at 180 W + 16 W SB, 32 V in (total %.2f W):' % Pl)
    for k, x in sorted(p.items(), key=lambda z: -z[1]): print('     %-42s %5.2f W' % (k, x))
    return v
for v in (CUR, HI): run(v)
