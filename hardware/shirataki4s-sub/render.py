# サブ基板の図（部品面・裏）を SVG で作る
import math
import layout as L

P = 27            # 穴の間隔（px）
OX, OY = 46, 46   # 1 番の穴の中心までの余白
FONT_J = '"BIZ UDPGothic","Noto Sans CJK JP",sans-serif'
FONT_N = '"Sofia Sans Condensed","Arial Narrow","Noto Sans CJK JP",sans-serif'
INK = "#16181b"
MUT = "#59626b"
KIND_COL = {"esp": "#2563c9", "pwr": "#c62828", "car": "#e07b00"}
NET_COL = {"5V": "#d32f2f", "GND": "#16181b", "3V3": "#2563c9"}
SIG_COL = "#8a5a00"

RCODE = {"10kΩ": ["#7a4a1e", INK, "#f08a00"], "100kΩ": ["#7a4a1e", INK, "#f2d100"], "1kΩ": ["#7a4a1e", INK, "#d32f2f"],
         "4.7kΩ": ["#f2d100", "#7b3fc4", "#d32f2f"], "1MΩ": ["#7a4a1e", INK, "#2e9d3a"], "2.2kΩ": ["#d32f2f", "#d32f2f", "#d32f2f"],
         "22kΩ": ["#d32f2f", "#d32f2f", "#f08a00"], "100Ω": ["#7a4a1e", INK, "#7a4a1e"]}
RTXT = {"10kΩ": "茶 黒 橙", "100kΩ": "茶 黒 黄", "1kΩ": "茶 黒 赤", "4.7kΩ": "黄 紫 赤", "1MΩ": "茶 黒 緑",
        "2.2kΩ": "赤 赤 赤", "22kΩ": "赤 赤 橙", "100Ω": "茶 黒 茶"}


# 名前の位置：部品の真ん中からの ずれ（穴の数）、寄せ方、1 行か 2 行か
LAB = {"R2": (-0.55, 0, "end"), "R3": (0.55, 0, "start"), "C1": (0.6, 0, "start"), "R4": (-0.55, 0, "end"),
       "U1": None, "R5": (2.55, 0.05, "start", 1), "R1": (2.55, 0.05, "start", 1), "D1": (0.55, 0, "start"), "D2": (-0.55, 0, "end"),
       "Q2": None, "Q1": None, "R9": (0.55, 0, "start"), "R10": (-0.55, 0, "end"), "R8": (0.55, 0, "start"), "R11": (-0.55, 0, "end"),
       "R7": (0.55, 0, "start"), "R6": (0.55, -0.85, "start"), "R14": (-0.55, 0, "end"), "C2": (-0.6, 0.95, "end"), "R15": (0.55, 0, "start"),
       "R12": (0.55, 0, "start"), "R13": (0.55, 0, "start"), "R16": (0.55, 0, "start"), "R17": (0.55, 0, "start"), "C3": (0.6, 0, "start")}
HALO = 'paint-order="stroke" stroke="#e6eddc" stroke-width="4" stroke-linejoin="round"'


