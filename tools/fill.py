import pcbnew, sys
if len(sys.argv) < 2: sys.exit('usage: fill.py BOARD.kicad_pcb')
P = sys.argv[1]
b = pcbnew.LoadBoard(P)
b.BuildConnectivity()
f = pcbnew.ZONE_FILLER(b)
zs = pcbnew.ZONES()
for z in b.Zones(): zs.append(z)
print('zones', len(zs), flush=True)
f.Fill(zs)
b.Save(P)
print('filled', flush=True)
