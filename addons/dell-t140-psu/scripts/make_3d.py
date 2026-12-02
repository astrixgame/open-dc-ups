#!/usr/bin/env python3
"""Dimensioned VRML models (KiCad convention: 1 unit = 2.54 mm, X right, model-Y = -footprint-Y, Z up).
Sources: Amass XT60PW-M30 spec (15.5 x 18.2 x 8.4, contact axis 3.5 above PCB, 7.2 pitch); KiCad/Molex Mini-Fit Jr Fab outline
(body, cavities, latch, key) + 6.04 mm height, 3.5 mm tails (Molex 39-28-10x3); Bourns SRP1265A datasheet (13.5 x 12.5 x 6.2,
lead-frame terminals 2.75 mm foot); Littelfuse 0451 datasheet (6.10 x 2.69 x 2.69, 1.45 mm end caps)."""
import os, math
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'lib', '3dmodels'); K = 1 / 2.54
def mat(rgb, spec=0.25, shin=0.35, emis=(0, 0, 0)):
    return 'appearance Appearance { material Material { diffuseColor %g %g %g specularColor %g %g %g shininess %g } }' % (rgb + (spec,) * 3 + (shin,))
def faceset(verts, faces, rgb, spec=0.25):
    pts = ' '.join('%.5f %.5f %.5f,' % (x * K, -y * K, z * K) for x, y, z in verts)
    idx = ' '.join(','.join(str(i) for i in f) + ',-1,' for f in faces)
    return 'Shape { %s geometry IndexedFaceSet { coord Coordinate { point [ %s ] } coordIndex [ %s ] solid FALSE creaseAngle 0.5 } }\n' % (mat(rgb, spec), pts, idx)
