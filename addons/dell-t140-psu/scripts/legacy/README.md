# Legacy scripts (historical record)

These scripts produced and modified the server add-on board before the design moved to hand editing in KiCad. They are kept for reference only.

- `gen*.py` / `gen_pcb*.py` generated rev A–C of the schematic and board. They **refuse to run without `--force`**, and running them would overwrite the hand-edited `dell-t140-psu.kicad_*` files.
- `patch_revd.py` / `patch_revd_pcb.py` applied the rev C → D changes in place, once (2026-12-01). They expect the old `dc-ups.kicad_*` file names and refuse to run twice.
- `make_dsn.py`, `dsn_export.py` and `try_orders.sh` are early routing experiments.
- `ds.py`, `jlc.py` and `resolve.py` are early part-search helpers. Use `../../../../tools/jlc2.py` instead.

Paths inside them are historical: run them from the board folder, if at all.
