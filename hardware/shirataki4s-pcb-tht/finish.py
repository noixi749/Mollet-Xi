# 配線のあと：GND のベタ（表・裏）、つなぎのビア、塗りつぶし、DRC
import sys, re
import numpy as np
import pcbnew
from place import W, H
sys.argv += []
src, dst = sys.argv[1], sys.argv[2]
OX, OY = 100.0, 100.0
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(src)
gnd = b.FindNet('GND')


def add_zone(layer):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNetCode(gnd.GetNetCode())
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in ((0, 0), (W, 0), (W, H), (0, H)):
        ol.Append(mm(OX + x), mm(OY + y))
    b.Add(z)
    return z


zf = add_zone(pcbnew.F_Cu)
zb = add_zone(pcbnew.B_Cu)

# つなぎのビア（GND）：表と裏の両方にベタが来る所に置く。router の格子で空きを確かめる
from router import Router, G, NX, NY, VIA_D, CLASS_CLR
r = Router(src)  # 線とビアもすでに入った基板
from scipy import ndimage
own = r.own
nc = gnd.GetNetCode()
ok = np.ones((NY, NX), bool)
for l in range(2):
    o = own[l]
    other = (o != 0) & (o != nc)  # -1 も含む（縁・アンテナ）
    d = ndimage.distance_transform_edt(~other) * G
    ok &= d > VIA_D / 2 + 0.5
ok &= ~r.smdpad
ok &= ~r.novia
hv = r.nets['COIL']
for l in range(2):
    ok &= ndimage.distance_transform_edt(own[l] != hv) * G > 2.0
added = []
step = int(6.0 / G)
for y in range(step // 2, NY, step):
    for x in range(step // 2, NX, step):
        # 近くで置ける所を探す
        win = ok[max(0, y - 8):y + 8, max(0, x - 8):x + 8]
        if win.any():
            yy, xx = np.argwhere(win)[0]
            cy, cx = max(0, y - 8) + yy, max(0, x - 8) + xx
            X, Y = float(OX + (cx + 0.5) * G), float(OY + (cy + 0.5) * G)
            # 置いた所のまわりは次から使わない
            ok[max(0, cy - 30):cy + 30, max(0, cx - 30):cx + 30] = False
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(X), mm(Y))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(0.3)); v.SetNetCode(nc)
            b.Add(v); added.append((X, Y))
print('stitch vias', len(added))

filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())
# 両面のベタにつながらなかった継ぎのビアは外す
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetCode() == nc and (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)) in set(added)]
rm = 0
for v in vias:
    p = v.GetPosition()
    if not (zf.GetFilledPolysList(pcbnew.F_Cu).Contains(p) and zb.GetFilledPolysList(pcbnew.B_Cu).Contains(p)):
        b.Remove(v); rm += 1
if rm:
    filler.Fill(b.Zones())
print('removed stitch vias', rm)
pcbnew.SaveBoard(dst, b)
b2 = pcbnew.LoadBoard(dst)
b2.BuildConnectivity()
print('unconnected', b2.GetConnectivity().GetUnconnectedCount(False))
pcbnew.WriteDRCReport(b2, dst.replace('.kicad_pcb', '.drc.txt'), pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open(dst.replace('.kicad_pcb', '.drc.txt')).read()
for line in txt.splitlines():
    if line.startswith('**') or line.startswith('['):
        pass
cnt = {}
for m in re.finditer(r'^\[(\w+)\]', txt, re.M):
    cnt[m.group(1)] = cnt.get(m.group(1), 0) + 1
print(cnt)
print('\n'.join([l for l in txt.splitlines() if l.startswith('**')]))
