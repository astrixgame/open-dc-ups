"""Rev F (20-60 V in, LM5148 sync buck + LM5069 hot-swap) hand calculations.  Sources: LM5148 SNVSC01, LM5069 SNVS452G,
BSC070N10LS5 datasheet, CSD19532Q5B datasheet (SOA Fig. 10)."""
import math
Vo = 12.0; Io = (180 + 16) / Vo; F = 200e3; L = 6.8e-6; RS = 2e-3; ETA = 0.95
print("Io %.1f A (180 W main + 16 W 12VSB)" % Io)
print("RT = %.0f k for 200 kHz (Eq.4)" % ((1e6 / 200 - 53) / 45))
print("min on-time check: D_min = %.2f > %.3f" % (Vo / 60, 50e-9 * F))
print("slope comp: L_ideal = Vout*RS(mR)/(24*Fsw(MHz)) = %.1f uH (6.8 uH used)" % (Vo * RS * 1e3 / (24 * F / 1e6)))
for Vin in (20, 24, 32, 48, 60):
    D = Vo / Vin; dI = Vo * (1 - D) / (L * F)
    Iin = Io * Vo / Vin / ETA; Icin = Io * math.sqrt(D * (1 - D))
    print("Vin %2d: D %.2f  dIL %.1f A  Ipk %.1f A  Iin %.1f A  Icin_rms %.1f A" % (Vin, D, dI, Io + dI / 2, Iin, Icin))
for v in (49e-3, 60e-3, 73e-3): print("peak current limit %.1f A -> Iout limit %.1f A (60 V ripple)" % (v / RS, v / RS - 7.1 / 2))
# losses at 32 V and 60 V, 16.3 A
Rhs = 8.5e-3 * 1.4; Rls = 8.5e-3 * 1.4 / 2; tsw = 12e-9; Qg = 16e-9
for Vin in (24, 32, 60):
    D = Vo / Vin
    hs = D * Io**2 * Rhs + 0.5 * Vin * Io * 2 * tsw * F; ls = (1 - D) * Io**2 * Rls + Io * 0.8 * 2 * 20e-9 * F
    vcc = Vin * (3 * Qg * F + 1.5e-3)
    print("Vin %2d: HS %.2f W, LS pair %.2f W, VCC LDO %.2f W, L1 DCR %.2f W, R42 %.2f W" % (Vin, hs, ls, vcc, Io**2 * 7.5e-3, Io**2 * RS))
# compensation (Eq.43/44), Cout ~700 uF
fc = 10e3; Co = 700e-6; gm = 1200e-6; Gcs = 10; Vref = 0.8
Rc = 2 * math.pi * fc * (Vo / Vref) * (RS * Gcs / gm) * Co; Cc = 10 / (2 * math.pi * fc * 11e3)
print("Rcomp %.1f k (11k used), Ccomp %.1f nF (15 nF used), load pole %.0f Hz" % (Rc / 1e3, Cc * 1e9, 1 / (2 * math.pi * Vo / Io * Co)))
# EN UVLO
R1, R2 = 100e3, 6.65e3
print("EN on %.2f V, off %.2f V" % (1.0 * (R1 + R2) / R2, 1.0 * (R1 + R2) / R2 - 10e-6 * R1))
# hot swap
RSN = 2.5e-3; VMAX = 63.0
print("hot-swap ILIM %.1f/%.1f/%.1f A, breaker %.0f-%.0f A" % (48.5e-3 / RSN, 55e-3 / RSN, 61.5e-3 / RSN, 80e-3 / RSN, 130e-3 / RSN))
P = 31.6e3 / (1.3e5 * RSN) + 1.18e-3 * VMAX / RSN; print("PLIM %.0f W at %.0f V (min allowed %.0f W)" % (P, VMAX, 5e-3 * VMAX / RSN))
Cin = 2 * 68e-6 + 6 * 2.2e-6; dvdt = 16e-6 / 10e-9
print("dv/dt start: %.1f V/ms, inrush %.2f A into %.0f uF, ramp to 60 V %.0f ms, peak FET power %.0f W (< PLIM)" % (dvdt / 1e3, Cin * dvdt, Cin * 1e6, 60 / dvdt * 1e3, 60 * Cin * dvdt))
CT = 47e-9
print("TIMER 47 nF: insertion %.0f ms, fault %.1f typ / %.1f min / %.1f max ms" % (CT * 4 / 5.5e-6 * 1e3, CT * 4 / 85e-6 * 1e3, CT * .9 * 3.76 / 120e-6 * 1e3, CT * 1.1 * 4.16 / 51e-6 * 1e3))
Ihs = P * 1.24 / VMAX; print("hot short: %.1f A at %.0f V for <= %.1f ms vs CSD19532Q5B SOA ~6.9 A x0.72 = 5.0 A (need 1.3x = %.1f A)" % (Ihs, VMAX, CT * 1.1 * 4.16 / 51e-6 * 1e3, 1.3 * Ihs))
R1, R2, R3, R4 = 47.5e3, 10.7e3, 47.5e3, 1.96e3
print("hot-swap UVLO on %.1f / off %.1f V; OVLO %.1f V (%.1f-%.1f), on again %.1f V" % (2.5 + R1 * (2.5 / R2 + 21e-6), 2.5 * (R1 + R2) / R2, 2.5 * (R3 + R4) / R4, 2.4 * (R3 + R4) / R4, 2.6 * (R3 + R4) / R4, 2.5 * (R3 + R4) / R4 - R3 * 21e-6))
print("input crowbar %.1f V (R21 267k); TVS SMCJ60A V(BR) 66.7-73.7 V, Vc 96.8 V < LM5069/Q5 100 V" % (2.495 * (1 + 267 / 10)))
print("R20 15k dissipation at 69 V: %.2f W" % ((69 - 12)**2 / 15e3))
for Vin, I in ((20, 10.3), (32, 6.5), (60, 3.4)):
    print("Vin %2d V: Q5 %.2f W, R96 %.2f W" % (Vin, I**2 * 4.9e-3 * 1.5, I**2 * RSN))
