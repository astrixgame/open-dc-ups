"""Rev E hot-plug stage (LM5069-2, SNVS452G sec. 9.2) - hand calculations."""
RS = 2e-3; VMAX = 42.0; C = 230e-6          # VIN-side capacitance: 2x100 uF polymer + 6x4.7 uF (derated) + misc
ILIM = [48.5e-3 / RS, 55e-3 / RS, 61.5e-3 / RS]; ICB = [80e-3 / RS, 105e-3 / RS, 130e-3 / RS]
print("current limit %.1f / %.1f / %.1f A, circuit breaker %.0f-%.0f A" % (*ILIM, ICB[0], ICB[2]))
PLIM_MIN = 5e-3 * VMAX / RS; RPWR = 1.30e5 * RS * (PLIM_MIN - 1.18e-3 * VMAX / RS)
print("PLIM min %.0f W -> RPWR %.1f k (use 21.0k)" % (PLIM_MIN, RPWR / 1e3))
R = 21.0e3; P = R / (1.3e5 * RS) + 1.18e-3 * VMAX / RS
tstart = C / 2 * (VMAX**2 / P + P / ILIM[1]**2)
print("PLIM %.0f W at 42 V; start time %.2f ms (%.2f ms at PLIM -24%%)" % (P, tstart * 1e3, C / 2 * (VMAX**2 / (P * .76)) * 1e3))
CT = 100e-9
print("TIMER 100 nF: insertion %.0f ms, fault time %.1f typ / %.1f min / %.1f max ms"
      % (CT * 4 / 5.5e-6 * 1e3, CT * 4 / 85e-6 * 1e3, CT * .9 * 3.76 / 120e-6 * 1e3, CT * 1.1 * 4.16 / 51e-6 * 1e3))
Ihs = P * 1.24 / VMAX
print("hot-short stress: %.1f A at 42 V for <= %.1f ms; CSD19532Q5B SOA ~7.7 A (9 ms) x0.72 derate = 5.5 A > 1.3x%.1f A" % (Ihs, CT * 1.1 * 4.16 / 51e-6 * 1e3, Ihs))
R1, R2, R3, R4 = 47.5e3, 16.9e3, 47.5e3, 2.94e3
print("UVLO on %.2f V / off %.2f V; OVLO off %.2f V (%.1f-%.1f) / on %.2f V"
      % (2.5 + R1 * (2.5 / R2 + 21e-6), 2.5 * (R1 + R2) / R2, 2.5 * (R3 + R4) / R4, 2.4 * (R3 + R4) / R4, 2.6 * (R3 + R4) / R4,
         2.5 * (R3 + R4) / R4 - R3 * 21e-6))
print("input crowbar (R21 178k) %.1f V > OVLO max" % (2.495 * (1 + 178 / 10)))
for Vin, I in ((12, 17.6), (24, 8.8), (32, 6.6)):
    print("Vin %2d V, %.1f A: Q5 %.2f W (4.9 mR x1.5 hot), R96 %.2f W" % (Vin, I, I**2 * 4.9e-3 * 1.5, I**2 * RS))
