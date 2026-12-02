# Design log - OpenDC-UPS Dell T140 PSU add-on (formerly "DC-UPS server power board") (read fully before changing anything)

> **Note (2026-12-01):** the repo was restructured. This board now lives in `addons/dell-t140-psu/` (KiCad files `dell-t140-psu.kicad_*`, back plate `backplate.step/.dxf`) (formerly `dc-ups.kicad_*`), the shared library is `lib/`, scripts are in `scripts/` and `../../tools/`, and scratch files are in `work/`. Folder names below are historical.

Board dir: `addons/dell-t140-psu/` (originally the repo root; paths below are historical) (KiCad 9.0.2, Linux, no GUI/display, Python 3 with `pcbnew`, Java 21).
Written at the end of a long session so another agent can **review, verify and continue**. Everything below is chronological ("back to back"),
then reference sections. Items marked **[UNVERIFIED]** were not checked against a primary source.

---------------------------------------------------------------------------------------------------
## 0. TL;DR status
* **Goal:** 12-40 V in -> 12 V bus, peak 140 W (80 W max, 40 W avg); CPU 4-pin + motherboard 8-pin; PS_ON / PWR_OK; always-on 12VSB; input + output crowbar + fuse; **all parts must be in stock at JLCPCB**; design for JLCPCB fab; as few PCB layers as possible; fit <=100x100 mm.
* **Schematic rev C: DONE, ERC 0/0, every part has a verified LCSC number** (`dc-ups.kicad_sch`, `jlcpcb_bom.csv`).
* **PCB: 4-layer, 100x100 mm, placed + power pours + GND planes, NOT fully routed -> NOT orderable.** 131 signal ratsnest lines in main `dc-ups.kicad_pcb`.
* The **user is routing manually** in `manual_route/` (their own copy; has their edits; do not overwrite `manual_route/dc-ups.kicad_pcb`). Backup: `~/dc-ups_manual_route_backup_20261129_143125`.
* Extras done: 3D models for parts missing from KiCad's install; ATX PSU sheet-metal backplate (`psu_backplate/`).
* Things for a reviewer to challenge first: sec. 8 (open risks) and sec. 9 (assumptions).

---------------------------------------------------------------------------------------------------
## 1. User preferences / working rules observed
* Wants things done, not discussed ("do it", "try design it"). Asks sparingly; two real decisions were asked via AskUserQuestion (layers, routing).
* Priority: **everything stocked at JLCPCB**; "check everything: datasheets, logic, connections, stability"; fewest layers possible; board <= JLCPCB default size (100x100).
* Said "crossbar" = **crowbar** (interpreted; built both input and output crowbars).
* Server load: peak 140 W, max 80 W, avg 40 W. Motherboard 8-pin pinout given by user: `1 12VSB, 2 GND, 3 GND, 4 PWR_OK, 5 PS_ON, 6 GND, 7 +12V, 8 +12V`. CPU 4-pin = standard 2x12V + 2xGND. Input connector: **AMASS XT60PW**. "GPU-like 8-pin" housing requested -> Mini-Fit Jr 2x4 (**NOT a PCIe pinout - label it, a GPU plugged in would be damaged**).
* Final UPS (battery) part is a *later* project; this repo is the server-side board (part 2).
* Permission history: download+run of Freerouting jar was **denied** by the sandbox classifier the first time; the user later chose "Allow the Freerouting download" in AskUserQuestion and it then worked. Never route around a denial.

