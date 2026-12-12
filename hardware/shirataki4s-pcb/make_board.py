# 基板を作る（部品・つながり・外形・文字）。配線は freerouting に任せる
import json, os, sys
import pcbnew
from parts import P, NETS, check
from place import POS, W, H, COIL_PATH, COIL_W, KEEPOUT

OX, OY = 100.0, 100.0
LIB = '/usr/share/kicad/footprints/'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'shirataki4s.kicad_pcb'
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


check()
board = pcbnew.NewBoard(OUT)
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)

# つながり
netobj = {}
for name in NETS:
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    netobj[name] = ni
pin2net = {}
for net, pins in NETS.items():
    for r, p in pins:
        pin2net[(r, p)] = net

# 部品
fps = {}
for ref, d in P.items():
    lib, name = d['fp'].split(':')
    fp = pcbnew.FootprintLoad(LIB + lib + '.pretty', name)
    assert fp, d['fp']
    fp.SetReference(ref)
    fp.SetValue(d['val'] if d['val'].isascii() else ref)
    x, y, rot = POS[ref]
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(rot)
    if not d['jlc']:
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
    # 文字は小さく
    for t in (fp.Reference(), fp.Value()):
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        t.SetTextThickness(mm(0.13))
    fp.Value().SetVisible(False)
    # シルクの記号：自分で付ける大物だけ出す（細かい部品は JLC が付けるので出さない）
    if not (ref in ('J1', 'J2', 'Q3', 'U1', 'U2', 'U3') ):
        fp.Reference().SetVisible(False)
    board.Add(fp)
    fps[ref] = fp
    if ref == 'Q3':  # 足と足のすき間を広げる（コイルの高い電圧）
        for pad in fp.Pads():
            pad.SetShape(pcbnew.PAD_SHAPE_OVAL)
            pad.SetSize(pcbnew.VECTOR2I(mm(1.5), mm(2.6)))
    for pad in fp.Pads():
        net = pin2net.get((ref, pad.GetNumber()))
        if net:
            pad.SetNet(netobj[net])

# つながっていない足の確認（つなぐ予定の足が全部あるか）
for (r, p), net in pin2net.items():
    assert any(pad.GetNumber() == p for pad in fps[r].Pads()), (r, p)

# 外形（角を丸める）
R0 = 2.0


def edge_line(a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)


def edge_arc(c, start, mid, end):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(V(*start), V(*mid), V(*end))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
    board.Add(s)


import math
k = R0 * (1 - math.sqrt(0.5))
edge_line((R0, 0), (W - R0, 0)); edge_line((W, R0), (W, H - R0)); edge_line((W - R0, H), (R0, H)); edge_line((0, H - R0), (0, R0))
edge_arc(None, (W - R0, 0), (W - k, k), (W, R0))
edge_arc(None, (W, H - R0), (W - k, H - k), (W - R0, H))
edge_arc(None, (R0, H), (k, H - k), (0, H - R0))
edge_arc(None, (0, R0), (k, k), (R0, 0))

# アンテナの下は銅なし
for (x0, y0, x1, y1) in KEEPOUT:
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)

# コイルの線（先に引いて固定）
for i in range(len(COIL_PATH) - 1):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(*COIL_PATH[i])); t.SetEnd(V(*COIL_PATH[i + 1]))
    t.SetWidth(mm(COIL_W[i])); t.SetLayer(pcbnew.F_Cu); t.SetNet(netobj['COIL']); t.SetLocked(True)
    board.Add(t)
    # 裏にも同じ線（電流を分ける）
    if i >= 1:
        t2 = pcbnew.PCB_TRACK(board)
        t2.SetStart(V(*COIL_PATH[i])); t2.SetEnd(V(*COIL_PATH[i + 1]))
        t2.SetWidth(mm(COIL_W[i])); t2.SetLayer(pcbnew.B_Cu); t2.SetNet(netobj['COIL']); t2.SetLocked(True)
        board.Add(t2)
for (x, y) in (COIL_PATH[1], COIL_PATH[2], COIL_PATH[3], COIL_PATH[4]):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y)); v.SetWidth(mm(1.0)); v.SetDrill(mm(0.5)); v.SetNet(netobj['COIL']); v.SetLocked(True)
    board.Add(v)


# 文字（シルク）
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, bold=False, just='c'):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(max(0.13, size * (0.2 if bold else 0.15))))
    t.SetTextAngleDegrees(rot)
    if just == 'l':
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    elif just == 'r':
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    board.Add(t)


def silk_line(a, b, w=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetLayer(pcbnew.F_SilkS); s.SetWidth(mm(w))
    board.Add(s)


exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'silk.py'), encoding='utf-8').read())

pcbnew.SaveBoard(OUT, board)
print('saved', OUT, len(fps), 'footprints')
