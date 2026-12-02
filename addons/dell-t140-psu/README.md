<div align="center">

# 🖥️ Dell T140 PSU Add-on

**Replaces the PowerEdge T140's PSU with a hot-pluggable DC-DC converter that runs straight off the [OpenDC-UPS](../../README.md) bus: 20–60 V in, 12 V / 180 W continuous out, with ATX-style PS_ON, PWR_OK and 12VSB.**

[![Rev](https://img.shields.io/badge/rev-H-blue)](DESIGN_LOG.md)
[![Efficiency](https://img.shields.io/badge/efficiency-~97%25-2ea44f)](#4-key-calculations)
[![Input](https://img.shields.io/badge/input-20--60%20V%20DC-orange)](#1-specification)
[![Power](https://img.shields.io/badge/output-12%20V%20%2F%20180%20W%20continuous-2ea44f)](#1-specification)
[![Hot-plug](https://img.shields.io/badge/hot--plug-LM5069-success)](#3-how-it-works-schematic-blocks)
[![Controller](https://img.shields.io/badge/buck-TI%20LM5148-CC0000)](https://www.ti.com/product/LM5148)
[![KiCad](https://img.shields.io/badge/KiCad-9.0-314CB0?logo=kicad&logoColor=white)](https://www.kicad.org/)
[![JLCPCB](https://img.shields.io/badge/BOM-100%25%20JLCPCB%20stock-orange)](bom.csv)
[![License](https://img.shields.io/badge/license-CERN--OHL--S--2.0-blue)](../../LICENSE)

</div>

---

## ✨ Highlights

- **⚡ 20–60 V input.** It runs from a 24 V lead-acid bank (down to about 15 V when empty, thanks to the 16 V UVLO), a 32 V PSU, or a future 48 V bus.
- **🔽 High-efficiency synchronous buck.** A TI LM5148 (80 V) drives three 100 V logic-level FETs at 150 kHz into a 2 mΩ flat-wire inductor. That gives **about 97 % efficiency: 97.3 % at the 140 W 24/7 load on 32 V,** and 97.0 % at the full 196 W.
- **💪 180 W continuous.** Rated 180 W on the main rail plus 16 W on 12VSB (16.3 A), comfortably above the server's 140 W 24/7 load.
- **🔌 Hot-pluggable into the always-live bus.** A TI LM5069 hot-swap controller with a 100 V FET waits 34 ms, then ramps the input capacitors at a gentle 1.6 V/ms: about 0.24 A of inrush and no spark. It limits current to 22 A and **disconnects above 63 V**.
- **🔌 Fits the server as is.** The CPU 4-pin and motherboard 8-pin connectors (Mini-Fit Jr) carry PS_ON, PWR_OK (170–300 ms delay) and an always-on 12VSB, with a soft-started main rail.
- **🛡️ Layered protection.**
  - Input: a 30 A fuse, a TVS at the connector, hot-swap OVLO, and an SCR crowbar at 69 V as a backup if the hot-swap FET fails shorted.
  - Output: an SCR crowbar at 14.7 V with a **latching shutdown**.
  - Converter: a cycle-by-cycle current limit with hiccup, and an input UVLO.
- **🏭 Ready for JLCPCB.** All 62 part numbers are in stock, and the BOM, custom footprints and dimensioned 3D models are included.
- **🔩 Mechanical included.** A sheet-metal ATX PSU back plate (STEP + DXF) is ready to upload to JLCCNC.
- **📐 Calculations shown.** Every design number is in `scripts/calc_revf.py`, and every decision is in [`DESIGN_LOG.md`](DESIGN_LOG.md).

```
OpenDC-UPS bus ─► Mini-Fit 2x3 ─► F1 30 A ─► TVS ─► LM5069 hot-swap ─► crowbar ─► LM5148 buck ─► 12 V ─┬─► P-FET (PS_ON) ─► CPU 4-pin + MB 8-pin
   20-60 V                                  (OVLO 63 V)          (69 V)    (150 kHz)              ├─► F2 ─► 12VSB (always on) ─► 5 V logic
                                                                                                  └─► crowbar 14.7 V + latch
```

---

## 1. Specification

| Item | Value |
|---|---|
| Input | 20–60 V DC on a Molex Mini-Fit Jr 2 × 3 header (39-28-1063): pins 1–3 +VIN, pins 4–6 GND, 3 × 9 A. Normal use: 32 V PSU or 24–28 V lead-acid. Hot-pluggable. |
| Input UVLO | Converter EN starts at 16.0 V and stops at 15.0 V (R60 100k / R61 6.65k). The hot-swap enables at 14.6 V and disables at 13.6 V. |
| Input overvoltage | Hot-swap OVLO disconnects at 63.1 V (60.6–65.6 V) and reconnects at 62.1 V. The backup crowbar at 69.1 V (R21 267k) opens F1 only if Q5 has failed shorted. |
| Hot-plug | 34 ms insertion delay, then dv/dt-controlled ramp (C91 10 nF, about 1.6 V/ms, about 0.24 A inrush). Current limit 19.4–24.6 A, circuit breaker 32–52 A, auto-retry. |
| Output | 12.0 V, the LM5148 fixed 12 V setting (R105 49.9k from FB to VDDA) |
| Rating | **180 W continuous on the main rail (15 A) + 16 W on 12VSB (1.3 A) = 196 W / 16.3 A.** The server's sustained load is 140 W 24/7. |
| Output current limit | Cycle-by-cycle peak limit 24.5 / 30 / 36.5 A (R42 2 mΩ, 49/60/73 mV), which is ≥ 20.9 A of output. Hiccup after 512 cycles. |
| Output overvoltage | Crowbar trips at 14.7 V and **latches the converter off** until input power is removed |
| Main rail switching | PS_ON low turns on the P-FET load switch: about 10 ms soft ramp, about 2.4 A inrush into 2 mF |
| PWR_OK | 5 V push-pull. Goes high 170–300 ms after PS_ON, ANDed with the LM5148 PG. Drops immediately when PS_ON is released. |
| 12VSB | Always on, from the bus through F2 (3 A). 5 V housekeeping rail from an AP2204K-5.0. |
| Switching | LM5148 synchronous buck at 150 kHz, peak current mode, PFM at light load, DRSS spread spectrum |
| Efficiency (estimated) | 97.3 % at 140 W / 32 V, 97.0 % at 196 W; see section 4 |
| Board | 2 layers, new layout in progress (the previous placement was 87.5 × 48.5 mm) |

Input current at 196 W out (η ≈ 0.97):

| Input | 20 V | 24 V | 32 V | 48 V | 60 V |
|---|---|---|---|---|---|
| Current | 10.1 A | 8.4 A | 6.3 A | 4.2 A | 3.4 A |

---

## 2. Connectors and pinouts

**J1 — input, Mini-Fit Jr 2 × 3 (39-28-1063, ATX-style).** It has 6 pins, so it can't be confused with the 4-pin CPU or 8-pin motherboard outputs.

| Pin | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Signal | +VIN | +VIN | +VIN | GND | GND | GND |

**J6 — rear-panel LED, 2-pin 2.54 mm pin header** (classic male pins, for a standard 2-pin Dupont LED lead). Pin 1 = LED anode (+), pin 2 = cathode (−). It is lit while the 12 V converter is in regulation, at about 6.7 mA from 12VSB through R109 1.5k. Use a plain LED with no built-in resistor.

**On-board LEDs (0603):** D3 **red FAULT** is lit while a crowbar has fired and the latch holds the converter off. D4 **green MAIN ON** is lit while the switched 12 V rail (PS_ON) is on.

**J5 — CPU 4-pin, ATX12V (Mini-Fit Jr 2×2, 39-28-1043).**

| Pin | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Signal | GND | GND | +12 V (switched) | +12 V (switched) |

**J4 — motherboard 8-pin (Mini-Fit Jr 2×4, 39-28-1083, "GPU-like" housing),** checked against the server's pinout sheet:

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Signal | 12VSB | GND | GND | PWR_OK | +12 V | +12 V | GND | PS_ON |

> **Warning:** J4 is **not** a PCIe pinout. Never plug a GPU or a PSU PCIe cable into it. Use a 1:1 cable, where pin n goes to pin n, and label the connector on the board.

---

## 3. How it works (schematic blocks)

**A. Input and hot-plug**
- **Path:** J1 → F1 (Littelfuse 0456030.ER, 30 A, 500 A @ 72 VDC) → **VIN_F** → R96 2.5 mΩ → Q5 (CSD19532Q5B, 100 V, 4 mΩ) → **VIN**.
- **Connector side (VIN_F):** D1 (SMCJ60A, breakdown 66.7–73.7 V, clamp 96.8 V) and C90 absorb the spike when Q5 interrupts current. The LM5069 and Q5 are 100 V parts.
- **U2 (LM5069MM-2) settings:**
  - UVLO: R97/R98, 14.6 / 13.6 V.
  - OVLO: R99/R100, 63.1 / 62.1 V.
  - Power limit: R101 31.6k, 127 W.
  - TIMER: C89 47 nF.
  - Gate: R102 10 Ω.
  - dv/dt network: R103 1k + C91 10 nF from GATE to GND, which sets the 1.6 V/ms start ramp.
- **PGD drives the LM5148 EN node,** so the converter only starts once Q5 is fully on. It is also held off during OVLO or a fault.
- **D2 (SS310B)** keeps VIN from swinging below ground when Q5 turns off.
- **Bulk on VIN:** 6 × 4.7 µF/100 V X7R plus C7/C8, two 68 µF/100 V **polymer** caps (jieerrui MA100V68M10X13, 40 mΩ, 3.1 A each). The input ripple current is up to about 8 A RMS.

**B. Input crowbar (backup)**
- R21/R22 → TL431 (U20) → PNP Q20 → SCR Q21 (TYN1225, TO-220) shorts VIN and blows F1.
- It trips at **69.1 V**, above the OVLO maximum, so it only acts if Q5 has failed shorted.
- The TL431 runs from VREG_IN, a 12 V rail made by R20 15k + D20. R20 dissipates under 0.25 W at 69 V.

**C. Output crowbar**
- R31/R32 → TL431 (U30) → Q30 → SCR Q31 on VOUT, tripping at 14.7 V.
- Either crowbar pulls EN low through D81/D82 → NB2 → Q83.

**D. Crowbar latch**
- Q84/Q85 with R91–R95 and C88, powered from VREG_IN.
- Once NB2 goes high it stays high, so Q83 keeps EN low until input power is removed.

**E. Buck converter (LM5148, U1)**
- **Power stage:** Q1 (high side) and Q2 + Q6 in parallel (low side), all BSC070N10LS5 (100 V, 8.5 mΩ at 4.5 V, 16 nC). They are driven directly from HO/LO with no series resistors, which would eat the adaptive dead time.
- **Inductor and sense:** L1 COILMX MTP2915-6R8MC (6.8 µH, 2.0 mΩ max, 30 A continuous, 40 A sat, 28 × 27 × 16 mm flat-wire). R42 2 mΩ in series at the output (CS_P → VOUT), Kelvin-sensed by ISNS+/VOUT.
- **Pin settings:**
  - RT: R63 147k, 150 kHz.
  - CNFG: R104 41.2k, primary with DRSS on.
  - PFM/SYNC: tied to VDDA, so diode emulation at light load. That matters because 12VSB is always on.
  - FB: R105 49.9k to VDDA, fixed 12 V.
  - Compensation: R64 11k / C63 15 nF / C64 100 pF, fc ≈ 10 kHz.
- **Supplies:**
  - VCC (C68 2.2 µF) is fed through VCCX from the 5 V rail V5SB (C94 2.2 µF, about 11 mA). The VIN regulator stays off, saving 0.2–0.5 W. V5SB always collapses before VIN, as the datasheet requires.
  - VDDA C92 100 nF, VIN bypass C93 100 nF/100 V, CBOOT C70 100 nF.
- **Grounds:** AGND = GNDA, joined to GND at one point through net tie NT1. The exposed pad and NC pins go to GND.

**K. Status LEDs**
- J6 rear LED: V12SB → R109 1.5k → J6 → Q88 BSS138 (gate = PGOOD) → GND.
- D3 red FAULT: VIN → R106 15k (1210) → D3 → Q87 MMBT5551 → GND, with the base driven by the latch output LTC through R107 47k. It is powered from VIN because 12VSB is dead while latched; 1.2–3.9 mA over 20–60 V.
- D4 green MAIN ON: V12_MAIN → R108 4.7k → D4 → GND, about 2 mA.

**F. Server interface**

*12 V switch*
- PS_ON is pulled up to 5 V (R82) and inverted by Q82 to make ON.
- ON drives BSS138 Q81, which pulls the gates of P-FETs **Q80 + Q86** (AON6411, in parallel for half the loss) down through R81.
- Q80 is a 20 V part with a ±12 V gate limit, so R80 150k / R81 75k sets the gate at 8 V (9.8 V at the crowbar trip).
- C80 (100 nF gate-drain) sets the slew rate.

*PWR_OK*
- ON passes through R85 330k × C85 1 µF to a 74LVC1G17 Schmitt trigger.
- That output is ANDed (74LVC1G08) with PGOOD (LM5148 PG, R72 pull-up), then goes through 100 Ω with a 100k pull-down.
- D80 discharges the delay capacitor instantly when PS_ON is released.

*Standby*
- 12VSB comes from VOUT through F2, downstream of the output crowbar.
- V5SB comes from an AP2204K-5.0.

---

## 4. Key calculations

Script: `scripts/calc_revf.py`.

| Check | Result |
|---|---|
| Duty / min on-time | D = 0.20–0.60. 50 ns × 150 kHz = 0.0075, OK. |
| Slope compensation | L_ideal = Vout × RS / (24 × fsw) = 6.7 µH; 6.8 µH is used. |
| Inductor ripple | 4.7 A at 20 V, 7.4 A at 32 V, 9.4 A at 60 V. Peak about 21 A < Isat 40 A. |
| Inductor heating | About 0.7 W in the winding at 196 W, far below its 30 A (ΔT 40 °C) rating: about 15 °C rise at 16 A, per the datasheet curve |
| Peak current limit | 24.5 / 30 / 36.5 A (R42 shunt kept; an inductor-DCR limit would spread over about 19–50 A), giving an output limit ≥ 19.8 A, above the 16.3 A load. Below Isat. |
| Compensation (datasheet eq. 43/44) | R_COMP 11.0 k, C_COMP 14.5 nF (fc 10 kHz, Cout ≈ 700 µF). Load pole 309 Hz. |
| Losses at 196 W, 32 V | 6.1 W total. Biggest: high-side FET 1.7 W, low-side pair 0.9 W, L1 1.25 W (winding + core), R42 0.54 W, input path 0.43 W, Q80 + Q86 0.29 W. About 97 %. |
| Efficiency (`scripts/calc_efficiency.py`) | 40 W: 97.5 / 96.8 / 95.6 / 94.8 %; 140 W: 97.4 / 97.3 / 97.0 / 96.7 %; 180 W: 97.0 / 97.0 / 96.8 / 96.6 % (at 24 / 32 / 48 / 60 V). Rev F was about 1 point lower (96.3 % at 140 W / 32 V). |
| Input ripple | Up to 8.2 A RMS at 24 V. Ceramics plus 2 × 3.1 A polymer caps. |
| Hot-swap start | dv/dt 1.6 V/ms: 0.24 A into 149 µF, FET peak 14 W (< 127 W power limit, so the timer doesn't run). 38 ms to 60 V. |
| Hot short | 2.5 A at 63 V for ≤ 4.2 ms, against about 5 A of derated CSD19532Q5B SOA (needs 3.2 A) |
| Overvoltage chain | OVLO 63.1 V (max 65.6) < TVS breakdown 66.7 V < crowbar 69.1 V < polymer 100 V / FETs 100 V / LM5148 85 V |
| PWR_OK delay | 170–300 ms (ATX window 100–500 ms) |

---

## 5. Bill of materials and manufacturing (JLCPCB)

- **BOM:** `bom.csv`, exported from the schematic: 64 lines, 125 parts. Every LCSC number was checked as in stock on 2026-12-02 using JLCPCB's own parts API (`../../tools/jlc2.py`).
- **Extended parts:** 45 part types are "extended", and each adds JLCPCB's per-type assembly fee.
- **Through-hole parts:** Mini-Fit Jr J1/J4/J5, pin header J6, and TYN1225 SCRs Q21/Q31 (TO-220, tab = anode = VIN/VOUT, so insulate it from a grounded chassis). These need JLCPCB's THT service or hand soldering.
- **Copper weight:** order 2 oz. Up to 16 A flows through the power stage, and Littelfuse asks for ≥ 100 µm copper at F1's rating.
- **Placement file:** export the CPL from KiCad after routing, then check rotations in JLCPCB's preview, especially the VQFN, TDSON-8, SOT-23, electrolytics and TO-220s.

Key parts:

| Part | LCSC |
|---|---|
| LM5148RGYR (buck controller) | C7470701 |
| BSC070N10LS5 (Q1, Q2, Q6) | C3278731 |
| LM5069MM-2 (hot-swap) | C111822 |
| CSD19532Q5B (Q5) | C473333 |
| MTP2915-6R8MC (L1) | C881788 |
| MA100V68M10X13 (C7, C8) | C55109800 |
| SMCJ60A (D1) | C438118 |
| 0456030.ER (F1) / 0451003.MRL (F2) | C187558 / C13982 |
| HoLLR2512 2 mΩ (R42) / JER2512 2.5 mΩ (R96) | C2994640 / C49164684 |
| TYN1225RG (Q21, Q31) | C7498983 |
| AON6411 (Q80, Q86) | C81007 |
| Mini-Fit Jr 2x3 39-28-1063 (J1) | C471417 |
| Pin header 1x2 2.54 mm PZ254V-11-02P (J6) | C492401 |
| KT-0603R red / KT-0603G green (D3, D4) | C2286 / C12624 |
| MMBT5551 (Q87, 160 V) | C2145 |
| 39-28-1083 / 39-28-1043 | C293503 / C293502 |
| TL431BIDBZR / AP2204K-5.0 | C41283 / C20627186 |
| SN74LVC1G17 / 1G08 | C19829662 / C7666 |

---

## 6. Files (this board)

All paths are relative to `addons/dell-t140-psu/`.

| Path | What |
|---|---|
| `dell-t140-psu.kicad_pro` / `.kicad_sch` / `.kicad_pcb` | **The** KiCad 9 project: schematic rev G, and the board (layout restarting) |
| `dell-t140-psu.kicad_dru` | Custom design rules: 0.2 mm clearance inside U1's courtyard and 0.15 mm inside U2's (fine-pitch pins) |
| `sym-lib-table`, `fp-lib-table` | Point at the shared library in `../../lib/` (the `dcups` symbol library, footprints and 3D models) |
| `bom.csv` | JLCPCB BOM |
| `DESIGN_LOG.md` | Full chronological design and review log, rev A → F |
| `backplate.step`, `backplate.dxf` | ATX PSU sheet-metal back plate for JLCCNC (section 10), generated by `scripts/make_backplate.py` |
| `scripts/calc_revf.py`, `scripts/calc_efficiency.py` | Hand calculations for rev F/G, and the loss and efficiency model (the older `calc*.py` are for rev C–E) |
| `scripts/patch_*.py` | The in-place schematic and board edits for each revision (history; each refuses to run twice) |
| `scripts/lcsc_map.py` | value\|footprint → LCSC / MPN map |
| `scripts/make_3d.py`, `scripts/apply_3d_models.py` | Dimensioned VRML models in `../../lib/3dmodels/`, and re-attaching them |
| `scripts/legacy/` | Original generators (rev A–C). Historical; don't re-run them. |

Regenerate the BOM with:

```bash
cd addons/dell-t140-psu
kicad-cli sch export bom dell-t140-psu.kicad_sch -o bom.csv \
  --fields 'Reference,Value,Footprint,${QUANTITY},LCSC,MPN' \
  --labels 'Designator,Comment,Footprint,Quantity,LCSC Part #,MPN' \
  --group-by 'Value,Footprint' --ref-range-delimiter ''
```

---

## 7. Status (2026-12-01)

- **Schematic:** rev H (high efficiency, Mini-Fit input, status LEDs), ERC 0 errors / 0 warnings.
- **PCB:** **starting over.** `dell-t140-psu.kicad_pcb` is an empty 2-layer board: no outline or parts, but the board setup, net classes and `dell-t140-psu.kicad_dru` rules are kept. The earlier hand-placed board (rev C–F placement) is saved outside the repo as `dell-t140-psu_v3`.
- **Design snapshot:** git tag `v0.1.0-design` is the earlier 12–40 V buck-boost (rev E).

**PCB workflow:**
1. Draw the outline on Edge.Cuts. The earlier board was 87.5 × 48.5 mm, with M3 holes H1–H4.
2. Run **Tools → Update PCB from Schematic (F8)** to import all 123 footprints with their nets.
3. Placement and layout notes:
   - Keep the buck hot loop tight: VIN caps → Q1 → Q2/Q6 → GND.
   - Put C93 at U1's VIN pin and C70 at CBOOT/SW.
   - Kelvin-route ISNS+/VOUT to R42.
   - Keep the RT/FB/EXTCOMP/CNFG parts on a quiet GNDA area joined at NT1.
   - Hot-swap: F1 → D1 at the connector → C90/R96 → Q5. Kelvin-route U2's VIN/SENSE to R96, and give U2 a short local ground.
   - Give Q1, Q2, Q6, Q5 and L1 copper for heat.
   - L1 is now **28 × 27 mm and 16 mm tall**, with 3 pads: 2 terminals plus a mechanical tab. Check the tab position against a real part, because it isn't dimensioned in the datasheet.
4. Run DRC with schematic parity, order 2 oz copper, and generate Gerbers and the CPL.

---

## 8. Bring-up / test plan

1. **Bench supply first.** Use 24 V with a current limit of about 1 A and no load.
   - At start-up, the hot-swap waits about 34 ms, then ramps for about 15 ms.
   - The converter starts at about 16 V and stops at about 15 V (sweep the supply down).
   - VOUT is 12.0 V, V5SB is 5 V, and 12VSB is present with PWR_OK low.
2. **PS_ON.** Short PS_ON to GND. V12_MAIN should ramp in about 10 ms and PWR_OK should rise 170–300 ms later. Release PS_ON: PWR_OK falls first, then the rail.
3. **Load steps.** Step 0 → 15 A at 24 V, 32 V and 48 V. Overshoot must stay well below 14.7 V. Measure the loop gain (Bode) if possible.
4. **Thermal.** Run 140 W continuously at 24 V and 32 V, then 180 W for 30 min at 24 V and 60 V. Watch Q1, Q2/Q6, L1, R42, U1 and Q5.
5. **Overvoltage and crowbar.**
   - Raise the input slowly past 60 V: the hot-swap should disconnect at about 63 V and reconnect at about 62 V, with F1 intact.
   - Force VOUT above 14.7 V through a resistor from an external supply: the SCR should fire and the latch should hold the converter off. Power cycling resets it.
6. **Hot-plug** (the main use case). Plug J1 into a live 24–60 V bus, many times, with the scope on VIN_F and VIN.
   - Expect no spark, then the 34 ms delay, then a ramp of about 1.6 V/ms, with PGD then releasing EN.
   - Unplug under load and short the output side to check that the TVS keeps VIN_F well below 100 V.
7. Only then connect the server, using a 1:1 cable for J4.

---

## 9. Known limitations / risks

- **No 12 V operation.** The input must be ≥ 16 V to start, so test from a 24 V or higher supply.
- **No reverse-polarity protection.** The Mini-Fit housing is keyed; a miswired source conducts through the TVS and blows F1.
- **Hot-plug needs capacitance on the bus side** (LM5069 datasheet §11.1.2). The main UPS board must have bulk capacitance and a TVS at each output connector.
- **PWR_OK only drops on power loss once VOUT is already about 8 % low** (LM5148 PG). Most server boards tolerate this; a mains-fail signal belongs on the main UPS board.
- **The output-crowbar latch needs an input power cycle to reset.**
- **Thermal on 2 layers.** About 1.7 W in Q1 and 0.9 W in the low-side pair at 196 W, so give it airflow inside the server.
- **Nothing has been simulated or measured.** All numbers are hand calculations from datasheet equations.

---

## 10. ATX PSU back plate (sheet metal)

- **Plate:** the PSU rear-face size, 150 × 86 mm, 3 mm corner radius, 2.0 mm thick, with four 4.0 mm holes and nothing else yet. About 201 g in steel or 69 g in aluminium.
- **Hole pattern (assumed, measure your PSU before ordering):** 114.0 mm apart horizontally and 64.0 mm vertically, 18 mm in from each side, 6 mm below the top edge and 16 mm above the bottom (6 + 64 + 16 = 86).
  - Source: an Intel ATX PSU drawing for 4 × 6-32 UNC screws (3.5 mm).
  - Hole centres, with the plate centred on the origin and +Y up: (±57, +37) and (±57, −27).
- **Order at JLCCNC sheet metal:** upload `backplate.step` (required) plus `backplate.dxf` (2D drawing). Choose SPCC steel or 5052 aluminium at 2.0 mm. It has no bends, so it may be quoted as laser cutting.
- **Changes:** edit thickness, hole size or pattern in `scripts/make_backplate.py` and re-run it (`pip install build123d ezdxf`).
