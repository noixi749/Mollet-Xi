# 作り方 PDF 用の図：段階ごとの部品面・裏、基本のわざの図
import layout as L
import render as R
from render import t, FONT_J, FONT_N, INK, MUT, P, xy, HALO

PID = {p["id"]: p for p in L.PARTS}
FADE = 0.28


def _draw_part(p):
    k = p["kind"]
    if k in "RDC":
        return R.axial(p)
    if k == "U":
        return R.dip(p)
    if k == "H":
        return R.header(p)
    if k == "J":
        return R.terminal(p)
    if k == "E":
        return R.ecap(p)
    return []


def _esp_place():
    """ESP32 が来る所（まだヘッダを付けていない時の目印）"""
    ta = xy(L.H("a10"))
    x0 = xy(L.H("k10"))[0] - 13
    x1 = xy(L.H("k24"))[0] + 13
    ex0, ex1 = x0 - 5.2 * P, x1 + 0.6 * P
    ey0, ey1 = ta[1] - 0.55 * P, xy(L.H("k10"))[1] + 0.55 * P
    return [f'<rect x="{ex0:.1f}" y="{ey0:.1f}" width="{ex1-ex0:.1f}" height="{ey1-ey0:.1f}" rx="10" fill="none" stroke="#2563c9" stroke-width="2" stroke-dasharray="9 6" opacity="0.55"/>',
            t(xy(L.H("e14"))[0], ta[1] + 4.15 * P, "ESP32 が来る所（あとで）", 15, "#2563c9", font=FONT_J, extra=HALO)]


def front_stage(done=(), new=(), attaches=False, esp_hint=True, rings=True):
    """done＝もう付けた部品（うすく）、new＝今付ける部品（こく）"""
    W, Hh, o = R.board(False)
    if esp_hint and "ESP" not in done and "ESP" not in new:
        o += _esp_place()
    ids = [i for i in ("ESP", "D5", "C4", "U1", "R1", "D1", "R2", "R3", "R4", "R5", "R6", "C1") if i in done or i in new]
    ids.sort(key=lambda i: 0 if i == "ESP" else 1)
    for i in ids:
        g = _draw_part(PID[i])
        if i in new:
            o += g
        else:
            o.append(f'<g opacity="{FADE}">' + "".join(g) + "</g>")
    # 今付ける部品の穴に赤い輪
    for i in (new if rings else ()):
        if i == "ESP":
            continue
        for hv in PID[i]["pins"].values():
            x, y = xy(L.H(hv))
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="none" stroke="#d3361b" stroke-width="2.6"/>')
    if attaches:
        for n, hv, _, kind, _ in L.ATTACH:
            o += R.attach_mark(n, hv, kind)
    return W, Hh, o


def back_stage(done=(), new=(), jump=False, jump_new=False, attaches=False):
    """done・new は BARE の何番目か。うすい線＝もう張った線"""
    W, Hh, o = R.board(True)
    nh = R.net_of_hole()
    for idx, (a, b) in enumerate(L.BARE):
        if idx not in done and idx not in new:
            continue
        ha, hb = L.H(a), L.H(b)
        col = R.NET_COL.get(nh(ha), R.SIG_COL)
        pa, pb = xy(ha, True), xy(hb, True)
        op = "" if idx in new else f' opacity="{FADE}"'
        o.append(f'<g{op}>' + R.lead(pa, pb, "#c9ced4", 8.5) + R.lead(pa, pb, col, 4.2) + "</g>")
    if jump:
        for a, b, net in L.JUMP:
            pa, pb = xy(L.H(a), True), xy(L.H(b), True)
            op = "" if jump_new else f' opacity="{FADE}"'
            d, lx, ly = R.jpath(pa, pb)
            o.append(f'<g{op}><path d="{d}" fill="none" stroke="#fff" stroke-width="8" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="{R.NET_COL[net]}" stroke-width="4.5" stroke-dasharray="10 5" stroke-linejoin="round"/>'
                     + t(lx, ly, f"被ふく線（{net}）", 12.5, R.NET_COL[net], font=FONT_J, extra=HALO) + "</g>")
    for p in L.PARTS:
        for pn, hv in p["pins"].items():
            x, y = xy(L.H(hv), True)
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.6" fill="#c9ced4" stroke="#6b737b" stroke-width="1.2"/>')
    for c in range(10, 25):
        x, y = xy(L.H(f"b{c}"), True)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.2" fill="none" stroke="#6b737b" stroke-width="1.4" stroke-dasharray="3 2.5"/>')
    # 今張る線の端に赤い輪
    for idx in new:
        a, b = L.BARE[idx]
        for hv in (a, b):
            x, y = xy(L.H(hv), True)
            o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9.5" fill="none" stroke="#d3361b" stroke-width="2.6"/>')
    if jump_new:
        for a, b, _ in L.JUMP:
            for hv in (a, b):
                x, y = xy(L.H(hv), True)
                o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9.5" fill="none" stroke="#d3361b" stroke-width="2.6"/>')
    if attaches:
        for n, hv, _, kind, _ in L.ATTACH:
            o += R.attach_mark(n, hv, kind, True)
    return W, Hh, o


