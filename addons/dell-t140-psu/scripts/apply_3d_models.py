# Re-attach the 3D models to F1 F2 L1 J1 J4 J5 U1.  Close KiCad (save first!), then run:  python3 scripts/apply_3d_models.py dell-t140-psu.kicad_pcb
# Needs the pcbnew Python module (comes with KiCad).  Models live in lib/3dmodels at the repo root.
import sys, pcbnew
board_path = sys.argv[1]
M = {
 'F1': '${KIPRJMOD}/../../lib/3dmodels/Fuse_4012_Littelfuse0456.wrl',
 'F2': '${KIPRJMOD}/../../lib/3dmodels/Fuse_2410_Littelfuse0451.wrl',
 'L1': '${KIPRJMOD}/../../lib/3dmodels/L_CYA1265.wrl',
 'J1': '${KIPRJMOD}/../../lib/3dmodels/AMASS_XT60PW-M_horizontal.wrl',
 'J4': '${KIPRJMOD}/../../lib/3dmodels/Molex_MiniFitJr_5566-08A_2x04.wrl',
 'J5': '${KIPRJMOD}/../../lib/3dmodels/Molex_MiniFitJr_5566-04A_2x02.wrl',
 'U1': '${KICAD9_3DMODEL_DIR}/Package_SO.3dshapes/HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP3.4x9.5mm.step',
}
b = pcbnew.LoadBoard(board_path)
n = 0
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r in M:
        fp.Models().clear()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = M[r]
        m.m_Scale = pcbnew.VECTOR3D(1, 1, 1); m.m_Rotation = pcbnew.VECTOR3D(0, 0, 0); m.m_Offset = pcbnew.VECTOR3D(0, 0, 0)
        m.m_Show = True; m.m_Opacity = 1.0
        fp.Models().push_back(m); n += 1
b.Save(board_path)
print('models set on', n, 'footprints')