def box(x0, x1, ya, yb, z0, z1, rgb, spec=0.25):
    v = [(x0, ya, z0), (x1, ya, z0), (x1, yb, z0), (x0, yb, z0), (x0, ya, z1), (x1, ya, z1), (x1, yb, z1), (x0, yb, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    f = [q[::-1] for q in f]          # footprint-Y is flipped to model -Y, so reverse winding to keep outward normals
    return faceset(v, f, rgb, spec)
def prism(poly, z0, z1, rgb, spec=0.25):
    """convex polygon (footprint x,y; any winding) extruded z0..z1"""
    n = len(poly)
    area = sum(poly[i][0] * (-poly[(i + 1) % n][1]) - poly[(i + 1) % n][0] * (-poly[i][1]) for i in range(n)) / 2   # model-frame (x,-y) area
    if area < 0: poly = poly[::-1]                      # make it CCW in the model frame so normals point outward
    v = [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return faceset(v, f, rgb, spec)
def rrect(x0, x1, y0, y1, r, seg=6):
    pts = []
    for cx, cy, a0 in [(x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)]:
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts
def cyl_y(x, zc, ya, yb, r, rgb, spec=0.5):
    """cylinder along footprint-Y from ya to yb"""
    return ('Transform { translation %.5f %.5f %.5f children [ Shape { %s geometry Cylinder { radius %.5f height %.5f } } ] }\n'
            % (x * K, -(ya + yb) / 2 * K, zc * K, mat(rgb, spec, 0.6), r * K, abs(yb - ya) * K))
def cyl_z(x, y, z0, z1, r, rgb, spec=0.5):
    return ('Transform { translation %.5f %.5f %.5f rotation 1 0 0 1.5708 children [ Shape { %s geometry Cylinder { radius %.5f height %.5f } } ] }\n'
            % (x * K, -y * K, (z0 + z1) / 2 * K, mat(rgb, spec, 0.6), r * K, (z1 - z0) * K))
def write(name, parts):
    open(os.path.join(OUT, name + '.wrl'), 'w').write('#VRML V2.0 utf8\n' + ''.join(parts)); print('wrote', name)
TIN, GOLD, BLACK, DARK, YEL, IVORY, MOLD = (0.80, 0.80, 0.82), (0.86, 0.70, 0.22), (0.13, 0.13, 0.145), (0.015, 0.015, 0.015), (0.96, 0.80, 0.06), (0.92, 0.89, 0.80), (0.20, 0.20, 0.22)

# ---- Littelfuse 0451/0453 NANO2 (2410): 6.10 x 2.69 x 2.69, end caps 1.45 mm; pads at +-2.5
c = 0.03
write('Fuse_2410_Littelfuse0451', [
    box(-1.60, 1.60, -1.345, 1.345, 0.0, 2.69, IVORY, 0.2),
    box(-3.05, -1.60, -1.345 - c, 1.345 + c, -c, 2.69 + c, TIN, 0.6), box(1.60, 3.05, -1.345 - c, 1.345 + c, -c, 2.69 + c, TIN, 0.6),
    box(-0.9, 0.9, -0.35, 0.35, 2.69, 2.70, BLACK)])

# ---- Bourns SRP1265A-6R8M: 13.5 x 12.5 x 6.2, corner r ~1.0, lead-frame terminals (2.75 foot, wrap up 2.3), pads +-5.55
write('L_Bourns_SRP1265A', [
    prism(rrect(-6.75, 6.75, -6.25, 6.25, 1.0), 0.20, 6.2, MOLD, 0.15),
    box(-5.8, 5.8, -5.3, 5.3, 6.2, 6.22, (0.20, 0.20, 0.22), 0.3),
    box(4.00, 6.85, -2.5, 2.5, 0.0, 0.20, TIN, 0.6), box(6.65, 6.85, -2.5, 2.5, 0.0, 2.3, TIN, 0.6),
    box(-6.85, -4.00, -2.5, 2.5, 0.0, 0.20, TIN, 0.6), box(-6.85, -6.65, -2.5, 2.5, 0.0, 2.3, TIN, 0.6)])

# ---- Littelfuse 0456 NANO2 20-30 A: 10.08 x 3.05 x 3.05, end caps 1.70 mm; pads at +-4.675
c = 0.03
write('Fuse_4012_Littelfuse0456', [
    box(-3.34, 3.34, -1.525, 1.525, 0.0, 3.05, IVORY, 0.2),
    box(-5.04, -3.34, -1.525 - c, 1.525 + c, -c, 3.05 + c, TIN, 0.6), box(3.34, 5.04, -1.525 - c, 1.525 + c, -c, 3.05 + c, TIN, 0.6),
    box(-1.2, 1.2, -0.4, 0.4, 3.05, 3.06, BLACK)])

# ---- Shouhan CYA1265-6R8M molded inductor: 13.8 x 12.8 x 6.5 max, bottom terminals 3.8 x 2.5 wrap; fits the SRP1245A land (+-5.55)
write('L_CYA1265', [
    prism(rrect(-6.9, 6.9, -6.4, 6.4, 0.6), 0.10, 6.4, MOLD, 0.15),
    box(-6.0, 6.0, -5.5, 5.5, 6.4, 6.42, (0.22, 0.22, 0.24), 0.3),
    box(3.1, 6.95, -2.6, 2.6, 0.0, 0.10, TIN, 0.6), box(6.85, 6.95, -2.6, 2.6, 0.0, 2.5, TIN, 0.6),
    box(-6.95, -3.1, -2.6, 2.6, 0.0, 0.10, TIN, 0.6), box(-6.95, -6.85, -2.6, 2.6, 0.0, 2.5, TIN, 0.6)])

# ---- COILMX MTP2915 flat-wire inductor (datasheet: 28 x 27 x 16 mm max, D = 10 mm between terminals): black ferrite
# EE core (top + bottom plates, side legs on the +-y faces), flat copper winding visible on the open +-x faces,
# copper strap terminals bent under the body at pads 1/2 (+y side) and a mechanical tab at the -y corner.
FERRITE, COPPER, COPPER_D = (0.11, 0.11, 0.12), (0.84, 0.48, 0.22), (0.62, 0.33, 0.14)
mtp = [box(-13.9, 13.9, -13.4, 13.4, 0.6, 3.6, FERRITE, 0.25),            # bottom plate
       box(-13.9, 13.9, -13.4, 13.4, 12.6, 16.0, FERRITE, 0.25),          # top plate
       box(-13.9, 13.9, -13.4, -9.6, 3.6, 12.6, FERRITE, 0.25),           # outer legs (closed faces)
       box(-13.9, 13.9, 9.6, 13.4, 3.6, 12.6, FERRITE, 0.25),
       box(-5.5, 5.5, -5.5, 5.5, 3.6, 12.6, FERRITE, 0.25)]               # centre leg (hidden)
for k in range(6):                                                         # 6 flat-wire turns, 1.2 mm with 0.3 mm gaps
    z0 = 3.85 + k * 1.45
    mtp += [box(-13.6, -5.5, -9.4, 9.4, z0, z0 + 1.2, COPPER, 0.7), box(5.5, 13.6, -9.4, 9.4, z0, z0 + 1.2, COPPER, 0.7),
            box(-5.5, 5.5, -9.4, -5.5, z0, z0 + 1.2, COPPER_D, 0.5), box(-5.5, 5.5, 5.5, 9.4, z0, z0 + 1.2, COPPER_D, 0.5)]
for x in (-7.4, 7.4):                                                      # winding ends -> straps down the +y face -> feet
    mtp += [box(x - 2.2, x + 2.2, 13.4, 13.75, 0.0, 9.0, COPPER, 0.7), box(x - 2.4, x + 2.4, 9.2, 13.75, 0.0, 0.35, COPPER, 0.7)]
mtp += [box(5.0, 9.8, -13.75, -9.2, 0.0, 0.35, TIN, 0.6), box(5.2, 9.6, -13.75, -13.4, 0.0, 3.0, TIN, 0.6)]   # mech. tab
mtp += [box(-4.0, 4.0, -2.0, 2.0, 16.0, 16.02, (0.85, 0.85, 0.85), 0.3)]  # marking patch
write('L_COILMX_MTP2915', mtp)

# ---- AMASS XT60PW-M (plan from the footprint Fab outline = datasheet 15.5 x 18.2), 8.4 tall, contact axis 3.5 above PCB
plan = [(-4.15, -16.35), (11.35, -16.35), (11.35, -2.15), (7.35, 1.85), (-0.15, 1.85), (-4.15, -2.15)]
xt = [prism(plan, 0.0, 8.4, YEL, 0.3)]
for px in (0.0, 7.2):
    xt += [cyl_y(px, 3.5, -16.40, -16.30, 2.95, DARK, 0.0),       # dark socket opening on the mating face
           cyl_y(px, 3.5, -15.0, -4.0, 1.75, GOLD),               # 3.5 mm contact pin
           cyl_z(px, 0.0, -3.0, 3.5, 1.25, GOLD)]                 # solder tail through the PCB
write('AMASS_XT60PW-M_horizontal', xt)

# ---- Molex Mini-Fit Jr 5566 vertical header (39-28-10x3): body/cavities/latch/key from the Molex-derived Fab outline, 6.04 tall
NYLON, NYLON_IN = (0.07, 0.07, 0.075), (0.02, 0.02, 0.022)   # black housings (render); the BOM part 39-28-10x3 is natural (white) nylon
def minifit_d_cavities(n):
    """which cavities are D-shaped (two chamfered corners), read from KiCad's own footprint Fab layer"""
    import pcbnew
    f = pcbnew.FootprintLoad('/usr/share/kicad/footprints/Connector_Molex.pretty', 'Molex_Mini-Fit_Jr_5566-%02dA_2x%02d_P4.20mm_Vertical' % (2 * n, n))
    d = set()
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == 'PCB_SHAPE':
            s0, e0 = g.GetStart(), g.GetEnd()
            if s0.x != e0.x and s0.y != e0.y:
                x = (pcbnew.ToMM(s0.x) + pcbnew.ToMM(e0.x)) / 2; y = min(pcbnew.ToMM(s0.y), pcbnew.ToMM(e0.y))
                d.add((int(round(x / 4.2)), 0 if y < 1.5 else 1))
    return d
def minifit(ncols, H=12.8, floor=2.4):
    """Molex Mini-Fit Jr 5566 vertical header (39-28-10x3): natural nylon, 12.8 mm above the board (Molex/LCSC data),
    plan from KiCad's Fab outline: body x -2.7 .. 4.2(n-1)+2.7, y -2.25 .. 7.35, latch tab y 7.35 .. 8.75, key at pin-1 corner.
    Cavities 3.3 x 3.3 with the real polarisation (square or D with 0.83 mm chamfers), 1.0 mm tin pins, 3.5 mm tails."""
    xb0, xb1, yb0, yb1 = -2.7, 4.2 * (ncols - 1) + 2.7, -2.25, 7.35
    cav = [(4.2 * c - 1.65, 4.2 * c + 1.65, ya, yb) for c in range(ncols) for ya, yb in ((-1.0, 2.3), (3.2, 6.5))]
    xs = sorted({xb0, xb1} | {a for a, b, _, _ in cav} | {b for _, b, _, _ in cav})
    ys = sorted({yb0, yb1, -1.0, 2.3, 3.2, 6.5})
    parts = []
    for xa, xb in zip(xs, xs[1:]):
        for ya, yb in zip(ys, ys[1:]):
            inside = any(a <= xa + 1e-6 and xb <= b + 1e-6 and c <= ya + 1e-6 and yb <= d + 1e-6 for a, b, c, d in cav)
            parts.append(box(xa, xb, ya, yb, 0.0, floor if inside else H, NYLON_IN if inside else NYLON, 0.15))
    for c, r in minifit_d_cavities(ncols):           # D-shaped cavities: fill the two chamfered corners
        x = 4.2 * c; y = -1.0 if r == 0 else 3.2
        parts += [prism([(x - 1.65, y), (x - 0.82, y), (x - 1.65, y + 0.83)], floor, H, NYLON, 0.15),
                  prism([(x + 1.65, y), (x + 0.82, y), (x + 1.65, y + 0.83)], floor, H, NYLON, 0.15)]
    xl = 4.2 * (ncols - 1) / 2                                                    # latch: ramp on the 7.35 side
    parts += [box(xl - 1.7, xl + 1.7, yb1, yb1 + 0.5, 0.0, H, NYLON, 0.15),
              prism([(xl - 1.7, yb1 + 0.5), (xl + 1.7, yb1 + 0.5), (xl + 1.7, 8.75), (xl - 1.7, 8.75)], 6.5, 11.6, NYLON, 0.15),
              box(xl - 1.7, xl + 1.7, yb1 + 0.5, 8.0, 3.0, 6.5, NYLON, 0.15),
              box(-3.05, -2.7, -2.6, 0.25, 0.0, H - 2.5, NYLON, 0.15), box(-2.7, -0.2, -2.6, -2.25, 0.0, H - 2.5, NYLON, 0.15)]
    for c in range(ncols):
        for r in (0.0, 5.5):
            x = 4.2 * c
            parts += [box(x - 0.5, x + 0.5, r - 0.5, r + 0.5, -3.5, 9.8, TIN, 0.6),            # pin + tail
                      box(x - 0.9, x + 0.9, r - 0.9, r + 0.9, -0.05, 0.0, TIN, 0.6)]           # solder fillet hint
    return parts
write('Molex_MiniFitJr_5566-08A_2x04', minifit(4))
write('Molex_MiniFitJr_5566-06A_2x03', minifit(3))
write('Molex_MiniFitJr_5566-04A_2x02', minifit(2))
