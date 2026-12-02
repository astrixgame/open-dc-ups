# Shared tools

| Script | Use |
|---|---|
| `jlc2.py "kw" ["kw\|must-contain"]…` | JLCPCB parts search through JLCPCB's own API: stock, basic/extended, brand |
| `fill.py BOARD.kicad_pcb` | Fill all zones and save. Run it as its own process, because the KiCad 9 zone filler crashes when reused in-process. |
| `netclass.py` | `load(board)` returns `of(net) -> (class, clearance, width)` from the `.kicad_pro` net-class patterns (`LoadBoard` ignores them) |
| `netl.py` | `load(netlist)` reads a `kicad-cli sch export netlist` file into (parts, nets) |
| `sx.py` | Minimal s-expression reader/writer for KiCad files |
| `route_existing.py BOARD OUT.dsn [--no-stitch]` | Stitching vias + Specctra DSN export with per-netclass rules (fixed pours exported as polygons) |
| `ses_import.py SES BOARD` | Import a Freerouting session (skips polygon wires, de-duplicates) |
| `maze_route.py BOARD [--dry] [--res=] [--ripup=REF] [--order=a,b]` | Experimental grid A* router for the last few connections |
| `sync_pcb.py BOARD SCH` | Headless "Update PCB from Schematic" (F8): swaps changed footprints in place, adds new ones off-board, removes deleted ones, sets every pad net and the LCSC/MPN fields |
| `compact.py BOARD [ANCHOR]` | Tighten a hand placement toward an anchor part without changing the arrangement (spacing rules for hot parts, electrolytics, connectors), align same-type parts, shrink the outline |
| `shrink.py BOARD` | Pull the board outline in by relocating small edge parts to nearby free spots; mounting holes into free corners |
| `place_refs.py BOARD` | Put every reference designator where it is readable (off pads, bodies, outlines and other labels) without moving parts |

All take paths as arguments and work from any directory.
