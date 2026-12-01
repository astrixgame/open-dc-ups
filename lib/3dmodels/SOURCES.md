# 3D model sources / accuracy
All models are simple VRML built by `tools/make_3d.py` from published dimensions (KiCad convention, mm). Visual/clearance use only.
* **XT60PW-M (J1)** - Amass XT60PW-M30 spec: 15.5 mm across contacts, 18.2 mm long, 8.4 mm tall, contacts on 7.2 mm pitch, contact axis 3.5 mm above the PCB;
  plan outline (chamfered rear) from the KiCad footprint Fab layer; 3.5 mm contact pins, tails through the PCB.
* **Mini-Fit Jr 5566 header (J4 8-pin, J5 4-pin)** - body, per-circuit cavities, latch tab and polarising key from the Molex-derived footprint Fab outline;
  height 6.04 mm and 3.5 mm tail length from Molex 39-28-1083 listings (distributor data, not the Molex drawing - Molex.com was unreachable). Pin cross-section assumed 1.0 mm.
* **Bourns SRP1265A-6R8M (L1)** - datasheet 13.5 x 12.5 x 6.2 mm, lead-frame terminals (2.75 mm foot, 2.3 mm wrap); corner radius ~1.0 mm estimated.
* **Littelfuse 0451 (F1, F2)** - datasheet 6.10 x 2.69 x 2.69 mm, 1.45 mm end caps; marking stripe is cosmetic.
* **U1 LM5175** - KiCad's own HTSSOP-28-1EP 4.4 x 9.7 mm STEP (same body, EP 3.4 x 9.5 vs the real 3.4 x 5.8 pad; not visible).
