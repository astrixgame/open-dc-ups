#!/usr/bin/env python3
"""ATX PSU backplate: flat plate with the 4 PSU rear screw holes. Parametric (mm).
Writes ../backplate.step and ../backplate.dxf (pip install build123d ezdxf)."""
import math, os, ezdxf
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
from build123d import *

W, H = 150.0, 86.0            # ATX (PS/2) PSU rear-face size
HX, HY = 114.0, 64.0          # hole rectangle: spacing X / Y
TOP, BOT = 6.0, 16.0          # hole centres: 6 mm below top edge, 16 mm above bottom edge (6 + 64 + 16 = 86)
R = 3.0                       # corner radius
VARIANTS = {
    'atx_psu_backplate_sheetmetal_2mm': dict(t=2.0, d=4.0),
}
# hole centres, plate centred on origin, +Y up
cx = [-HX / 2, HX / 2]
cy = [H / 2 - TOP, H / 2 - TOP - HY]
holes = [(x, y) for x in cx for y in cy]
assert abs((H / 2 - TOP - HY) - (-H / 2 + BOT)) < 1e-9

for name, v in VARIANTS.items():
    with BuildPart() as p:
        with BuildSketch():
            Rectangle(W, H)
            fillet(*vertices(), radius=R) if False else None
        extrude(amount=v['t'])
        edges_z = p.edges().filter_by(Axis.Z)
        fillet(edges_z, radius=R)
        with Locations(*[(x, y, v['t']) for x, y in holes]):
            Hole(radius=v['d'] / 2)
    part = p.part
    part.label = name
    export_step(part, os.path.join(OUTDIR, 'backplate.step'))
    bb = part.bounding_box()
    print(f'{name}: size {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm, volume {part.volume/1000:.2f} cm3, valid {part.is_valid}')

# --- flat pattern for sheet metal (laser cut): DXF, mm, outline with rounded corners + 4 circles
d = ezdxf.new('R2010', setup=True); d.units = ezdxf.units.MM
msp = d.modelspace()
d.layers.add('CUT', color=7)
a = R
x0, x1, y0, y1 = -W / 2, W / 2, -H / 2, H / 2
b = math.tan(math.radians(90) / 4)        # bulge for a quarter circle
pts = [(x0 + a, y0, 0), (x1 - a, y0, b), (x1, y0 + a, 0), (x1, y1 - a, b), (x1 - a, y1, 0), (x0 + a, y1, b), (x0, y1 - a, 0), (x0, y0 + a, b)]
msp.add_lwpolyline(pts, format='xyb', close=True, dxfattribs={'layer': 'CUT'})
for x, y in holes: msp.add_circle((x, y), VARIANTS['atx_psu_backplate_sheetmetal_2mm']['d'] / 2, dxfattribs={'layer': 'CUT'})
d.saveas(os.path.join(OUTDIR, 'backplate.dxf'))
print('holes (centre-origin, mm):', holes)