def svg(W, H, o, label):
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">' + "".join(o) + "</svg>"


# ---------------- 基本のわざの図 ----------------
RED = "#d3361b"


def fig_grid():
    """穴の番地の読み方"""
    o = []
    P2 = 34
    ox, oy = 70, 56
    cols, rows = 8, 6
    o.append(f'<rect x="{ox-24}" y="{oy-24}" width="{(cols-1)*P2+48}" height="{(rows-1)*P2+48}" rx="8" fill="#e6eddc" stroke="#9fb08f" stroke-width="2"/>')
    for c in range(cols):
        o.append(t(ox + c * P2, oy - 32, str(c + 1), 15, MUT))
    for r in range(rows):
        o.append(t(ox - 40, oy + r * P2 + 5, "abcdef"[r], 15, MUT, font=FONT_J))
        for c in range(cols):
            x, y = ox + c * P2, oy + r * P2
            hit = (r == 3 and c == 4)
            o.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{"#d3361b" if hit else "#d7a36a"}" stroke="#b07a3e"/><circle cx="{x}" cy="{y}" r="2.6" fill="#fff"/>')
    x, y = ox + 4 * P2, oy + 3 * P2
    o.append(f'<line x1="{x}" y1="{oy-14}" x2="{x}" y2="{y-12}" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>')
    o.append(f'<line x1="{ox-14}" y1="{y}" x2="{x-12}" y2="{y}" stroke="{RED}" stroke-width="2" stroke-dasharray="4 3"/>')
    o.append(t(ox + (cols - 1) * P2 + 50, oy + 2 * P2, "行（よこの並び）＝ a〜r", 16, INK, "start", 700, FONT_J))
    o.append(t(ox + (cols - 1) * P2 + 50, oy + 2 * P2 + 28, "列（たての並び）＝ 1〜24", 16, INK, "start", 700, FONT_J))
    o.append(t(ox + (cols - 1) * P2 + 50, oy + 2 * P2 + 70, "赤い穴は「d5」", 18, RED, "start", 700, FONT_J))
    o.append(t(ox + (cols - 1) * P2 + 50, oy + 2 * P2 + 96, "（d 行の 5 列目）", 15, MUT, "start", 400, FONT_J))
    return svg(640, 260, o, "穴の番地の読み方")


def _resistor(x, y, bands, w=150):
    """5 本線の抵抗：青い体に 4 本の色、少し離れて茶（誤差 1%）"""
    o = [f'<line x1="{x-30}" y1="{y}" x2="{x+w+30}" y2="{y}" stroke="#8a9097" stroke-width="3"/>',
         f'<rect x="{x}" y="{y-16}" width="{w}" height="32" rx="15" fill="#9fc3e6" stroke="#5f86ad" stroke-width="1.5"/>']
    for i, col in enumerate(bands):
        o.append(f'<rect x="{x + w*(0.17+0.13*i) - 5:.1f}" y="{y-16}" width="10" height="32" fill="{col}"/>')
    o.append(f'<rect x="{x + w*0.82 - 5:.1f}" y="{y-16}" width="10" height="32" fill="#7a4a1e"/>')
    return o


