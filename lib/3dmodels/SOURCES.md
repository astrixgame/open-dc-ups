# 3D model sources / accuracy
All models are simple VRML built by `tools/make_3d.py` from published dimensions (KiCad convention, mm). Visual/clearance use only.
* **XT60PW-M (J1)** - Amass XT60PW-M30 spec: 15.5 mm across contacts, 18.2 mm long, 8.4 mm tall, contacts on 7.2 mm pitch, contact axis 3.5 mm above the PCB;
  plan outline (chamfered rear) from the KiCad footprint Fab layer; 3.5 mm contact pins, tails through the PCB.
* **Mini-Fit Jr 5566 header (J4 8-pin, J5 4-pin)** - body, per-circuit cavities, latch tab and polarising key from the Molex-derived footprint Fab outline;
  height 6.04 mm and 3.5 mm tail length from Molex 39-28-1083 listings (distributor data, not the Molex drawing - Molex.com was unreachable). Pin cross-section assumed 1.0 mm.
* **Bourns SRP1265A-6R8M (L1)** - datasheet 13.5 x 12.5 x 6.2 mm, lead-frame terminals (2.75 mm foot, 2.3 mm wrap); corner radius ~1.0 mm estimated.
* **Littelfuse 0451 (F1, F2)** - datasheet 6.10 x 2.69 x 2.69 mm, 1.45 mm end caps; marking stripe is cosmetic.
* **U1 LM5175** - KiCad's own HTSSOP-28-1EP 4.4 x 9.7 mm STEP (same body, EP 3.4 x 9.5 vs the real 3.4 x 5.8 pad; not visible).

## Rev H additions (2026-12-02)
- `L_COILMX_MTP2915.wrl`: COILMX MTP2915 datasheet (28 x 27 x 16 mm max, D = 10 mm). Black ferrite EE core with top and bottom plates, closed legs on the +-y faces, and a 6-turn flat copper winding visible on the open +-x faces. Copper strap terminals go down the +y face to pads 1/2, with a mechanical tab in the -y corner. The tab position follows our footprint and is not dimensioned in the datasheet.
- `Molex_MiniFitJr_5566-0{4,6,8}A_2x0{2,3,4}.wrl`: rebuilt from:
  - Molex / LCSC data for 39-28-10x3: natural nylon, **12.8 mm above the board**;
  - the plan outline and latch from KiCad's Fab layer;
  - per-cavity polarisation (square or D-shape) read from KiCad's own footprint.
  
  The previous 6.04 mm black version was wrong.
- The KiCad 9 install has no Mini-Fit 5566 models, so J1/J4/J5 now use copies of KiCad's footprints in `dcups.pretty` with these models attached.