---------------------------------------------------------------------------------------------------
## 2. Chronology (what happened, in order)
1. **Request:** KiCad schematic for 12-40 V -> 12 V 180 W DC-DC with crowbar OV protection. Checked KiCad install: `kicad-cli` 9.0.2, stock symbol libs, **no 4-switch buck-boost symbol**.
2. **Controller choice:** 12-40 V brackets the 12 V output -> **4-switch buck-boost**. Chose **TI LM5175** (HTSSOP-28). A subagent fetched the datasheet (`ds/lm5175.txt` via `pdftotext`): pin table, equations. Wrote custom symbol `dcups:LM5175PWP` (pins/numbers from the datasheet pin table).
3. **Schematic generator** `tools/gen.py` (writes `.kicad_sch` text directly, nets by labels). Rev A (180 W): LM5175, 4x BSC030N08NS5, 200 kHz, dual TL431+PNP+SCR crowbars, TVS, fuse.
4. **PCB v1** (`tools/gen_pcb.py`): 130x90 2-layer, scripted placement/pours; pcbnew `ZONE_FILLER` crashes in-process (see sec. 7). Exported DSN impossible.
5. **User asked for a plan for 2 boards** (server board first, UPS later) with JLCPCB support; plan given; clarifying defaults chosen.
6. **"try design it" -> rev B:** added PS_ON load switch (AON6411 P-FET + BSS138), 12VSB (fuse F2) from the always-running bus (DCM mode), AP2204K-5.0 5 V rail, 74LVC1G17+1G08 PWR_OK logic, connectors.
7. User explained TVS vs crowbar question -> answered (TVS = instant, crowbar = latching/slow ~94 us); 12VSB active limiter dropped, small fuse kept.
8. **Connectors:** input XT60PW-M, CPU Mini-Fit Jr 2x2, motherboard 2x4 with the user's pinout; CPU_EN dropped (not on user's connector).
9. **Downsize 180 W -> 140 W peak** (12 A): BSC040N08NS5 (later reverted to BSC030N08NS5), 8.2 uH (later 6.8 uH), Rsense 4 mR, ISNS 3.5 mR, 20 A fuse.
10. **User: "everything must be in stock at JLCPCB".** First (wrong) conclusion that LM5175 etc. were missing came from an incomplete third-party mirror (`jlcsearch.tscircuit.com`) and bare part numbers. **Corrected** using JLCPCB's own endpoint (sec. 5.1): LM5175PWPR, BSC030N08NS5, AON6411, SMCJ43A, MMBT3906... are all stocked. A search for Hynetek Hi5000 as alternative controller showed it is an LED driver (single GATE pin) -> rejected.
11. **/advisor (Opus) review points, all acted on:** don't trust mirror stock data; verify by full MPN + 2nd source; choose controller by datasheet; raise Freerouting permission; verify footprints; JLC design rules; fix crowbar coordination; ask 2-layer vs 4-layer; parity; deterministic UUIDs; put support parts at U1.
12. **Datasheet/stability pass** (`tools/calc.py`): reproduced TI's Rc1=9.49 k example -> corrected compensation to **Rc1 2.37 k / Cc1 100 nF** (old 10k/22n would put crossover at the RHPZ); COMP window checks; current limits; inductor ripple; FET loss; PWR_OK delay 170-300 ms; Q80 soft-start. Added **D90** (datasheet 11.1: diode in series with VIN when BIAS is external). Output ceramics restored to 6x22 uF.
13. **Parts resolution** (`tools/jlc2.py`, `tools/lcsc_map.py`): 53 distinct LCSC parts, all stock >= 500 (18 basic / 35 extended). Footprints verified vs datasheets: SRP1265A (matches KiCad SRP1245A footprint), Littelfuse 0451 (custom 2410 footprint, pads 1.86x2.95 @ +-2.5), LM5175 PWP exposed pad 3.4x5.8 (custom footprint), BT151S pinout (K1 A2 G3).
14. **Crowbar fix (advisor):** removed series R37 (could open before the fuse); SCR changed BT151S-500R (ITSM 120 A, I2t 72 < fuse melt 154 A2s) -> **TYN1225RG (25 A, ITSM ~250 A, THT TO-220)**; added **EN pull-down (D81/D82/Q83/R89/R90)** so a trip stops the converter and the SCR unlatches.
15. **JLCPCB design limits** looked up (sec. 5.3). Layout analysis: with controller below the bridge, QH1's gate must cross the SW1 pour -> on 2 layers that forces a bottom-plane slit under the power loop -> **user chose 4-layer** (AskUserQuestion).
16. **PCB v2** (`tools/gen_pcb2.py`): 4-layer 100x100, TI-style placement, pours (SW1, SW2, RS, VIN, VOUT, VOUT_L, V12_MAIN), GND planes In1+B.Cu, stitching vias, `fill.py` as a separate process.
17. **Router pipeline:** pcbnew's DSN export crashes -> wrote own exporter `tools/dsn_export.py` + importer `tools/ses_import.py`; Freerouting **2.1.0** jar (2.6.0 needs Java 25, machine has 21) in `fr/`. Bugs fixed: Specctra pin syntax is `(pin <padstack> <pin-name> x y)`; unquoted pin ids; via padstack name `VIA600`; `(class name "" nets...)`.
18. Result 1: 38/52 nets -> after anchor-pad trick for pour nets and pass 2: **14 connections open** (GL1, GSW, ISNS_P, LDRV2, ON_DLY, RS x3, RT, SW2, VCC, VOUT x3) on the *flawed* placement. Advisor: placement broke datasheet 11.1 (gate resistors/BOOT/VCC/BIAS/CS filter 20-40 mm from U1; R40 flipped). **Fixed:** auto-placer puts R50-53, C70/C71, C68/C69, R70/R71/C67 within 3-7 mm of their U1 pins; R40 rot 270; RS zone top 24.6. Freerouting then **did not converge on the corrected placement in 25 min** -> left unrouted.
19. **User created `manual_route/`** to route by hand; its README says which file is canonical.
20. **ATX PSU sheet-metal backplate** (`psu_backplate/`): flat plate with 4 holes (assumed pattern; user later removed the 3D-print variant).
21. **3D models:** KiCad's install lacks Mini-Fit Jr, XT60PW horizontal, Bourns SRP1265A; custom footprints (fuse, LM5175) had no model. Built VRML models (`tools/make_3d.py` -> `3dmodels/`), attached to J1,J4,J5,L1,F1,F2 (and KiCad's HTSSOP-28 STEP for U1) with pcbnew; made `manual_route/apply_3d_models.py`. Fixed face-winding bugs found via `kicad-cli pcb render`.
22. This file.