def fig_parts():
    """部品の見分け方と向き"""
    o = []
    # 抵抗
    o.append(t(20, 34, "抵抗（向きは無い）。5 本線は、少し離れた茶の帯（誤差）を右にして、左から読む", 15, INK, "start", 700, FONT_J))
    o += _resistor(70, 74, ['#d32f2f', '#d32f2f', '#1b1f24', '#7a4a1e'])
    o.append(t(310, 72, "赤 赤 黒 茶 ＋ 茶 ＝ 2.2kΩ", 16, INK, "start", 700, FONT_J))
    o.append(t(310, 94, "R1・R3（2 本）", 13.5, MUT, "start", 400, FONT_J))
    o += _resistor(70, 124, ['#f2d100', '#7b3fc4', '#1b1f24', '#7a4a1e'])
    o.append(t(310, 122, "黄 紫 黒 茶 ＋ 茶 ＝ 4.7kΩ", 16, INK, "start", 700, FONT_J))
    o.append(t(310, 144, "R2・R4（2 本）", 13.5, MUT, "start", 400, FONT_J))
    o += _resistor(70, 174, ['#7a4a1e', '#1b1f24', '#1b1f24', '#1b1f24'])
    o.append(t(310, 172, "茶 黒 黒 黒 ＋ 茶 ＝ 100Ω", 16, INK, "start", 700, FONT_J))
    o.append(t(310, 194, "R5（水温）", 13.5, MUT, "start", 400, FONT_J))
    o += _resistor(70, 224, ['#7a4a1e', '#1b1f24', '#1b1f24', '#d32f2f'])
    o.append(t(310, 222, "茶 黒 黒 赤 ＋ 茶 ＝ 10kΩ", 16, INK, "start", 700, FONT_J))
    o.append(t(310, 244, "R6（水温）", 13.5, MUT, "start", 400, FONT_J))
    o.append(t(20, 284, "100Ω と 10kΩ は両はじが茶で向きが分かりにくい。迷ったらテスターの Ω で測る", 13.5, MUT, "start", 400, FONT_J))
    # ダイオード
    y = 330
    o.append(t(20, y, "ダイオード（向きがある）。帯の付いている側が「K」", 15, INK, "start", 700, FONT_J))
    for i, (nm, sub) in enumerate((("1N4007（D1）", "黒い体に白い帯"), ("P6KE18A（D5）", "少し太い。帯が付いている"))):
        yy = y + 46 + i * 58
        o.append(f'<line x1="40" y1="{yy}" x2="250" y2="{yy}" stroke="#8a9097" stroke-width="3"/>')
        hh = 26 if i == 0 else 34
        o.append(f'<rect x="100" y="{yy-hh/2}" width="90" height="{hh}" rx="8" fill="#202225"/><rect x="170" y="{yy-hh/2}" width="12" height="{hh}" fill="#d9dde1"/>')
        o.append(t(176, yy - 20, "帯", 13, RED, w=700, font=FONT_J))
        o.append(t(310, yy - 2, nm, 16, INK, "start", 700, FONT_J))
        o.append(t(310, yy + 20, sub, 13.5, MUT, "start", 400, FONT_J))
    o.append(t(20, y + 160, "この基板では、2 本とも帯を右に向けて付ける", 14, RED, "start", 700, FONT_J))
    # PC817
    y = 540
    o.append(t(20, y, "PC817（向きがある）。丸い印のある足が 1 番", 15, INK, "start", 700, FONT_J))
    by0, by1 = y + 54, y + 134
    o.append(f'<rect x="80" y="{by0}" width="110" height="{by1-by0}" rx="5" fill="#202225"/><circle cx="100" cy="{by1-18}" r="6" fill="#cfd3d8"/>')
    for xx, n in ((100, "4"), (170, "3")):
        o.append(f'<rect x="{xx-5}" y="{by0-20}" width="10" height="20" fill="#b9bfc6"/>')
        o.append(t(xx, by0 - 26, n, 15, INK, w=800))
    for xx, n in ((100, "1"), (170, "2")):
        o.append(f'<rect x="{xx-5}" y="{by1}" width="10" height="20" fill="#b9bfc6"/>')
        o.append(t(xx, by1 + 38, n, 15, INK, w=800))
    o.append(t(135, y + 99, "PC817", 15, "#fff"))
    o.append(t(250, y + 74, "上から見て、丸い印が左下", 16, INK, "start", 700, FONT_J))
    o.append(t(250, y + 100, "→ 左下から反時計回りに 1・2・3・4", 14, MUT, "start", 400, FONT_J))
    o.append(t(250, y + 126, "ソケットを使う時は、ソケットのくぼみも左に", 14, MUT, "start", 400, FONT_J))
    # 電解コンデンサ
    y = 760
    o.append(t(20, y, "電解コンデンサ C4（向きがある。逆だと壊れる）", 15, INK, "start", 700, FONT_J))
    o.append(f'<rect x="80" y="{y+24}" width="90" height="110" rx="12" fill="#253a8f"/><rect x="80" y="{y+24}" width="22" height="110" fill="#c9ced4"/>')
    o.append(t(91, y + 84, "−", 18, "#253a8f", w=800))
    o.append(f'<line x1="100" y1="{y+134}" x2="100" y2="{y+170}" stroke="#8a9097" stroke-width="4"/><line x1="150" y1="{y+134}" x2="150" y2="{y+190}" stroke="#8a9097" stroke-width="4"/>')
    o.append(t(100, y + 190, "短い（−）", 13, INK, w=700, font=FONT_J))
    o.append(t(158, y + 206, "長い（＋）", 13, INK, "start", 700, FONT_J))
    o.append(t(250, y + 70, "帯（− の印）がある側の足が −", 16, INK, "start", 700, FONT_J))
    o.append(t(250, y + 96, "新品は、長い足が ＋", 14, MUT, "start", 400, FONT_J))
    o.append(t(250, y + 122, "この基板では − を上（o11）、＋ を下（q11）", 14, RED, "start", 700, FONT_J))
    return svg(720, 970, o, "部品の見分け方と向き")


