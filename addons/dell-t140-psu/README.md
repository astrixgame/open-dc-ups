<div align="center">

# 🖥️ Dell T140 PSU Add-on

**Replaces the PowerEdge T140's PSU with a DC-DC converter that runs straight off the [OpenDC-UPS](../../README.md) bus: 12–40 V in, 12 V / 180 W continuous out, with ATX-style PS_ON, PWR_OK and 12VSB.**

[![Rev](https://img.shields.io/badge/rev-E-blue)](DESIGN_LOG.md)
[![Hot-plug](https://img.shields.io/badge/hot--plug-LM5069-success)](#3-how-it-works-schematic-blocks)
[![Power](https://img.shields.io/badge/output-12%20V%20%2F%20180%20W%20continuous-2ea44f)](#1-specification)
[![Input](https://img.shields.io/badge/input-12--40%20V%20DC-orange)](#1-specification)
[![Controller](https://img.shields.io/badge/controller-TI%20LM5175-CC0000)](https://www.ti.com/product/LM5175)
[![KiCad](https://img.shields.io/badge/KiCad-9.0-314CB0?logo=kicad&logoColor=white)](https://www.kicad.org/)
[![JLCPCB](https://img.shields.io/badge/BOM-100%25%20JLCPCB%20stock-orange)](bom.csv)
[![License](https://img.shields.io/badge/license-CERN--OHL--S--2.0-blue)](../../LICENSE)

</div>

---

## ✨ Highlights

- **⚡ Any input from 12 to 40 V.** A 4-switch buck-boost (TI LM5175, 200 kHz) holds 12.0 V whether it is fed from a 32 V PSU, a 24–28 V battery or a 12 V bench supply.
- **💪 180 W continuous.** Rated for 180 W on the main rail plus 16 W on 12VSB (16.3 A), comfortably above the server's 140 W 24/7 load.
- **🔌 Fits the server as is.** The CPU 4-pin and motherboard 8-pin connectors (Mini-Fit Jr) carry PS_ON, PWR_OK (170–300 ms delay) and an always-on 12VSB, with a soft-started main rail.
- **🔌 Hot-pluggable.** It plugs straight into the always-live bus. A TI LM5069 hot-swap controller with a 100 V FET ramps the input capacitors up in about 2 ms with no spark or inrush, limits current to 27.5 A, and **disconnects above 42.9 V**. That keeps spikes away from the converter.
- **🛡️ Layered protection.**
  - Input: a 30 A fuse (1000 A breaking at 32 V), a TVS at the connector, hot-swap overvoltage cut-off, and an SCR crowbar at 46.9 V as a backup if the FET fails shorted.
  - Output: an SCR crowbar at 14.7 V with a **latching shutdown**.
  - Converter: a constant-current limit, cycle-by-cycle limit with hiccup, and a UVLO (11.0 V on / 10.2 V off).
- **🏭 Ready for JLCPCB.** Every part is in stock, and the BOM, custom footprints and dimensioned 3D models are included. The board is 87.5 × 48.5 mm on 2 layers.
- **🔩 Mechanical included.** A sheet-metal ATX PSU back plate (STEP + DXF) is ready to upload to JLCCNC.
- **📐 Calculations shown.** Compensation, current limits, fuse coordination and thermal estimates are in `scripts/calc180.py` and `scripts/calc_hotswap.py`, and every decision is in [`DESIGN_LOG.md`](DESIGN_LOG.md).

```
OpenDC-UPS bus 12-40V ─► XT60 ─► F1 30 A ─► TVS ─► LM5069 hot-swap ─► crowbar ─► LM5175 buck-boost ─► 12 V ─┬─► P-FET (PS_ON) ─► CPU 4-pin + MB 8-pin
 (32 V PSU / 24 V Pb /                                                              ├─► F2 ─► 12VSB (always on)
  12 V bench PSU)                                                                   └─► crowbar 14.7 V + latch
```

---

## 1. Specification

| Item | Value |
|---|---|
| Input | 12–40 V DC on an AMASS XT60PW-M (male, board side). Normal operation: 32 V PSU or 24–28 V battery. A 12 V bench PSU is supported for testing. |
| Input UVLO | Starts at 11.0 V, stops at 10.2 V (R60 249k / R61 30.1k) |
| Hot-plug | LM5069-2 + CSD19532Q5B: 73 ms insertion delay, then a power-limited ramp (about 105 W at 42 V, about 2 ms). Current limit 24–31 A, circuit breaker 40–65 A, auto-retry. |
| Input overvoltage | Hot-swap OVLO disconnects at 42.9 V (41.2–44.6 V) and reconnects at 41.9 V. Backup crowbar at 46.9 V (R21 178k) opens F1 only if Q5 has failed shorted. |
| Output | 12.0 V (FB 280k / 20k, 0.8 V reference) |
| Rating | **180 W continuous on the main rail (15 A) + 16 W on 12VSB (1.3 A) = 196 W / 16.3 A.** The server's sustained load is 140 W 24/7. |
| Output current limit | ISNS constant-current loop: 17 A min / 20 A typ / 23 A max (R42 2.5 mΩ) |
| Output overvoltage | Crowbar trips at 14.7 V and **latches the converter off** until input power is removed |
| Main rail switching | PS_ON low turns on the P-FET load switch: about 10 ms soft ramp, about 2.4 A inrush into 2 mF |
| PWR_OK | 5 V push-pull. Goes high 170–300 ms after PS_ON, ANDed with the controller's PGOOD. Drops immediately when PS_ON is released. |
| 12VSB | Always on, from the bus through F2 (3 A). 5 V housekeeping rail from an AP2204K-5.0. |
| Switching | LM5175 4-switch buck-boost at 200 kHz. DCM at light load, hiccup on cycle-by-cycle limit. |
| Board | 87.5 × 48.5 mm, 2 layers, all parts JLCPCB stock |

Input current at 196 W out (η ≈ 0.93):

| Input | 12 V | 21 V | 24 V | 28 V | 32 V | 40 V |
|---|---|---|---|---|---|---|
| Current | 17.6 A | 10.0 A | 8.8 A | 7.5 A | 6.6 A | 5.3 A |

## 2. Connectors and pinouts

**J1 — input, XT60PW-M.** Pin 1 = GND (−), pin 2 = VIN_RAW (+), as marked on the silkscreen.

**J5 — CPU 4-pin, ATX12V (Mini-Fit Jr 2×2, 39-28-1043).**

| Pin | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Signal | GND | GND | +12 V (switched) | +12 V (switched) |

**J4 — motherboard 8-pin (Mini-Fit Jr 2×4, 39-28-1083, "GPU-like" housing).** This pinout is the user's, corrected on the PCB against the server's sheet:

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Signal | 12VSB | GND | GND | PWR_OK | +12 V | +12 V | GND | PS_ON |

> **Warning:** J4 is **not** a PCIe pinout. Never plug a GPU or a PSU PCIe cable into it. Use a 1:1 cable, where pin n goes to pin n, and label the connector on the board.

## 3. How it works (schematic blocks)

**A. Input and hot-plug (rev E)**
- Path: J1 → F1 (Littelfuse 0456030.ER, 30 A) → **VIN_F** → R96 (2 mΩ) → Q5 (CSD19532Q5B, 100 V, 4 mΩ) → **VIN**.
- The TVS D1 (SMCJ43A) and C90 sit on VIN_F, the connector side. They absorb the spike when Q5 interrupts current; the LM5069 is rated 100 V.
- U2 (LM5069MM-2) settings:
  - UVLO: R97/R98 give 10.5 V on and 9.5 V off.
  - OVLO: R99/R100 give 42.9 V off and 41.9 V on.
  - Power limit: R101 21k.
  - TIMER: C89 100 nF.
  - Gate: R102 10 Ω.
- **PGD drives the LM5175 EN node,** so the converter only starts once Q5 is fully on. It is also held off during OVLO or a fault.
- D2 (SS310B) keeps VIN from swinging below ground when Q5 turns off.
- Filtering on VIN: 6 × 4.7 µF/100 V X7R and 2 × 100 µF/63 V **polymer** (C7/C8, jieerrui MA63V100M10X10: 30 mΩ, 3.1 A ripple each).

**Power stage**
- Controller: LM5175PWPR with 4 × BSC030N08NS5 (80 V, 3 mΩ), L1 CYA1265-6R8M (6.8 µH, 28 A sat, 15 A heat, 7.5/10 mΩ), and 2.2 Ω gate resistors.
- Current sensing: R40 2.5 mΩ low-side sense (CS/CSG, Kelvin-routed, 100 Ω / 47 pF filter). R42 2.5 mΩ output shunt for the ISNS average-current loop (100 Ω / 1 µF filter).
- Output capacitors: 6 × 22 µF/25 V X7R and 2 × 330 µF/25 V.

**Controller supply**
- BIAS is taken from VOUT, so D90 (SS14) sits in series with the VIN pin (datasheet §11.1).
- VCC has 1 µF.

**Controller settings**

| Function | Parts | Setting |
|---|---|---|
| RT | R63 133k | 200 kHz |
| MODE | R62 49.9k | DCM + hiccup |
| DITH | C60 100 nF | ±5 % at about 420 Hz |
| Soft-start | C62 100 nF | 16 ms |
| Compensation | R64 1.2k, C63 150 nF, C64 100 pF | — |
| Slope | C61 470 pF | — |

**B. Input crowbar**
- R21/R22 → TL431 (U20) → PNP Q20 → SCR Q21 (TYN1225, TO-220) shorts VIN and blows F1.
- Since rev E it trips at **46.9 V**, above the hot-swap OVLO maximum, so it only acts if Q5 has failed shorted.
- The TL431 runs from a 12 V housekeeping rail VREG_IN (R20 4.7k + 12 V zener D20) and never sees VIN directly.
- Gate current comes from the 22 µF reservoir C20.

**C. Output crowbar**
- R31/R32 → TL431 (U30) → Q30 → SCR Q31 on VOUT_L, tripping at 14.7 V.
- Either crowbar pulls EN low through D81/D82 → NB2 → Q83.

**D. Crowbar latch (new in rev D)**
- Q84 (NPN), Q85 (PNP), R91–R95 and C88 form a two-transistor latch powered from VREG_IN.
- Once NB2 goes high it stays high, so Q83 keeps EN low. Without it, the converter would restart in constant-current mode and push 17–23 A into the SCR forever.
- Reset by removing input power; C20 bleeds in a few seconds.
- C88 (1 nF) filters noise.

**E. Server interface**

*12 V switch*
- PS_ON is pulled up to 5 V (R82) and inverted by Q82 to make ON.
- ON drives BSS138 Q81, which pulls the gate of P-FET Q80 (AON6411) down through R81.
- Q80 is a 20 V part with a ±12 V gate limit, so R80 150k / R81 75k sets the gate at 8 V (9.8 V at the crowbar trip).
- C80 (100 nF gate-drain) sets the slew rate.

*PWR_OK*
- ON passes through R85 330k × C85 1 µF to a 74LVC1G17 Schmitt trigger.
- That output is ANDed (74LVC1G08) with PGOOD, then goes through a 100 Ω series resistor with a 100k pull-down.
- D80 discharges the delay capacitor instantly when PS_ON is released.

*Standby*
- 12VSB comes from VOUT_L through F2, so it is downstream of the output crowbar and the current limit.
- V5SB comes from an AP2204K-5.0.

**Grounds**
- GNDA (controller analog ground and its exposed pad) joins power GND at one point through net tie NT1.

## 4. Key calculations

Script: `scripts/calc180.py`. Rev C numbers are in `scripts/calc.py`.

| Check | Result |
|---|---|
| Inductor ripple | 6.2 A p-p at 40 V, 5.5 A at 32 V, 4.4 A at 24 V. Peak 19.4 A < Isat 28 A. |
| Inductor heating | About 30 °C rise at 140 W (13 A); about 47 °C at 196 W (16.3 A), above the 15 A heat rating but inside a 125 °C core limit |
| Buck valley limit (R40 2.5 mΩ, 53–98 mV) | 21.3 / 30.4 / 39.2 A (min / typ / max). Boost peak limit ≥ 47 A. |
| ISNS constant-current loop (43–57 mV / 2.5 mΩ) | 17.0–23.0 A, above the 16.3 A load |
| Compensation | Rc1 1.2k / Cc1 150 nF gives crossover 2.7–3.7 kHz, below one third of the right-half-plane zero (4.1 kHz at 10.2 V). Assumes about 700 µF of effective output capacitance. |
| COMP window | Buck at no load and 42 V: 1.15 V (must be > 0.3 V). Boost at full load and 10.2 V: 1.9 V (must be < 3 V). |
| F1 0456030 | Usable continuously to about 20 A (75 % derating, −10 % at 60 °C), against 17.6 A at 12 V and 196 W. Melting I²t 81 A²s < TYN1225's ≈ 310 A²s, so the SCR outlives the fuse. Breaks 500 A at 72 VDC and 1000 A at 32 VDC. |
| Input ripple current | About 8 A RMS at 24 V and 196 W (D = 0.5), shared by the ceramics and the two polymer caps (about 2.5 A each at 140 W). Standard electrolytics rated 0.2 A would overheat. |
| Sense-resistor losses | R40 about 0.4 W, R42 about 0.7 W (3 W parts) |
| Q80 | Gate 8 V, < 2.5 mΩ → about 0.6 W at 15 A |
| PWR_OK delay | 170–300 ms (ATX window 100–500 ms) |
| Hot-swap (`scripts/calc_hotswap.py`) | Start time 1.9 ms (2.5 ms worst) < fault time 2.8 ms min. Worst short while plugged in: 3.1 A at 42 V for ≤ 9 ms, against 5.5 A of derated CSD19532Q5B SOA. Q5 + R96 loss: 0.4 W at 32 V, 0.7 W at 24 V, 2.9 W at 12 V / 196 W (bench only). |
| Overvoltage chain | OVLO 42.9 V (max 44.6) < crowbar 46.9 V < TVS breakdown 47.8 V (on the connector side) < LM5175 abs max 60 V |
| Output crowbar | 14.7 V |

## 5. Bill of materials and manufacturing (JLCPCB)

- **BOM:** `bom.csv`, exported from the schematic. All 56 LCSC numbers were checked as in stock on 2026-12-01 using JLCPCB's own parts API (`../../tools/jlc2.py`).
- **Extended parts:** 36 part types are "extended", and each adds JLCPCB's per-type assembly fee.
- **Through-hole parts:** XT60PW (J1), Mini-Fit Jr J4/J5, and TYN1225 SCRs Q21/Q31 (TO-220, tab = anode = VIN/VOUT_L, so don't screw it to a grounded chassis without an insulator). These need JLCPCB's THT service or hand soldering.
- **Copper weight:** order 2 oz. At 180 W the input path carries up to 17.6 A, and Littelfuse wants ≥ 100 µm copper and wide traces at F1.
- **Placement file:** export the CPL from KiCad after routing, then check rotations in JLCPCB's preview, especially SOT-23, TDSON-8, the DFN, the electrolytics and the TO-220s.

Key parts:

| Part | LCSC |
|---|---|
| LM5175PWPR | C113356 |
| BSC030N08NS5 | C501507 |
| AON6411 | C81007 |
| TYN1225RG | C7498983 |
| SMCJ43A | C42394426 |
| 0456030.ER | C187558 |
| 0451003.MRL (F2) | C13982 |
| CYA1265-6.8UH | C19268667 |
| JER2512F3R2R5L (2.5 mΩ) | C49164684 |
| XT60PW-M | C98732 |
| 39-28-1083 / 39-28-1043 | C293503 / C293502 |
| TL431BIDBZR | C41283 |
| AP2204K-5.0 | C20627186 |
| SN74LVC1G17 / 1G08 | C19829662 / C7666 |

## 6. Files (this board)

All paths are relative to `addons/dell-t140-psu/`.

| Path | What |
|---|---|
| `dell-t140-psu.kicad_pro` / `.kicad_sch` / `.kicad_pcb` | **The** KiCad 9 project: the hand-edited schematic and board, rev E |
| `dell-t140-psu.kicad_dru` | Custom design rule: 0.2 mm clearance inside U1's courtyard |
| `sym-lib-table`, `fp-lib-table` | Point at the shared library in `../../lib/` (the `dcups` symbol library, footprints and 3D models) |
| `bom.csv` | JLCPCB BOM, exported from the schematic |
| `DESIGN_LOG.md` | Full chronological design and review log (rev A → D), including every datasheet check and decision |
| `scripts/calc.py`, `scripts/calc180.py`, `scripts/calc_hotswap.py` | Hand calculations for rev C (140 W), rev D (180 W) and the rev E hot-plug stage |
| `scripts/patch_hotswap.py` | The rev D → E edit (hot-plug stage), applied once in place |
| `scripts/lcsc_map.py` | value\|footprint → LCSC / MPN map, all checked against JLCPCB's parts API |
| `scripts/make_3d.py` | Writes the dimensioned VRML models into `../../lib/3dmodels/` |
| `scripts/apply_3d_models.py` | Re-attaches the 3D models to F1, F2, L1, J1, J4, J5 and U1 |
| `backplate.step`, `backplate.dxf` | ATX PSU sheet-metal back plate for JLCCNC (section 10). Generated by `scripts/make_backplate.py`. |
| `scripts/legacy/` | Original generators and the rev C → D patch scripts. Historical; they must not be re-run over the hand-edited files (see its README). |

Shared tools (`../../tools/`) are the JLCPCB stock lookup, zone fill, and routing helpers.

Regenerate the BOM with:

```
cd addons/dell-t140-psu
kicad-cli sch export bom dell-t140-psu.kicad_sch -o bom.csv \
  --fields 'Reference,Value,Footprint,${QUANTITY},LCSC,MPN' \
  --labels 'Designator,Comment,Footprint,Quantity,LCSC Part #,MPN' \
  --group-by 'Value,Footprint' --ref-range-delimiter ''
```

## 7. Status (2026-12-01)

- **Schematic:** rev E, ERC 0 errors / 0 warnings.
- **PCB:** 2 layers, 87.5 × 48.5 mm, placed by hand with copper pours. **Not routed yet** (219 unconnected).

**To do on the PCB:**
1. **Move F1.** The new 0456 fuse is 12.6 mm long, against 6.9 mm before. It sits where the old one was and now overlaps D1, Q2 and J1.
2. **Place the latch parts** Q84, Q85, R91–R95 and C88. They are just right of the board edge, near Q83, D81/D82 and the VREG_IN rail.
3. **Place the hot-swap parts** U2, Q5, R96–R102, C89, C90 and D2, further right (x ≈ 237 mm). Put them between F1 and the input caps.
   - The new net **VIN_F** runs F1 → D1 (TVS) → C90 → R96. The **VIN** pour now starts at Q5's source.
   - Split the old VIN pour: the F1/D1 end becomes VIN_F, and give Q5 a good copper area for heat.
   - Kelvin-route U2 VIN/SENSE to R96's pads, put C90 right at R96, and keep the TVS D1 right at the connector.
   - Keep U2's ground on a short local return to its GND pin.
4. **Route** the gate drives, BOOT/SW, Kelvin CS/CSG and ISNS, VCC, RT/SLOPE/COMP, and the logic.
5. *(Done)* Rule exceptions: `dell-t140-psu.kicad_dru` allows 0.2 mm inside U1's courtyard and 0.15 mm inside U2's.
6. Run DRC with schematic parity, then generate Gerbers and the CPL.

## 8. Bring-up / test plan

1. **Bench supply first.** Use 12 V with a current limit of about 1 A and no load. Check that it starts at about 11.0 V and stops at about 10.2 V, that VOUT is 12.0 V, that V5SB is 5 V, and that 12VSB is present with PWR_OK low.
2. **PS_ON.** Short PS_ON to GND. V12_MAIN should ramp in about 10 ms and PWR_OK should rise 170–300 ms later. Release PS_ON: PWR_OK falls first, then the rail.
3. **Load steps.** Step 0 → 15 A at 24 V and 32 V. Scope VOUT: overshoot must stay well below 14.7 V. Measure the loop gain (Bode) if possible; the compensation is calculated, not measured.
4. **Thermal.** Run 140 W continuously at 32 V and at 24 V, then 180 W for 30 min. Watch the temperatures of Q1–Q4, L1, R40/R42 and F1. On 2 layers, the high-side FET at 40 V in and 16 A dissipates about 2–2.5 W, so give it airflow inside the server.
5. **Crowbar test.**
   - Raise the input slowly past 42 V: expect the hot-swap to disconnect at about 42.9 V and reconnect at about 41.9 V, with F1 intact.
   - Force VOUT_L above 14.7 V through a resistor from an external supply: expect the SCR to fire and the latch to hold the converter off. Power cycling resets it.
   - Optional: short Q5's drain to source and raise the input past 46.9 V to check that the backup crowbar blows F1 (use a spare fuse).
6. **Hot-plug** (the main use case). Plug the XT60 into a live 32–40 V bus, many times, with the scope on VIN_F and VIN.
   - Expect: no spark and a ramp of about 2 ms after the 73 ms insertion delay, with PGD then releasing EN.
   - Unplug under load and short the output side to check that the TVS keeps VIN_F well below 100 V.
7. Only then connect the server, using a 1:1 cable for J4.

## 9. Known limitations / risks

- **No reverse-polarity protection.** The XT60 is keyed; a miswired source conducts through the TVS and blows F1.
- **PWR_OK only drops on power loss once VOUT is already 10 % low** (PGOOD). There is no early warning from the input side; most server boards tolerate this.
- **The output-crowbar latch needs an input power cycle to reset.** A false trip would keep the server off until the UPS removes and restores power.
- **Hot-plug needs capacitance on the bus side** (LM5069 datasheet §11.1.2). The main UPS board must have bulk capacitance and a TVS at each output connector to absorb the turn-off spike.
- **The TVS (69 V clamp at full surge) only protects the LM5069 and Q5,** which are 100 V parts. The LM5175 is behind Q5, which disconnects within about 11 µs above 42.9 V.
- **12 V input at full 196 W is a test case only.** It is 17.6 A through F1, the XT60 and Q5 (about 2.3 W in Q5); normal operation is 24–32 V.
- **Nothing has been simulated.** All numbers are hand calculations from datasheet equations; measure before trusting them.

## 10. ATX PSU back plate (sheet metal)

- **Plate:** the PSU rear-face size, 150 × 86 mm, 3 mm corner radius, 2.0 mm thick, with four 4.0 mm holes and nothing else yet. About 201 g in steel or 69 g in aluminium.
- **Hole pattern (assumed, measure your PSU before ordering):** 114.0 mm apart horizontally and 64.0 mm vertically, 18 mm in from each side, 6 mm below the top edge and 16 mm above the bottom (6 + 64 + 16 = 86).
  - Source: an Intel ATX PSU drawing for 4 × 6-32 UNC screws (3.5 mm).
  - Hole centres, with the plate centred on the origin and +Y up: (±57, +37) and (±57, −27).
- **Order at JLCCNC sheet metal:** upload `backplate.step` (required) plus `backplate.dxf` (2D drawing). Choose SPCC steel or 5052 aluminium at 2.0 mm. It has no bends, so it may be quoted as laser cutting.
- **Changes:** edit thickness, hole size or pattern in `scripts/make_backplate.py` and re-run it (`pip install build123d ezdxf`).