---------------------------------------------------------------------------------------------------
## 3. Design (rev C) - key numbers and where they come from
* **Controller:** LM5175PWPR, fsw 200 kHz (RT 133 k), MODE R62 49.9 k = DCM + hiccup (light-load efficiency because the converter never turns off, 12VSB comes from the bus), DITH 100 nF, SS 100 nF (16 ms), UVLO R60 249 k / R61 34.8 k (on 10.4 V / off 9.5 V), FB R65 280 k / R66 20 k (12.0 V, 0.8 V ref), BIAS = VOUT, VCC 1 uF, CSLOPE 330 pF (dead-beat 680 pF).
* **Compensation (datasheet eq. 43/44, Vin_min 10 V, Cout ~700 uF, fbw 3 kHz < fRHPZ/3):** R64 2.37 k, C63 100 nF, C64 100 pF. **Needs a Bode plot on hardware.**
* **Power stage:** 4x BSC030N08NS5 (80 V), L1 Bourns SRP1265A-6R8M (6.8 uH, Isat 18 A, Irms 11.5 A, DCR 9.5 mR), Rsense R40 4 mR (buck valley limit >=13.3 A, boost peak >=29.7 A), ISNS shunt R42 3.5 mR (~14.3 A slow CC), gate R 2.2 R, BOOT 100 nF, Cin 6x4.7 uF/100 V + 2x100 uF/63 V, Cout 6x22 uF/25 V + 2x330 uF/25 V + C18.
* **Protection:** F1 0451020.MRL 20 A/65 V (interrupt 100-150 A @65 V, 400 A @32 V; melting I2t 154 A2s); D1 SMCJ43A; input crowbar: R21 165 k/R22 10 k -> TL431 (trip ~43.8 V) -> PNP Q20 -> SCR Q21 (TYN1225RG), 12 V dropper R20+D20; output crowbar R31 48.7 k/R32 10 k (trip ~14.7 V) -> Q30 -> Q31; D81/D82/Q83 pull EN low on trip.
* **Server interface:** Q80 AON6411 P-FET load switch (R80 470 k, R81 47 k, C80 100 nF gate-drain Miller cap => ~6 ms ramp, ~3.8 A inrush into 2 mF); PS_ON pulled up to 5 V (R82), inverted by Q82 -> ON; U82 AP2204K-5.0 5 V from 12VSB; PWR_OK = 74LVC1G08(AND of 74LVC1G17-Schmitt(ON, R85 330k x C85 1 uF => 170-300 ms) and LM5175 PGOOD pulled to 5 V); R88 100 k pull-down; F2 0451003.MRL 3 A on 12VSB.
* **Connectors:** J1 XT60PW-M (pad1 = GND "-", pad2 = VIN "+"), J4 Mini-Fit Jr 39-28-1083 (user pinout above), J5 Mini-Fit Jr 39-28-1043 (pins 1,2 GND / 3,4 12 V).
* **Calc script:** `tools/calc.py` (run it; prints compensation, COMP window, ripple, FET loss, delays).

---------------------------------------------------------------------------------------------------
## 4. File inventory (project root)
| Path | What |
|---|---|
| `dc-ups.kicad_sch` / `.kicad_pro` / `dcups.kicad_sym` / `sym-lib-table` / `fp-lib-table` | schematic rev C (generated by `tools/gen.py`), custom symbol LM5175PWP |
| `dcups.pretty/` | custom footprints: `Fuse_2410_Littelfuse0451`, `HTSSOP-28-1EP_PWP0028V` (both carry 3D model entries) |
| `dc-ups.kicad_pcb` | corrected placement, pours, unrouted (generated; regenerating overwrites it!) |
| `jlcpcb_bom.csv` | BOM with LCSC + MPN (56 lines). `jlcpcb_cpl_raw.csv` = early position file, **stale/unrenamed** |
| `3dmodels/` | VRML models + `SOURCES.md` |
| `manual_route/` | **user's working copy** (see its README) |
| `psu_backplate/` | `make_backplate.py`, `README.md`, `upload_sheetmetal/*.step`, `*_flat.dxf` (2 mm, 150x86, 4 holes) |
| `DESIGN_NOTES.md` | shorter notes + open risks |
| `fr/` | Freerouting jars (2.1.0 works; 2.0.1 also downloaded). Untrusted download - never run from inside |
| `ds/` | datasheet PDFs/text, DRC/ERC reports, renders, intermediate boards (`*_prerouting_*`, `*_routed_v1`, `*_autorouted_*`), SES files, `pours.json` |
| `tools/` | all generators (below) |

### tools/
`gen.py` (schematic; **current**), `gen_revA.py`/`gen_revB.py` (old copies), `lcsc_map.py` (value|footprint -> LCSC,MPN), `gen_pcb2.py` (**current board generator**), `gen_pcb.py`/`make_dsn.py` (obsolete v1), `fill.py` (zone fill in separate process), `dsn_export.py`, `ses_import.py` (dedupes tracks/vias), `jlc2.py` (**JLCPCB stock API**), `jlc.py`+`resolve.py` (mirror API, unreliable), `ds.py` (datasheet fetch by LCSC code), `netl.py`/`sx.py` (netlist + s-expr parsing), `calc.py`, `make_3d.py`.