def fig_solder():
    """はんだ付けの 4 ステップと良い形・悪い形"""
    o = []
    steps = [("1", "こてを当てる", "足と穴の銅の両方に 2 秒"), ("2", "はんだを当てる", "こての反対側から"),
             ("3", "はんだを離す", "穴が埋まったら"), ("4", "こてを離す", "最後にこて")]
    for i, (n, ttl, sub) in enumerate(steps):
        x0 = 16 + i * 176
        o.append(f'<rect x="{x0}" y="10" width="164" height="230" rx="12" fill="#f6f7f8" stroke="#d4d8dc" stroke-width="1.5"/>')
        o.append(f'<circle cx="{x0+22}" cy="34" r="14" fill="{RED}"/>' + t(x0 + 22, 40, n, 16, "#fff", w=800))
        o.append(t(x0 + 44, 40, ttl, 15, INK, "start", 700, FONT_J))
        # 基板と足
        bx, by = x0 + 82, 170
        o.append(f'<rect x="{x0+16}" y="{by}" width="132" height="14" fill="#e6eddc" stroke="#9fb08f"/>')
        o.append(f'<rect x="{bx-18}" y="{by-3}" width="36" height="6" rx="2" fill="#d7a36a"/>')
        o.append(f'<line x1="{bx}" y1="{by-70}" x2="{bx}" y2="{by+24}" stroke="#8a9097" stroke-width="4"/>')
        if n in "12":
            o.append(f'<line x1="{bx-64}" y1="{by-62}" x2="{bx-6}" y2="{by-6}" stroke="#5b636b" stroke-width="9" stroke-linecap="round"/>')
        if n == "2":
            o.append(f'<line x1="{bx+60}" y1="{by-56}" x2="{bx+8}" y2="{by-6}" stroke="#b9bfc6" stroke-width="4"/>')
        if n in "234":
            o.append(f'<path d="M{bx-18},{by-3} Q{bx},{by-30} {bx+18},{by-3} Z" fill="#c9ced4" stroke="#8a9097"/>')
        if n == "3":
            o.append(f'<line x1="{bx-64}" y1="{by-62}" x2="{bx-6}" y2="{by-6}" stroke="#5b636b" stroke-width="9" stroke-linecap="round"/>')
        o.append(t(x0 + 82, 222, sub, 13, MUT, w=400, font=FONT_J))
    # 良い・悪い
    y = 290
    for i, (ttl, ok, kind) in enumerate((("富士山の形", "OK", "good"), ("丸い玉", "やり直し", "ball"), ("少ない・穴が見える", "足す", "less"), ("隣とくっつく", "吸い取る", "bridge"))):
        x0 = 16 + i * 176
        o.append(f'<rect x="{x0}" y="{y}" width="164" height="150" rx="12" fill="{"#eef8f0" if kind == "good" else "#fdf1ee"}" stroke="{"#2e9d3a" if kind == "good" else RED}" stroke-width="1.5"/>')
        bx, by = x0 + 82, y + 100
        o.append(f'<rect x="{x0+16}" y="{by}" width="132" height="12" fill="#e6eddc" stroke="#9fb08f"/>')
        if kind == "bridge":
            for dx in (-26, 26):
                o.append(f'<line x1="{bx+dx}" y1="{by-40}" x2="{bx+dx}" y2="{by+12}" stroke="#8a9097" stroke-width="4"/>')
            o.append(f'<path d="M{bx-44},{by} Q{bx},{by-36} {bx+44},{by} Z" fill="#c9ced4" stroke="#8a9097"/>')
        else:
            o.append(f'<line x1="{bx}" y1="{by-50}" x2="{bx}" y2="{by+12}" stroke="#8a9097" stroke-width="4"/>')
            if kind == "good":
                o.append(f'<path d="M{bx-20},{by} Q{bx},{by-34} {bx+20},{by} Z" fill="#c9ced4" stroke="#8a9097"/>')
            elif kind == "ball":
                o.append(f'<circle cx="{bx}" cy="{by-14}" r="15" fill="#c9ced4" stroke="#8a9097"/>')
            else:
                o.append(f'<path d="M{bx-8},{by} Q{bx},{by-10} {bx+8},{by} Z" fill="#c9ced4" stroke="#8a9097"/>')
        o.append(t(x0 + 82, y + 30, ttl, 14.5, INK, w=700, font=FONT_J))
        o.append(t(x0 + 82, y + 140, ok, 14, "#2e9d3a" if kind == "good" else RED, w=700, font=FONT_J))
    return svg(724, 450, o, "はんだ付けのしかた")


