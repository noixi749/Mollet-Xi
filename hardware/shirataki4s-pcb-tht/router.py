# 自前の配線（格子 A*）。python3 router.py 入力.kicad_pcb 出力.kicad_pcb
import sys, ctypes, math, time
import numpy as np
from scipy import ndimage
import pcbnew
from skimage.draw import polygon as skpoly

G = 0.1  # 格子 mm
OX, OY = 100.0, 100.0
from place import W, H, KEEPOUT
NX, NY = int(round(W / G)), int(round(H / G))
mm = pcbnew.FromMM

lib = ctypes.CDLL('astar.so')
lib.astar.restype = ctypes.c_int
u8p = np.ctypeslib.ndpointer(dtype=np.uint8, flags='C')
lib.astar.argtypes = [ctypes.c_int, ctypes.c_int, u8p, u8p, u8p, u8p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                      ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int, ctypes.c_int,
                      np.ctypeslib.ndpointer(dtype=np.int32, flags='C'), ctypes.c_int]

WIDTH = {'VBAT': 0.6, 'VIN12': 0.6, 'SW': 0.6, 'V5': 0.6, 'GND': 0.5,
         'V5S': 0.4, 'U2IN': 0.4, 'V3': 0.4, 'OUT1': 0.6, 'OUT2': 0.6}
CLASS_CLR = {'HV': 1.0, 'Power': 0.25, 'Default': 0.2}
VIA_D, VIA_DRILL = 0.6, 0.3


def cell(xmm, ymm):
    return int(round((xmm - OX) / G - 0.5)), int(round((ymm - OY) / G - 0.5))