---------------------------------------------------------------------------------------------------
## 5. Reference data
### 5.1 JLCPCB stock lookup (works)
`curl -X POST https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList -H 'Content-Type: application/json' -d '{"keyword":"SMCJ43A","currentPage":1,"pageSize":40,"searchSource":"search"}'` -> `stockCount`, `componentLibraryType` (`base` = basic), `componentCode` (C#), `dataManualUrl` (follow `window.top.location.href` redirect to the real PDF). Wrapped in `tools/jlc2.py`. **urllib gets 403; use curl.** Only part numbers are sent (no project info). Search by full orderable MPN.
### 5.2 BOM (all verified in stock, >=500 pcs; see `jlcpcb_bom.csv` for the full list)
LM5175PWPR C113356 | BSC030N08NS5 C501507 | AON6411 C81007 | TYN1225RG-JSM C7498983 (THT TO-220!) | SMCJ43A C42394426 | 0451020.MRL C178980 | 0451003.MRL C13982 | SRP1265A-6R8M C2041326 | XT60PW-M C98732 (THT) | 39-28-1083 C293503 / 39-28-1043 C293502 (THT) | TL431BIDBZR C41283 | AP2204K-5.0TRG1(MS) C20627186 | SN74LVC1G17DBVR C19829662 | SN74LVC1G08DBVR C7666 | BSS138 C78284 | MMBT3904 C20526 (basic) | MMBT3906LT1G C53444 | SS14 C2480 (basic) | 1N4148W C81598 (basic) | BZT52C12 C2932744 | R40 4 mR RLP25FEGR004 C459681 | R42 3.5 mR JER2512F3R3R5L C49164686 | caps/resistors in `lcsc_map.py`. 35 extended parts => per-type assembly fee.
### 5.3 JLCPCB capability sources used
https://jlcpcb.com/capabilities/pcb-capabilities , https://jlcpcb.com/help/article/jlcpcb-copper-weight : 2-layer 2 oz => 0.2 mm track/space, via drill >=0.3 mm, annular ring 0.2 mm; 1/2 oz outer 0.127 (4-layer finer). Board uses 4-layer, design rules 0.15 track / 0.2 clearance / via 0.6/0.3 (`gen_pcb2.py`). Sheet metal: https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines (STEP required, DXF only as drawing). 3D print: https://jlc3dp.com/help/answers/detail/83-file-formats-for-3D-printing .
### 5.4 Datasheets/documents read
LM5175 SNVSA37A (`ds/lm5175.txt`; sec. 8.3, 9.2, 11.1 layout rules, PWP0028V land pattern ~lines 2495-2630), BT151S Weida (`ds/C19630726.txt`: ITSM 120 A, I2t 72, IGT 15 mA, pinout A2/K1/G3), Bourns SRP1265A (`ds/C2041326.txt`), Littelfuse 0451 (`ds/C178980.txt`), Amass XT60PW-M30 spec (15.5x18.2x8.4), Molex 39-28-1083 only via distributor listings. Intel ATX PSU drawing (hole pattern) only via search snippet **[UNVERIFIED]**.

---------------------------------------------------------------------------------------------------
## 6. Reproduce / pipelines
```
# schematic
python3 tools/gen.py && kicad-cli sch erc dc-ups.kicad_sch -o ds/erc.rpt --severity-all
kicad-cli sch export netlist dc-ups.kicad_sch -o ds/dc-ups.net --format kicadsexpr   # needed by gen_pcb2.py
kicad-cli sch export bom dc-ups.kicad_sch -o jlcpcb_bom.csv --fields 'Reference,Value,Footprint,${QUANTITY},LCSC,MPN' \
   --labels 'Designator,Comment,Footprint,Quantity,LCSC Part #,MPN' --group-by 'Value,Footprint' --ref-range-delimiter ''
# board (WARNING: regenerates dc-ups.kicad_pcb; keep backups)
python3 tools/gen_pcb2.py && python3 tools/fill.py            # fill MUST be a separate process
kicad-cli pcb drc dc-ups.kicad_pcb -o ds/drc.rpt --severity-all --all-track-errors --schematic-parity
# autoroute (needs Java 21; jar is 2.1.0)
python3 tools/dsn_export.py        # writes dc-ups.dsn; pour/GND nets removed, pour taps use an anchor pad
cd /tmp && java -Djava.awt.headless=true -jar <proj>/fr/freerouting-2.1.0.jar -de <proj>/dc-ups.dsn -do <proj>/ds/x.ses -mp 10
python3 tools/ses_import.py ds/x.ses && python3 tools/fill.py
# 3D check
kicad-cli pcb render dc-ups.kicad_pcb -o out.png --side top --quality high --perspective --zoom 1.3 --rotate "'-50,0,20'"
```
Freerouting only writes the `.ses` at the very end; first full run took ~4.3 min at `-mp 30`; on the corrected placement it timed out at 18 and 25 min.

---------------------------------------------------------------------------------------------------
## 7. Gotchas learned the hard way
* `pcbnew.ZONE_FILLER` segfaults when called in the same process that built the board; reload the saved file in a new process (`tools/fill.py`). `pcbnew.ExportSpecctraDSN` crashes/returns False here (even on an empty board) - use `dsn_export.py`. No `xvfb`.
* KiCad netlist names carry a leading `/`; `netl.load(keep_slash=True)` for the PCB, stripped names for lookups (`gen_pcb2.py` maps both).
* Schematic<->PCB link needs deterministic UUIDs (uuid5 seeded from ref in `gen.py`) and `fp.SetPath(KIID_PATH('/'+tstamp))`, `fp.SetFPID(...)`. Remaining parity warnings: H1-H4 and NT1 (9 warnings) - harmless.
* `kicad-cli pcb drc` in 9.0.2 has **no** `--refill-zones`. `kicad-cli pcb render` needs `--rotate "'-50,0,20'"` (inner quotes) and `--pivot` is unusable; render a purpose-built test board with a `.kicad_pro` next to it so `${KIPRJMOD}` resolves.
* VRML models: KiCad uses 1 unit = 2.54 mm; model-Y = -footprint-Y; wrong winding renders faces black (box and prism both needed fixing).
* LM5175 HTSSOP-28 pins 1-14 on one side, 15-28 on the other; with U1 rot 90 the power pins face the FETs (28 SW1 ... 15 CSG left->right on top edge).
* Custom footprint EP 3.4x5.8 vs KiCad's EP 2.75x6.2; KiCad install lacks several 3D models (Mini-Fit Jr, XT60PW, SRP1245A).
* Third-party JLC mirror `jlcsearch.tscircuit.com` has false negatives - do not use for "not in stock" claims.
* Sandbox: `sleep` chains blocked; use background commands/Monitor; self-matching `pkill -f` kills your own shell (use `pgrep -f '[f]reerouting'`).

---------------------------------------------------------------------------------------------------
## 8. Open risks / TODO (priority order)
1. **Route the board** (gate drives HDRV/LDRV/GH/GL, BOOT/SW taps, CS/CSG Kelvin, VCC, ISNS, RT, VOUT/RS taps) - then DRC with `--schematic-parity`, JLC rules, view In1 GND integrity. User is doing this by hand in `manual_route/`.
2. **Crowbar vs a stiff battery source:** F1 breaking capacity 100-150 A @65 V; TYN1225 ITSM ~250 A. A battery UPS can exceed the fuse rating. Use current-limited source or higher-breaking-capacity fuse. Output-crowbar cap-discharge surge not modelled **[UNVERIFIED]**.
3. **Thermal:** FET loss at 40 V in, 12 A ~3-4 W (QH1 1.5-2.2 W); sustained 140 W is thin margin; consider outer-layer pours/2 oz.
4. **Compensation/slope need Bode measurement.** COMP network sized for Cout ~700 uF (derated ceramics assumed).
5. **TVS:** SMCJ43A clamps ~69 V at rated surge > LM5175 VIN abs max 60 V; only fast spikes (crowbar handles sustained).
6. **J4 looks like PCIe 8-pin** - label it; verify mate with user's cable.
7. **THT assembly:** XT60PW, Mini-Fit Jr J4/J5, TYN1225 (TO-220) need JLCPCB THT service or hand soldering. Check **CPL rotations** in JLCPCB's preview (SOT-23, TO-220, electrolytics, TDSON). Rename CPL headers (Designator, Mid X, Mid Y, Layer, Rotation) after routing.
8. Output-side ISNS shunt tolerance of 50 mV threshold not checked; DCM + hiccup behaviour at a crowbar trip not simulated.
9. Never simulated anything (no SPICE); all numbers are hand calculations from datasheet equations.

## 9. Assumptions to challenge
* ATX PSU rear hole pattern 114 x 64 mm (6 mm below top, 16 mm above bottom) from an Intel drawing seen only as a snippet **[UNVERIFIED]**; verify on a real PSU.
* Mini-Fit Jr 6.04 mm height / 3.5 mm tail from distributor data; pin 1.0 mm assumed; models are visual only.
* `Fuse_2410` pads from the Littelfuse recommended layout read off a page image; LM5175 EP from TI PWP0028V text.
* PWR_OK Schmitt threshold 2.0-3.0 V assumed for the delay range.
* Q80 soft-start numbers assume Cgd-dominated Miller ramp and ~2 mF load.

## 10. Style notes for continuing
Keep generators as the source of truth (`gen.py`, `gen_pcb2.py`), keep `lcsc_map.py` in sync, re-verify stock with `jlc2.py` before releasing, re-run ERC/DRC after every regeneration, keep backups of anything the user edits, report status honestly (unrouted = not orderable).

---------------------------------------------------------------------------------------------------
## 11. Session 2026-11-29 evening - routing the user's manual board (RESUME HERE)
* User's own board: `manual_route/dc-ups.kicad_pcb` (2-layer, 87.5 x 48.5 mm, user-drawn pours, NO tracks). Never edit it.
  Backup `~/dc-ups_manual_route_backup_20261129_143125`.
* `autoroute_from_manual/` = first Freerouting copy (opened in KiCad). **Its tracks violate the user's Power netclass (0.3 mm) and cut the
  top pours - superseded, do not use.**
* `handroute/` = current work. `dc-ups_after_freerouting.kicad_pcb` = clean base (49 GND/GNDA stitch vias + Freerouting 2.0.1 at 0.3 mm
  everywhere, pours exported as fixed copper): 29 unconnected, only the 9 pre-existing U1 pin-gap clearance items.
  `dc-ups.kicad_pcb` = base + my router (`tools/maze_route.py`). Last finished run: 8 unconnected but 23 new clearance errors (fixed since:
  own-copper erosion, power-class via clearance, round track caps). A re-run was started; check `ds/mr_final3.log` and `ds/drc_hr3.rpt`.
* Still failing in my router: U1 pins LDRV1, MODE, PGOOD, SLOPE, one SW2 piece, VIN/VOUT pieces -> next step: `--ripup=U1` with route
  orders (`tools/try_orders.sh`, needs pointing at handroute), or the user routes them by hand.
* Tools: `route_existing.py` (stitch + DSN with per-netclass rules, pours as polygons), `netclass.py` (reads .kicad_pro patterns),
  `ses_import.py BOARD` (skips polygon wires, dedupes), `fill.py BOARD`. Use **Freerouting 2.0.1** (2.1.0 ignores pass limits);
  its SES writer sometimes emits an empty file - just re-run. Always DRC with the real `.kicad_pro` next to the board.
* 9 clearance items on U1 (0.25 mm pin gaps vs Power 0.3 mm) are a project-rule issue: needs a custom rule/exception for U1, not routing.
* Pending design decisions from the review: R61 -> 30.1k (UVLO, 12 V min input), L1 -> CYA1265-6R8M, R21 160k depends on max input.

## 12. Project layout after cleanup (2026-12-01)
- The user's hand-routed board and schematic from `manual_route/` are now the root project: `dc-ups.kicad_sch`, `dc-ups.kicad_pcb`, `.kicad_pro`, `.kicad_prl`. These are the ONLY schematic and PCB. Treat them as user-owned and never regenerate over them.
- `tools/gen.py`, `tools/gen_pcb.py` and `tools/gen_pcb2.py` now refuse to run without `--force`, so they can't overwrite these files.
- Removed: `manual_route/`, `autoroute_from_manual/`, `handroute/`, `hr_try/`, the intermediate boards, DSN and SES files in `ds/`, and Freerouting 2.1.0.
- Everything removed is archived in `~/dc-ups_cleanup_backup_20261201_180138.tar.gz`. The older backup is still in `~/dc-ups_manual_route_backup_20261129_143125`.
- In the user's schematic, J4 differs from the generated one: pins 5 and 6 are V12_MAIN, pin 7 is GND, pin 8 is PS_ON.
- Paths in sections 9–11 that point at the removed folders are now stale.

## 13. Schematic review 2026-12-01 (no changes applied yet; waiting on the user)
- Pinouts checked against datasheets/footprints: OK for U1, TL431 DBZ (1 K, 2 REF, 3 A, from TI SLVS543), SCR, the FETs, the BJTs, the diodes and XT60 polarity. ERC is clean.
- **Q80 AON6411 is a 20 V part with a ±12 V gate limit**, not 30 V. With R80 470k / R81 47k, Vgs = 0.91·VOUT_L, which is 10.9 V normally and 13.4 V at the crowbar trip. Proposed fix: R80 = R81 = 100k (Vgs 6 V, ~15 ms ramp).
- **The output crowbar does not latch the converter off.** When VOUT_L collapses, Q30 releases EN, and the converter restarts in its ISNS constant-current loop (12–16 A, below the cycle limit, so no hiccup) into the SCR: about 15 W in a TO-220 with no heatsink. Needs a latching EN pull-down.
- **UVLO is still R61 34.8k: on 9.66 V, off 8.79 V** (section 3's 10.4/9.5 was wrong). Proposed fix: R61 30.1k, giving on 11.0 V and off 10.2 V.
- ISNS limit 43–57 mV / 3.5 mΩ = 12.3–16.3 A, against the 11.7 A peak plus 12VSB. Thin margin.
- L1 SRP1265A-6R8M Isat is 18 A, but the buck valley limit is 13.3–24.5 A. CYA1265-6R8M (C19268667: 28 A Isat, 15 A Irms) is preferred.
- Input crowbar trips at 43.7 V, while the LM5175 VIN rating is 42 V. The trip point depends on the user's source.

## 14. Rev D applied 2026-12-01 (user approved: "apply")
- **New user requirements:**
  - 140 W must be sustained 24/7, so the board is rated 180 W continuous plus 16 W 12VSB peak (16.3 A).
  - Input: a 32 V PSU, or 2× 12 V lead-acid in series (24 V, about 28 V charged). It must work from 12 V for bench testing; 40 V is the reserve.
  - J4 pinout: the user's PCB/schematic is authoritative: 1 12VSB, 2 GND, 3 GND, 4 PWR_OK, 5 +12V, 6 +12V, 7 GND, 8 PS_ON.
- **Schematic changes** (`tools/patch_revd.py`, run once, in place):

| Ref | Rev D value |
|---|---|
| R21 | 160k |
| R61 | 30.1k |
| R80 / R81 | 150k / 75k |
| R40 / R42 | 2.5 mΩ |
| R64 | 1.2k |
| C63 | 150 nF |
| C61 | 470 pF |
| L1 | CYA1265-6R8M |
| F1 | 0456030.ER, new footprint `dcups:Fuse_4012_Littelfuse0456` |
| Q80 | label corrected to 20 V |

  - New latch: Q84, Q85, R91–R95 and C88, on NB2 and VREG_IN. Sheet notes were updated and the title block set to rev D.
- **Board changes** (`tools/patch_revd_pcb.py`, then `fill.py`):
  - values updated;
  - F1 swapped in place; it now overlaps D1, Q2 and J1, and the user must move it;
  - latch parts placed off-board at x ≈ 215 mm;
  - DRC: 9 U1 clearance items, 4 courtyard overlaps, 191 unconnected, and no parity errors.
- **Other updates:**
  - BOM re-exported: 58 lines, all 56 codes in stock;
  - `README.md` written; `DESIGN_NOTES.md` removed (copy in `~/dc-ups_backups/`);
  - rev C backup in `~/dc-ups_backups/dc-ups_revC_20261201_182014.*`.

## 15. Follow-up 2026-12-01
- **Input bulk:** C7/C8 were general-purpose aluminium caps (RYRVT63V100UF10*10, 200 mA at 120 Hz, 2000 h). At 196 W the input ripple is about 8 A RMS, so they would overheat. Replaced with polymer MA63V100M10X10 (C54321630: 30 mΩ, 3.1 A at 100 kHz, D10.3 × 10.5). Same CP_Elec_10x10 footprint, so no PCB change.
- **Output caps:** OK. Buck-mode RMS is 1.3–1.8 A, mostly carried by the ceramics. FZ 330 µF is rated 0.45 A.
- **`dell-t140-psu.kicad_dru`:** 0.2 mm clearance for anything that intersects U1's courtyard. It removes the 9 U1 pin-gap clearance errors.
- **Not changed (documented):** no reverse-polarity protection; no PWR_OK early warning (the hold-up after an input cut is only ~0.2 ms anyway); the TVS clamp is above the LM5175's absolute maximum.

## 16. Rev E: hot-plug input (2026-12-01)
- **User requirement:** the bus is always live and the server can be plugged in at any time, so hot-plug is the main use case.
- **Why the old input failed:** 210 µF of low-ESR capacitance hit the bus directly, which causes a spark and inrush surge, and LC ringing with the cable inductance. The TVS clamps at about 69 V at full surge, above the LM5175's 60 V absolute maximum.
- **Fix:** LM5069MM-2 (C111822) + CSD19532Q5B (C473333, 100 V, 4.0/4.9 mΩ) + R96 2 mΩ (C2994640). The schematic patch (`scripts/patch_hotswap.py`) did the following:
  - moved F1.2 and D1.1 to the new net VIN_F;
  - added U2, Q5, R96–R102, C89, C90 and D2;
  - wired PGD to EN;
  - set R21 to 178k.
  - LT4363 (surge stopper) was considered, but its datasheet couldn't be fetched from analog.com.
- **Values** (`scripts/calc_hotswap.py`, datasheet SNVS452G §9.2):

| Item | Value |
|---|---|
| Current limit | 24.2/27.5/30.8 A |
| Circuit breaker | 40–65 A |
| PLIM | 106 W (RPWR 21k) |
| TIMER 100 nF | insertion 73 ms, fault 2.8–9 ms |
| Start-up | 1.9 ms typ / 2.5 ms worst into 230 µF |
| Hot short | 3.1 A at 42 V for ≤ 9 ms vs 5.5 A of derated SOA (read from datasheet Fig. 10) |
| UVLO | 10.5 / 9.5 V |
| OVLO | 42.9 V (41.2–44.6) / 41.9 V |
| Backup crowbar | 46.9 V |

- **DRC:** added a 0.15 mm rule for U2. The board is clean except the F1 courtyard overlap and the 219 unconnected.
- **Main UPS requirement added:** bulk capacitance and a TVS at every bus output (LM5069 §11.1.2).

## 17. Rev F: 20-60 V input, LM5148 synchronous buck (2026-12-01)
- **User decision:** input range 20-60 V. The minimum is above the 12 V output, so the converter is a **plain buck**, and the 12 V bench-test option is dropped.
- **Lead-acid check:** 2 x 12 V at the end of discharge under load is about 21 V at 1.75 V/cell, or 19.2-20.4 V at high rate, plus cable drop. That is why the converter UVLO is set to 16 V on / 15 V off, below the rated 20 V. The battery's own low-voltage disconnect (about 21-21.6 V) belongs on the main UPS board.
- **Snapshot before this change:** git tag `v0.1.0-design` (rev E, 12-40 V buck-boost).
- **Removed** (LM5175 buck-boost):
  - U1 (LM5175), Q3, Q4 (boost leg);
  - R40 (low-side sense), R50-R53, C71;
  - C60/C61/C62/R62 (DITH/SLOPE/SS/MODE);
  - R65/R66 (FB divider), R67/D90/C65 (VIN filter);
  - C66/R68/R69 (ISNS), C67/R70/R71 (CS filter).
- **Nets:** VOUT_L merged into VOUT, and SW2 and RS are gone.
- **New: U1 = LM5148RGYR** (C7470701, VQFN-24, 80 V, peak current mode, 5 V gate drive, internal 3 ms soft start).

| Setting | Value |
|---|---|
| RT | 110k, 200 kHz (eq. 4) |
| FB | 49.9k to VDDA, fixed 12 V |
| CNFG | 41.2k, primary, DRSS |
| PFM/SYNC | VDDA |
| VCCX | PGND |
| VCC | 2.2 uF |
| VDDA | 100 nF |
| VIN bypass | 100 nF / 100 V |
| EN | R60 100k / R61 6.65k, 16.0 / 15.0 V |
| PG | PGOOD |

- **Power stage:**
  - Q1 (high side) and Q2 + Q6 (low side): BSC070N10LS5 (C3278731, 100 V, 8.5 mOhm at 4.5 V, Qg 16 nC).
  - The 80 V parts were not enough at 60 V plus switching ringing. The CSD195xx parts are not logic-level, and LM5148 gate drive is 5 V.
  - L1 stays the CYA1265-6R8M; slope compensation eq. 9 gives L_ideal = 5 uH.
  - R42 becomes the 2 mOhm series shunt: peak limit 24.5/30/36.5 A, output limit at least 20.9 A.
  - Compensation (eq. 43/44, fc 10 kHz, Cout ~700 uF): R64 11k, C63 15 nF, C64 100 pF.
- **Input side:**

| Part | Rev F |
|---|---|
| C7/C8 | MA100V68M10X13 (C55109800, 68 uF / 100 V polymer, 3.1 A) |
| D1 | SMCJ60A (C438118) |
| R20 | 15k (12 V dropper below 0.25 W at 69 V) |
| R21 | 267k (crowbar 69.1 V) |

- **Hot-swap re-tuned for 63 V:**

| Item | Value |
|---|---|
| R96 | 2.5 mOhm: ILIM 19.4-24.6 A, breaker 32-52 A |
| R98 | 10.7k (UVLO 14.6 / 13.6 V) |
| R100 | 1.96k (OVLO 63.1 V, 60.6-65.6) |
| R101 | 31.6k (PLIM 127 W) |
| C89 | 47 nF |

  - **New dv/dt start** (C91 10 nF + R103 1k on GATE, about 1.6 V/ms, 0.24 A inrush). With the power-limited start, the hot-short SOA at 63 V would have been exceeded; the dv/dt start keeps the timer idle.
  - Hot short: 2.5 A for 4.2 ms or less, against about 5 A of derated SOA (CSD19532Q5B Fig. 10).
  - The CSD19535KTT (TO-263) was checked and has no better SOA.
- **Files:**
  - `scripts/patch_revf.py`: the schematic edit; it removes symbols together with their wire stubs, labels and power symbols, and has a `--dry` mode.
  - `scripts/patch_revf_pcb.py`: board sync of every pad net from the netlist. Removals must happen last because of a pcbnew SWIG quirk: `FootprintLoad` and `Reference()` break after `BOARD.Remove()`.
  - `scripts/calc_revf.py`: the calculations.
- **Checks:** ERC is clean and DRC schematic parity is clean; the board has 208 unconnected. The BOM has 64 lines, all 62 codes in stock, 45 of them extended.

## 18. PCB restart (2026-12-01)
- **User request:** the user will redo the layout from scratch.
- **Saved first:** the hand-placed board, after the rev F sync, went to `~/Desktop/dell-t140-psu_v3/` (`dell-t140-psu_v3.kicad_pcb/.kicad_pro/.kicad_dru`). It is outside the repo, and git history also has it, at tag v0.1.0-design and the following commits.
- **What was removed:** all 123 footprints, 8 zones and the outline. The board stays 2-layer, with its setup and net classes kept.
- **Schematic tidy-up before the restart:**
  - the added groups got their own boxes, H latch / I hot-plug / J LM5148;
  - Q6 moved into D, and R103/C91 into I;
  - the LM5148 symbol now has PGND/EP/NC stacked on one GND pin;
  - scripts: `fix_groups.py`, `fix_u1_symbol.py`.

## 19. Rev G: high efficiency (2026-12-02)
- **User asked how efficient the board is and how to raise it.** The loss model is in `scripts/calc_efficiency.py`. Rev F comes out at 96.3 % at 140 W / 32 V (5.6 W of loss); the biggest single loss was L1's winding resistance, 2.5 W at 196 W.
- **Applied** (`scripts/patch_he.py`):

| Change | Detail |
|---|---|
| L1 | COILMX MTP2915-6R8MC (C881788, 2.0 mOhm max, 30 A heat, 40 A sat, 28x27x16 mm, $2.47) |
| L1 footprint | new `dcups:L_COILMX_MTP2915`: 3 pads 4.8x4.5 mm; the mechanical-tab position is assumed, verify it |
| fsw | 200 -> 150 kHz (R63 147k, C22878) |
| VCCX | from GND to V5SB, plus C94 2.2 uF |
| Q86 | AON6411 in parallel with Q80 |

- **Kept the R42 2 mOhm shunt.** DCR sensing on a 2.0 mOhm-max winding (+30 % when hot) spreads the limit over about 19-50 A, against Isat 40 A.
- **Checks:**
  - Slope compensation: L_ideal at 150 kHz is 6.67 uH, OK.
  - Ripple is 9.4 A at 60 V, with a 21 A peak.
  - The minimum output limit is 19.8 A, above the 16.3 A load.
- **Result:** 97.3 % at 140 W / 32 V, 97.0 % at 196 W.
- **BOM:** $25.27 per board at 5 pcs, +$2.43 against rev F. All parts are in stock; 45 extended types.
- **PCB:** the user is laying it out again; run F8 to pick up L1's new footprint, Q86 and C94.

## 20. Rev H: input connector, status LEDs (2026-12-02)
- **Done:** `scripts/patch_io.py`, applied to the schematic only. The user does the PCB and pulls the changes in with F8.

| Ref | Change |
|---|---|
| J1 | XT60PW-M -> Molex Mini-Fit Jr 2x3 39-28-1063 (C471417), pins 1-3 VIN_RAW / 4-6 GND, 27 A total; 6 pins so it can't mate with J4/J5 |
| J6 | 2.54 mm pin header 1x2 (C492401, PZ254V-11-02P; the user wanted classic pins, not a JST), rear-panel LED. V12SB -> R109 1.5k -> J6 -> Q88 BSS138 (gate PGOOD) |
| D3 | red FAULT (C2286), lit while the crowbar latch is set. VIN -> R106 15k 1210 -> D3 -> Q87 MMBT5551 (C2145, 160 V); base via R107 47k from LTC. VIN-powered because 12VSB is down then. |
| D4 | green MAIN ON (C12624), V12_MAIN -> R108 4.7k -> D4 |

- **Sheet:** new box K.
- **BOM:** 70 lines, 134 parts, all in stock, 47 extended; $25.22 per board at 5 pcs.
- **Placement:** `scripts/place_groups.py` (a group placer) was tried on a copy (`work/place_try.kicad_pcb`). The user does the placement, so the real board was not touched.
- **New tool:** `tools/sync_pcb.py` (headless F8).