def fig_bare():
    """裸線の作り方（裏から見た所）"""
    o = []
    P2 = 34
    ox, oy = 60, 50
    o.append(f'<rect x="{ox-24}" y="{oy-24}" width="{7*P2+48}" height="{2*P2+48}" rx="8" fill="#e6eddc" stroke="#9fb08f" stroke-width="2"/>')
    for r in range(3):
        for c in range(8):
            o.append(f'<circle cx="{ox+c*P2}" cy="{oy+r*P2}" r="7" fill="#d7a36a" stroke="#b07a3e"/><circle cx="{ox+c*P2}" cy="{oy+r*P2}" r="2.6" fill="#fff"/>')
    y = oy + P2
    o.append(f'<line x1="{ox+P2}" y1="{y}" x2="{ox+6*P2}" y2="{y}" stroke="#b9bfc6" stroke-width="5"/>')
    for c in range(1, 7):
        o.append(f'<circle cx="{ox+c*P2}" cy="{y}" r="8" fill="#c9ced4" stroke="#6b737b" stroke-width="1.4"/>')
    o.append(t(20, oy + 2 * P2 + 50, "裸線（抵抗の切った足でいい）を穴の上にまっすぐ置いて、", 14, INK, "start", 400, FONT_J))
    o.append(t(20, oy + 2 * P2 + 72, "通る穴ぜんぶに はんだを乗せる。両はしだけ止めるのはダメ", 14, INK, "start", 700, FONT_J))
    o.append(t(ox + 7 * P2 + 40, oy + 10, "部品の足を曲げて", 14, MUT, "start", 400, FONT_J))
    o.append(t(ox + 7 * P2 + 40, oy + 32, "となりの穴へ寝かせれば", 14, MUT, "start", 400, FONT_J))
    o.append(t(ox + 7 * P2 + 40, oy + 54, "それも線になる", 14, MUT, "start", 400, FONT_J))
    return svg(560, 210, o, "裸線の作り方")


def fig_tester():
    """テスターの 3 つの使い方"""
    o = []
    items = [("ブザー（導通）", "))) の印", "つながっていれば「ピー」", "ショートを探す"),
             ("Ω（抵抗）", "Ω の印", "抵抗の値が出る", "抵抗の確かめ"),
             ("V（直流の電圧）", "V と ⎓ の印", "黒を GND、赤を測る所", "5.0V に合わせる")]
    for i, (ttl, mark, how, use) in enumerate(items):
        x0 = 16 + i * 236
        o.append(f'<rect x="{x0}" y="10" width="224" height="190" rx="12" fill="#f6f7f8" stroke="#d4d8dc" stroke-width="1.5"/>')
        o.append(f'<rect x="{x0+20}" y="30" width="56" height="86" rx="8" fill="#f2c200" stroke="#8a6d00" stroke-width="1.5"/><rect x="{x0+28}" y="40" width="40" height="22" rx="3" fill="#cfe0c8"/><circle cx="{x0+48}" cy="90" r="14" fill="#2b2e33"/>')
        o.append(t(x0 + 90, 46, ttl, 15, INK, "start", 700, FONT_J))
        o.append(t(x0 + 90, 70, mark, 13.5, MUT, "start", 400, FONT_J))
        o.append(t(x0 + 20, 146, how, 14, INK, "start", 700, FONT_J))
        o.append(t(x0 + 20, 174, "使う所：" + use, 13.5, MUT, "start", 400, FONT_J))
    return svg(740, 210, o, "テスターの使い方")