class Router:
    def __init__(self, path):
        self.b = pcbnew.LoadBoard(path)
        b = self.b
        self.nets = {}
        for code, ni in b.GetNetsByNetcode().items():
            if code > 0:
                self.nets[ni.GetNetname()] = code
        self.cls = {name: b.FindNet(name).GetNetClassName() for name in self.nets}
        self.own = np.zeros((2, NY, NX), np.int16)
        self.smdpad = np.zeros((NY, NX), bool)  # ビアを置かない（パッドの上）
        self.novia = np.zeros((NY, NX), bool)   # 穴のそば（穴と穴のすき間）
        # 外形（0.3mm 内側まで）と角の丸み
        yy, xx = np.mgrid[0:NY, 0:NX]
        cx = (xx + 0.5) * G; cy = (yy + 0.5) * G
        m = 0.35; R0 = 2.0
        out = (cx < m) | (cy < m) | (cx > W - m) | (cy > H - m)
        for (ax, ay) in ((R0, R0), (W - R0, R0), (R0, H - R0), (W - R0, H - R0)):
            inx = (cx < R0 if ax == R0 else cx > W - R0) & (cy < R0 if ay == R0 else cy > H - R0)
            out |= inx & (np.hypot(cx - ax, cy - ay) > R0 - m)
        for (x0, y0, x1, y1) in KEEPOUT:
            out |= (cx > x0) & (cx < x1) & (cy > y0) & (cy < y1)
        self.own[:, out] = -1
        self.cx, self.cy = cx, cy
        # 穴（ネジ）
        self.pads = {}  # net -> list of (layers mask array idx list, cells)
        for fp in b.GetFootprints():
            for pad in fp.Pads():
                self.paint_pad(fp, pad)
        # 先に引いた線（コイル）
        for t in b.GetTracks():
            nc = t.GetNetCode()
            if t.GetClass() == 'PCB_VIA':
                p = t.GetPosition()
                rr, cc = self.disc_cells(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), 0.15 + 0.15 + 0.35)
                self.novia[rr, cc] = True
                self.paint_disc(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(t.GetWidth()) / 2, [0, 1], nc)
            else:
                s, e = t.GetStart(), t.GetEnd()
                l = 0 if t.GetLayer() == pcbnew.F_Cu else 1
                self.paint_seg(pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y),
                               pcbnew.ToMM(t.GetWidth()) / 2, [l], nc)
        self.new_tracks = []
        self.new_vias = []

    def paint_pad(self, fp, pad):
        nc = pad.GetNetCode()
        val = nc if nc > 0 else -2
        layers = []
        if pad.IsOnLayer(pcbnew.F_Cu): layers.append(0)
        if pad.IsOnLayer(pcbnew.B_Cu): layers.append(1)
        if pad.GetDrillSize().x > 0:
            p = pad.GetPosition()
            rr, cc = self.disc_cells(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(pad.GetDrillSize().x) / 2 + 0.15 + 0.35)
            self.novia[rr, cc] = True
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            p = pad.GetPosition(); r = pcbnew.ToMM(pad.GetDrillSize().x) / 2 + 0.6
            self.paint_disc(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), r, [0, 1], -1)
            return
        cells = None
        for l in layers:
            ps = pcbnew.SHAPE_POLY_SET()
            pad.TransformShapeToPolygon(ps, pcbnew.F_Cu if l == 0 else pcbnew.B_Cu, 0, mm(0.005))
            o = ps.Outline(0)
            xs = np.array([(pcbnew.ToMM(o.CPoint(i).x) - OX) / G - 0.5 for i in range(o.PointCount())])
            ys = np.array([(pcbnew.ToMM(o.CPoint(i).y) - OY) / G - 0.5 for i in range(o.PointCount())])
            rr, cc = skpoly(ys, xs, shape=(NY, NX))
            if len(rr) == 0:
                p = pad.GetPosition(); x, y = cell(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)); rr, cc = np.array([y]), np.array([x])
            self.own[l, rr, cc] = val
            cells = (rr, cc)
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                self.smdpad[rr, cc] = True
        if nc > 0:
            self.pads.setdefault(nc, []).append(dict(ref=fp.GetReference(), num=pad.GetNumber(), layers=layers, cells=cells,
                                                      pos=(pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y))))

    def disc_cells(self, x, y, r):
        cx, cy = (x - OX) / G - 0.5, (y - OY) / G - 0.5
        rc = r / G
        x0, x1 = max(0, int(cx - rc - 1)), min(NX, int(cx + rc + 2))
        y0, y1 = max(0, int(cy - rc - 1)), min(NY, int(cy + rc + 2))
        yy, xx = np.mgrid[y0:y1, x0:x1]
        m = (xx - cx) ** 2 + (yy - cy) ** 2 <= rc * rc
        return yy[m], xx[m]

    def paint_disc(self, x, y, r, layers, val):
        rr, cc = self.disc_cells(x, y, r)
        for l in layers:
            self.own[l, rr, cc] = val

    def seg_cells(self, x1, y1, x2, y2, r):
        ax, ay = (x1 - OX) / G - 0.5, (y1 - OY) / G - 0.5
        bx, by = (x2 - OX) / G - 0.5, (y2 - OY) / G - 0.5
        rc = r / G
        x0, xx1 = max(0, int(min(ax, bx) - rc - 1)), min(NX, int(max(ax, bx) + rc + 2))
        y0, yy1 = max(0, int(min(ay, by) - rc - 1)), min(NY, int(max(ay, by) + rc + 2))
        yy, xx = np.mgrid[y0:yy1, x0:xx1]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / L2, 0, 1) if L2 > 0 else np.zeros_like(xx, float)
        d2 = (xx - ax - t * dx) ** 2 + (yy - ay - t * dy) ** 2
        m = d2 <= rc * rc
        return yy[m], xx[m]

    def paint_seg(self, x1, y1, x2, y2, r, layers, val):
        rr, cc = self.seg_cells(x1, y1, x2, y2, r)
        for l in layers:
            # パッドは上書きしない（同じネットなら同じ）
            self.own[l, rr, cc] = np.where(self.own[l, rr, cc] == 0, val, self.own[l, rr, cc])

    def free_maps(self, nc, hw):
        name = self.netname(nc)
        clr = CLASS_CLR[self.cls[name]]
        eps = 0.75 * G
        fr = np.zeros((2, NY, NX), np.uint8)
        via = np.ones((NY, NX), bool)
        if not hasattr(self, 'clsof'):
            mx = max(self.nets.values()) + 1
            self.clsof = np.zeros(mx + 3, np.int8)  # 0 Default 1 Power 2 HV（-2 は Default）
            for n_, c_ in self.nets.items():
                self.clsof[c_] = {'Default': 0, 'Power': 1, 'HV': 2}[self.cls[n_]]
        CL = [CLASS_CLR['Default'], CLASS_CLR['Power'], CLASS_CLR['HV']]
        for l in range(2):
            o = self.own[l]
            other = (o != 0) & (o != nc) & (o != -1)
            k = np.where(o > 0, self.clsof[np.clip(o, 0, None)], 0)
            de = ndimage.distance_transform_edt(o != -1) * G
            ok = de > hw + 0.05
            okv = de > VIA_D / 2 + 0.1
            for ci in range(3):
                m = other & (k == ci)
                if not m.any():
                    continue
                d = ndimage.distance_transform_edt(~m) * G
                c = max(clr, CL[ci])
                ok &= d > hw + c + eps
                okv &= d > VIA_D / 2 + c + eps
            fr[l] = ok
            via &= okv
        via &= ~self.smdpad
        via &= ~self.novia
        return fr, via.astype(np.uint8)

    def netname(self, nc):
        for k, v in self.nets.items():
            if v == nc: return k

    def route_conn(self, nc, tree, dst, hw, bbox, bias_bottom=150, via_cost=250, max_expand=6_000_000):
        fr, via = self.free_maps(nc, hw)
        # 自分のネットの所（パッド・木）は通ってよい（線の幅ぶん他に近くても、そこは元から同じ銅）
        fr[tree] = 1
        fr[dst] = 1
        src = np.ascontiguousarray(tree.astype(np.uint8))
        d = np.ascontiguousarray(dst.astype(np.uint8))
        out = np.zeros(3 * 200000, np.int32)
        lm = (ctypes.c_int * 2)(100, bias_bottom)
        n = lib.astar(NX, NY, np.ascontiguousarray(fr), np.ascontiguousarray(via), src, d, bbox[0], bbox[1], bbox[2], bbox[3],
                      lm, via_cost, 6, max_expand, out, 200000)
        if n <= 0:
            return None
        return out[:3 * n].reshape(-1, 3)[::-1]  # 木 → 行き先

    def commit(self, nc, path, hw, tree):
        # 経路を線分にまとめる
        segs = []; vias = []
        i = 0
        pts = [(int(p[0]), int(p[1]), int(p[2])) for p in path]
        start = 0
        for k in range(1, len(pts) + 1):
            end_run = k == len(pts) or pts[k][0] != pts[start][0]
            if end_run:
                run = pts[start:k]
                # 方向が変わるところで切る
                verts = [run[0]]
                for j in range(1, len(run) - 1):
                    d1 = (run[j][1] - run[j - 1][1], run[j][2] - run[j - 1][2])
                    d2 = (run[j + 1][1] - run[j][1], run[j + 1][2] - run[j][2])
                    if d1 != d2: verts.append(run[j])
                if len(run) > 1: verts.append(run[-1])
                for j in range(len(verts) - 1):
                    segs.append((verts[j][0], verts[j][1], verts[j][2], verts[j + 1][1], verts[j + 1][2]))
                if k < len(pts):
                    vias.append((pts[k][1], pts[k][2]))
                start = k
        X = lambda c: OX + (c + 0.5) * G
        Y = lambda c: OY + (c + 0.5) * G
        for (l, x1, y1, x2, y2) in segs:
            self.paint_seg(X(x1), Y(y1), X(x2), Y(y2), hw, [l], nc)
            rr, cc = self.seg_cells(X(x1), Y(y1), X(x2), Y(y2), max(hw - 0.05, 0.05))
            tree[l, rr, cc] = True
            self.new_tracks.append((nc, l, X(x1), Y(y1), X(x2), Y(y2), 2 * hw))
        for (x, y) in vias:
            self.paint_disc(X(x), Y(y), VIA_D / 2, [0, 1], nc)
            rr, cc = self.disc_cells(X(x), Y(y), 0.15 + 0.15 + 0.35)
            self.novia[rr, cc] = True
            rr, cc = self.disc_cells(X(x), Y(y), VIA_D / 2 - 0.05)
            tree[:, rr, cc] = True
            self.new_vias.append((nc, X(x), Y(y)))

    def pad_mask(self, pd):
        m = np.zeros((2, NY, NX), bool)
        rr, cc = pd['cells']
        for l in pd['layers']:
            m[l, rr, cc] = True
        return m

    def route_net(self, name, log, **kw):
        nc = self.nets[name]
        pads = self.pads.get(nc, [])
        if len(pads) < 2:
            return 0
        hw = WIDTH.get(name, 0.25) / 2
        # つなぐ順：最小全域木（Prim）
        P = np.array([p['pos'] for p in pads])
        inT = [0]; order = []
        best = np.hypot(*(P - P[0]).T); best[0] = np.inf; frm = np.zeros(len(P), int)
        while len(inT) < len(P):
            j = int(np.argmin(np.where(np.isin(np.arange(len(P)), inT), np.inf, best)))
            order.append(j); inT.append(j)
            d = np.hypot(*(P - P[j]).T)
            upd = d < best; best = np.where(upd, d, best)
        tree = self.pad_mask(pads[0])
        # 同じネットで最初からつながっている銅（先に引いた線など）
        fails = 0
        for j in order:
            dst = self.pad_mask(pads[j])
            if (tree & dst).any():
                tree |= dst; continue
            rr, cc = pads[j]['cells']
            bbox = (int(cc.min()), int(rr.min()), int(cc.max()), int(rr.max()))
            path = self.route_conn(nc, tree, dst, hw, bbox, **kw)
            if path is None:
                log.append(f'失敗 {name} → {pads[j]["ref"]}.{pads[j]["num"]}')
                fails += 1
                continue
            self.commit(nc, path, hw, tree)
            tree |= dst
        return fails

    def apply(self, out_path):
        b = self.b
        for (nc, l, x1, y1, x2, y2, w) in self.new_tracks:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1))); t.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
            t.SetWidth(mm(w)); t.SetLayer(pcbnew.F_Cu if l == 0 else pcbnew.B_Cu); t.SetNetCode(nc)
            b.Add(t)
        for (nc, x, y) in self.new_vias:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNetCode(nc)
            b.Add(v)
        pcbnew.SaveBoard(out_path, b)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    r = Router(src)
    order = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else None
    names = list(r.nets)
    first = ['SW', 'CB', 'FB', 'SHDN', 'VIN12', 'VBAT', 'V5', 'U2IN', 'V5S', 'GATE', 'GATE_D', 'Q1B', 'Q1C', 'Q2B']
    rest = [n for n in names if n not in first and n not in ('GND', 'COIL')]
    # 短い順
    def span(n):
        ps = r.pads.get(r.nets[n], [])
        if len(ps) < 2: return 0
        P = np.array([p['pos'] for p in ps]); return (P.max(0) - P.min(0)).sum()
    rest.sort(key=span)
    first = [f for f in first if f in r.nets]
    seq = order or (first + rest + ['GND'])
    log = []
    t0 = time.time()
    for n in seq:
        f = r.route_net(n, log)
        print(f'{n:10s} {"OK" if f == 0 else "失敗 " + str(f)}  {time.time() - t0:.0f}s', flush=True)
    print('\n'.join(log))
    r.apply(dst)
    print('tracks', len(r.new_tracks), 'vias', len(r.new_vias))