def t(x, y, s, size=13, col=INK, anchor="middle", w=700, font=FONT_N, extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{col}" font-weight="{w}" font-family=\'{font}\' {extra}>{s}</text>'


def xy(h, mirror=False):
    c, r = h
    if mirror:
        c = L.COLS + 1 - c
    return OX + (c - 1) * P, OY + r * P


def board(mirror=False):
    W = OX * 2 + (L.COLS - 1) * P
    Hh = OY * 2 + (L.ROWS - 1) * P
    o = [f'<rect x="{OX-20}" y="{OY-20}" width="{(L.COLS-1)*P+40}" height="{(L.ROWS-1)*P+40}" rx="8" fill="#e6eddc" stroke="#9fb08f" stroke-width="2"/>']
    for c in range(1, L.COLS + 1):
        x, _ = xy((c, 0), mirror)
        o.append(t(x, OY - 26, str(c), 12, MUT))
    for r in range(L.ROWS):
        _, y = xy((1, r))
        o.append(t(OX - 32, y + 4.5, L.RL[r], 13, MUT, font=FONT_J))
        o.append(t(OX + (L.COLS - 1) * P + 32, y + 4.5, L.RL[r], 13, MUT, font=FONT_J))
    for c in range(1, L.COLS + 1):
        for r in range(L.ROWS):
            x, y = xy((c, r))
            o.append(f'<circle cx="{x}" cy="{y}" r="5.2" fill="#d7a36a" stroke="#b07a3e" stroke-width="1"/><circle cx="{x}" cy="{y}" r="2.2" fill="#fff"/>')
    return W, Hh, o


def lead(a, b, col="#8a9097", w=2.6):
    return f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'


def axial(p, mirror=False):
    """抵抗・ダイオード・コンデンサ（2 本足）"""
    o = []
    ks = list(p["pins"].keys())
    h1, h2 = L.H(p["pins"][ks[0]]), L.H(p["pins"][ks[1]])
    a, b = xy(h1, mirror), xy(h2, mirror)
    vert = abs(a[0] - b[0]) < 1
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    o.append(lead(a, b))
    ang = math.degrees(math.atan2(dy, dx))
    k = p["kind"]
    if k == "R":
        blen = min(ln - 18, 2.35 * P)
        o.append(f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({ang:.1f})">')
        o.append(f'<rect x="{-blen/2:.1f}" y="-7.5" width="{blen:.1f}" height="15" rx="7" fill="#e9d6a8" stroke="#a88e57" stroke-width="1.2"/>')
        bands = RCODE[p["val"]]
        xs = [-blen / 2 + blen * f for f in (0.2, 0.36, 0.52)]
        for x0, col in zip(xs, bands):
            o.append(f'<rect x="{x0-2.6:.1f}" y="-7.5" width="5.2" height="15" fill="{col}"/>')
        o.append(f'<rect x="{-blen/2+blen*0.8-2.6:.1f}" y="-7.5" width="5.2" height="15" fill="#c9a227"/>')
        o.append('</g>')
    elif k == "D":
        blen = min(ln - 18, 1.6 * P)
        kpos = 1 if ks[1] == "K" else -1  # K の側
        glass = "#e5793b" if p["val"] == "1N4148" else "#d9a441"
        o.append(f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({ang:.1f})">')
        o.append(f'<rect x="{-blen/2:.1f}" y="-6" width="{blen:.1f}" height="12" rx="5" fill="{glass}" stroke="#8a3d12" stroke-width="1"/>')
        bx = kpos * (blen / 2 - 5)
        o.append(f'<rect x="{bx-3:.1f}" y="-6" width="6" height="12" fill="{INK}"/>')
        o.append('</g>')
    elif k == "C":
        o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="#e3a72f" stroke="#8a6110" stroke-width="1.3"/>')
        o.append(t(cx, cy + 4, "104", 9.5, "#4a3505"))
    for hv in (a, b):
        o.append(f'<circle cx="{hv[0]:.1f}" cy="{hv[1]:.1f}" r="3.6" fill="#b9bfc6" stroke="#6b737b"/>')
    # 名前
    if not mirror:
        lb = LAB[p["id"]]
        lx, ly, anc = cx + lb[0] * P, cy + lb[1] * P, lb[2]
        if len(lb) > 3:
            o.append(t(lx, ly + 5, f'{p["id"]} <tspan fill="{MUT}" font-weight="400">{p["val"]}</tspan>', 13.5, INK, anc, extra=HALO))
        else:
            o.append(t(lx, ly - 2, p["id"], 13.5, INK, anc, extra=HALO))
            o.append(t(lx, ly + 13, p["val"], 11.5, MUT, anc, 400, extra=HALO))
    return o


def to92(p, mirror=False):
    o = []
    hs = [xy(L.H(p["pins"][k]), mirror) for k in ("E", "C", "B")]
    cx = sum(h[0] for h in hs) / 3
    cy = hs[0][1]
    # 平らな面を下（手前）に
    o.append(f'<path d="M{cx-33:.1f},{cy+9:.1f} L{cx+33:.1f},{cy+9:.1f} A33,33 0 0 0 {cx-33:.1f},{cy+9:.1f} Z" fill="#2b2e33" stroke="#000" stroke-width="1"/>')
    for k, h in zip(("E", "C", "B"), hs):
        o.append(f'<circle cx="{h[0]:.1f}" cy="{h[1]:.1f}" r="3.6" fill="#b9bfc6" stroke="#6b737b"/>')
        o.append(t(h[0] + (0 if k == "C" else (5 if (k == "E") != mirror else -5)), h[1] - 9, k, 11, "#fff"))
    if not mirror:
        if p["id"] == "Q2":
            o.append(t(cx, cy - 36, f'Q2 <tspan fill="{MUT}" font-weight="400">2SA1015</tspan>', 13.5, INK, extra=HALO))
        else:
            o.append(t(cx + 1.6 * P, cy + P + 5, f'Q1 <tspan fill="{MUT}" font-weight="400">2SC1815</tspan>', 13.5, INK, "start", extra=HALO))
    return o


def dip(p, mirror=False):
    o = []
    ph = {k: xy(L.H(v), mirror) for k, v in p["pins"].items()}
    xs = [h[0] for h in ph.values()]
    ys = [h[1] for h in ph.values()]
    x0, x1, y0, y1 = min(xs) - 13, max(xs) + 13, min(ys) + 8, max(ys) - 8
    o.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" rx="3" fill="#202225"/>')
    nx = x0 if not mirror else x1
    o.append(f'<path d="M{nx:.1f},{(y0+y1)/2-9:.1f} A9,9 0 0 {1 if not mirror else 0} {nx:.1f},{(y0+y1)/2+9:.1f}" fill="#e6eddc"/>')
    p1 = ph["1"]
    o.append(f'<circle cx="{p1[0]:.1f}" cy="{y1-9:.1f}" r="3" fill="#cfd3d8"/>')
    o.append(t((x0 + x1) / 2, (y0 + y1) / 2 + 5, p["val"], 14, "#fff"))
    for k, h in ph.items():
        o.append(f'<circle cx="{h[0]:.1f}" cy="{h[1]:.1f}" r="3.6" fill="#b9bfc6" stroke="#6b737b"/>')
        dy = -10 if h[1] < (y0 + y1) / 2 else 18
        o.append(t(h[0], h[1] + dy, k, 11, INK))
    if not mirror:
        o.append(t(x0 - 8, (y0 + y1) / 2 + 5, p["id"], 13.5, INK, "end", extra=HALO))
    return o


def attach_mark(n, hv, kind, mirror=False):
    x, y = xy(L.H(hv), mirror)
    col = KIND_COL[kind]
    return [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11.5" fill="{col}" stroke="#fff" stroke-width="2"/>', t(x, y + 4.8, str(n), 13.5, "#fff")]


def front():
    W, Hh, o = board(False)
    for p in L.PARTS:
        k = p["kind"]
        o += axial(p) if k in "RDC" else to92(p) if k == "Q" else dip(p)
    for n, hv, _, kind, _ in L.ATTACH:
        o += attach_mark(n, hv, kind)
    return W, Hh, o


def net_of_hole():
    errs, gn, f, ph = L.check()
    return lambda h: gn.get(f(h))


def back():
    W, Hh, o = board(True)
    nh = net_of_hole()
    # 裸線（役目の色。実物はどれも裸線）
    for a, b in L.BARE:
        ha, hb = L.H(a), L.H(b)
        net = nh(ha)
        col = NET_COL.get(net, SIG_COL)
        pa, pb = xy(ha, True), xy(hb, True)
        o.append(lead(pa, pb, "#c9ced4", 8.5))
        o.append(lead(pa, pb, col, 4.2))
    # ジャンパ（被ふく線）
    for a, b, net in L.JUMP:
        pa, pb = xy(L.H(a), True), xy(L.H(b), True)
        midx = (pa[0] + pb[0]) / 2
        cy = min(pa[1], pb[1]) - 34
        o.append(f'<path d="M{pa[0]:.1f},{pa[1]:.1f} C{pa[0]:.1f},{cy:.1f} {pb[0]:.1f},{cy:.1f} {pb[0]:.1f},{pb[1]:.1f}" fill="none" stroke="#fff" stroke-width="8" stroke-dasharray="1 0"/>')
        o.append(f'<path d="M{pa[0]:.1f},{pa[1]:.1f} C{pa[0]:.1f},{cy:.1f} {pb[0]:.1f},{cy:.1f} {pb[0]:.1f},{pb[1]:.1f}" fill="none" stroke="{NET_COL[net]}" stroke-width="4.5" stroke-dasharray="10 5"/>')
        o.append(t(midx, cy + 18, "被ふく線（3V3）", 12.5, NET_COL[net], font=FONT_J))
    # 足のはんだ
    for p in L.PARTS:
        for pn, hv in p["pins"].items():
            x, y = xy(L.H(hv), True)
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.6" fill="#c9ced4" stroke="#6b737b" stroke-width="1.2"/>')
    for n, hv, _, kind, _ in L.ATTACH:
        o += attach_mark(n, hv, kind, True)
    # 名前（裏から見た位置）
    lab = {"5V": ("a", 2), "GND": ("r", 1)}
    return W, Hh, o


def svg(W, Hh, o, label):
    return f'<svg viewBox="0 0 {W} {Hh}" width="{W}" height="{Hh}" role="img" aria-label="{label}">' + "".join(o) + "</svg>"


if __name__ == "__main__":
    W, Hh, o = front()
    open("front.svg", "w").write(svg(W, Hh, o, "サブ基板の部品面"))
    W, Hh, o = back()
    open("back.svg", "w").write(svg(W, Hh, o, "サブ基板の裏（はんだ面）"))
    print("ok")
