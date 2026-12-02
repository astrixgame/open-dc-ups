<div align="center">

# 🔋 OpenDC-UPS

**An open-hardware DC UPS for a home server: one battery-backed DC bus, and small add-on boards that turn it into exactly what each device needs. No inverter, no double conversion.**

[![KiCad](https://img.shields.io/badge/KiCad-9.0-314CB0?logo=kicad&logoColor=white)](https://www.kicad.org/)
[![JLCPCB](https://img.shields.io/badge/parts-100%25%20JLCPCB%20stock-orange)](https://jlcpcb.com/parts)
[![Bus](https://img.shields.io/badge/DC%20bus-20--60%20V-2ea44f)](#-how-it-works)
[![Battery](https://img.shields.io/badge/battery-24%20V%20lead--acid-6e40c9)](#-main-ups-board)
[![Status](https://img.shields.io/badge/status-work%20in%20progress-yellow)](#-boards)
[![License](https://img.shields.io/badge/license-CERN--OHL--S--2.0-blue)](LICENSE)
[![GitHub](https://img.shields.io/github/stars/astrixgame/open-dc-ups?style=social)](https://github.com/astrixgame/open-dc-ups)

</div>

---

## ✨ Why

A normal UPS converts mains to DC for the battery, then back to AC, and then every PSU converts it to DC *again*. OpenDC-UPS skips the round trip:

- **⚡ Straight DC path.** The battery (or PSU) feeds a 20–60 V bus directly, and each device gets its own efficient DC-DC add-on.
- **🔁 Seamless switch-over.** When mains drops, the bus moves to the battery and the add-ons ride through on their input capacitance.
- **🧩 Modular and hot-pluggable.** One main board, plus one add-on per device. Add-ons plug into the live bus at any time; each has a hot-swap input, so there's no spark or inrush. They accept the whole 20–60 V range, so they work from a 24 V battery bank, a 32 V PSU or a future 48 V bus alike.
- **🛡️ Protection everywhere.** Fuses, TVS, hot-swap overvoltage cut-off, and SCR crowbars on both input and output, with a latching shutdown, current limiting and a UVLO.
- **🏭 Ready to manufacture.** Every part is checked against JLCPCB stock, with BOMs, footprints and 3D models included.
- **📐 Shown working.** Each board ships with its datasheet calculations, a design log and a bring-up test plan.

---

## 🧭 How it works

```
                         ┌───────────────────────────┐
  mains ─► 32 V PSU ────►│                           │        ┌──────────────────────────────┐
                         │      MAIN UPS BOARD       │  DC    │ addons/dell-t140-psu         │
                         │   switch-over, charging,  │──bus──►│ 20-60 V -> 12 V / 180 W      │──► Dell T140
  2x 12 V lead-acid ────►│   battery protection      │ 20-60V │ CPU 4-pin + MB 8-pin, PS_ON, │
  (24 V, ~28 V charged)  │                           │   │    │ PWR_OK, 12VSB, crowbar OVP   │
                         └───────────────────────────┘   │    └──────────────────────────────┘
                                                         └──► future add-ons (NAS, router, ...)
```

---

## 📦 Boards

> Design snapshot tag [`v0.1.0-design`](https://github.com/astrixgame/open-dc-ups/releases/tag/v0.1.0-design) holds the earlier 12–40 V buck-boost version of the T140 add-on. It is a design only; nothing was built.

| | Board | Status | Highlights |
|---|---|---|---|
| 🔋 | **Main UPS board** (this root) | 📝 Planned | 32 V PSU + 24 V battery in, seamless switch-over, 20–60 V bus out |
| 🖥️ | [**Dell T140 PSU add-on**](addons/dell-t140-psu/) | 🛠️ Rev G: schematic ✅, PCB layout in progress | Replaces the server's PSU: **20–60 V in, 180 W continuous, about 97 % efficient**, **hot-pluggable** (LM5069), LM5148 synchronous buck, ATX-style PS_ON / PWR_OK / 12VSB, input + output crowbars, sheet-metal back plate |

---

## 🔋 Main UPS board

The main board lives here in the repo root. Its KiCad project will be created here as `open-dc-ups.kicad_pro`.

### Requirements

| | |
|---|---|
| **Primary input** | 32 V DC PSU from mains |
| **Backup** | 2 × 12 V lead-acid batteries in series: 24 V nominal, about 27–29 V while charging |
| **Switch-over** | Move to the battery on mains loss without dropping the bus |
| **Output** | DC bus 20–60 V, in practice about 21–32 V with the 24 V battery. It must stay **below 60 V**, including charger overshoot, because the add-ons disconnect at about 61–66 V. Add-ons run down to about 15 V, so a sagging, nearly empty battery still works. |
| **Hot-plug** | The bus is always live and add-ons are plugged in at any time. Each add-on has its own hot-swap input, but every bus output needs **bulk capacitance and a TVS at the connector** to absorb the turn-off spike when an add-on disconnects under load. |
| **Load** | At least one server add-on at up to 196 W, about 10 A at 20 V on a nearly empty battery. Room for more add-ons. |

### Open design questions

- 🔌 **Charging:** on board, or let the 32 V PSU charge the battery directly? Lead-acid needs float/absorption control, about 13.6–14.4 V per battery.
- 🔀 **Switch-over:** an ideal-diode OR of PSU and battery, or an active switch with battery-disconnect relays?
- 🧯 **Battery protection:** a fuse at the terminal, a low-voltage disconnect at about 21–21.6 V under load (1.75–1.8 V per cell), and reverse polarity.
- 📣 **Signalling:** a mains-fail signal (opto or USB/serial) so servers can shut down gracefully.
- 🔗 **Bus connector:** the T140 add-on uses a Molex Mini-Fit Jr 2 × 3 (pins 1–3 +, 4–6 GND).

---

## 🗂️ Repository layout

```
/                       main UPS board (KiCad project goes here) + this README
addons/<device>/        one add-on per powered device: KiCad project, BOM, README, design log, mechanical, scripts/
  dell-t140-psu/        20-60 V -> 12 V PSU replacement for the Dell T140 (+ ATX PSU back plate)
lib/                    shared KiCad library: dcups.kicad_sym, dcups.pretty/ footprints, 3dmodels/
tools/                  shared Python helpers: JLCPCB stock lookup, zone fill, routing experiments
work/                   local scratch: datasheets, reports, Freerouting (git-ignored)
```

Add-on projects find the shared library at `${KIPRJMOD}/../../lib/`, and the root project at `${KIPRJMOD}/lib/`. Open them from inside this repo layout.

---

## 🚀 Getting started

```bash
git clone https://github.com/astrixgame/open-dc-ups.git && cd open-dc-ups
kicad addons/dell-t140-psu/dell-t140-psu.kicad_pro      # open the T140 add-on
python3 tools/jlc2.py "LM5148RGYR" "0603 10kΩ 1%"        # check JLCPCB stock for any part
```

**You need:**
- **KiCad 9.0** (its Python `pcbnew` module is used by the scripts).
- **Python 3**. numpy, scipy and pillow are only needed for `tools/maze_route.py`.
- **Freerouting 2.0.1** (optional). Put the jar in `work/freerouting/`.

---

## 📜 License

OpenDC-UPS is open hardware under the **[CERN Open Hardware Licence v2 – Strongly Reciprocal](LICENSE)** (CERN-OHL-S-2.0).

- **You may:** build, modify, sell and share the boards.
- **You must:** if you distribute a modified design, or products made from one, publish your modified sources under the same licence.

---

## ⚠️ Disclaimer

This is **work in progress**: nothing has been built or measured yet. The electrical numbers are hand calculations from datasheet equations, and each add-on README has a bring-up and test plan.

Batteries and mains-derived supplies can deliver enough energy to start fires, so bring every board up on a **current-limited supply** first.

<div align="center">

Made for a home lab 🏠 · Contributions and reviews welcome

</div>
