# SHIRATAKI 4スト サブ基板（5×7cm・24列×18行）の配置データと検査
# 穴：列 1..24（左→右）、行 a..r（上→下）。番地は "h5" のように行＋列。
import re

COLS, ROWS = 24, 18
RL = "abcdefghijklmnopqr"


def H(s):
    m = re.fullmatch(r"([a-r])(\d+)", s)
    assert m, s
    c = int(m.group(2))
    assert 1 <= c <= COLS, s
    return (c, RL.index(m.group(1)))


def name(h):
    return f"{RL[h[1]]}{h[0]}"


# ---- 部品 ----
# kind: R（抵抗）D（ダイオード）C（セラコン）Q（TO-92）U（DIP8）
# pins: {ピン名: 番地}
PARTS = [
    # 左：ピックアップ（LM393）
    dict(id="U1", kind="U", val="LM393", pins={"1": "j5", "2": "j6", "3": "j7", "4": "j8", "5": "g8", "6": "g7", "7": "g6", "8": "g5"}),
    dict(id="R2", kind="R", val="100kΩ", pins={"1": "a7", "2": "e7"}),
    dict(id="R3", kind="R", val="1kΩ", pins={"1": "c8", "2": "f8"}),
    dict(id="C1", kind="C", val="0.1µF", pins={"1": "a10", "2": "c10"}),
    dict(id="R4", kind="R", val="4.7kΩ", pins={"1": "e3", "2": "i3"}),
    dict(id="R5", kind="R", val="1MΩ", pins={"1": "k3", "2": "k7"}),
    dict(id="R1", kind="R", val="10kΩ", pins={"1": "m3", "2": "m7"}),
    dict(id="D1", kind="D", val="1N4148", pins={"A": "n7", "K": "q7"}),
    dict(id="D2", kind="D", val="BAT85", pins={"K": "n6", "A": "q6"}),
    # 真ん中：コイルを切る（トランジスタ 2 つ）
    dict(id="Q2", kind="Q", val="2SA1015", pins={"E": "e12", "C": "e13", "B": "e14"}),
    dict(id="R9", kind="R", val="10kΩ", pins={"1": "a15", "2": "e15"}),
    dict(id="R8", kind="R", val="1kΩ", pins={"1": "f14", "2": "j14"}),
    dict(id="R10", kind="R", val="100Ω", pins={"1": "f13", "2": "j13"}),
    dict(id="Q1", kind="Q", val="2SC1815", pins={"E": "l13", "C": "l14", "B": "l15"}),
    dict(id="R11", kind="R", val="1kΩ", pins={"1": "j12", "2": "n12"}),
    dict(id="R7", kind="R", val="10kΩ", pins={"1": "m15", "2": "q15"}),
    dict(id="R6", kind="R", val="1kΩ", pins={"1": "g16", "2": "k16"}),
    # 右：負圧・電池・水温
    dict(id="R14", kind="R", val="100kΩ", pins={"1": "c19", "2": "g19"}),
    dict(id="R15", kind="R", val="22kΩ", pins={"1": "i19", "2": "m19"}),
    dict(id="C2", kind="C", val="0.1µF", pins={"1": "h18", "2": "j18"}),
    dict(id="R12", kind="R", val="2.2kΩ", pins={"1": "g21", "2": "k21"}),
    dict(id="R13", kind="R", val="4.7kΩ", pins={"1": "m21", "2": "q21"}),
    dict(id="R16", kind="R", val="100Ω", pins={"1": "d23", "2": "h23"}),
    dict(id="R17", kind="R", val="10kΩ", pins={"1": "i23", "2": "m23"}),
    dict(id="C3", kind="C", val="0.1µF", pins={"1": "n23", "2": "p23"}),
]

# ---- 外へ出る線（はんだ付けする穴）----
# 番号, 番地, 行き先, 種類（esp=ESP32 へ / pwr=12V / car=車へ）, 回路名
ATTACH = [
    (1, "b2", "ESP32 の VIN（5V）", "esp", "5V"),
    (2, "d3", "ESP32 の 3V3", "esp", "3V3"),
    (3, "q11", "ESP32 の GND", "esp", "GND"),
    (4, "j1", "ESP32 の D27", "esp", "OUT"),
    (5, "f16", "ESP32 の D25", "esp", "IGN"),
    (6, "l22", "ESP32 の D34", "esp", "MAPIN"),
    (7, "g18", "ESP32 の D35", "esp", "BATT"),
    (8, "m24", "ESP32 の D32", "esp", "WTIN"),
    (9, "c18", "J1 の +12V（IG）", "pwr", "IG12"),
    (10, "m1", "ピックアップ A（切りかえスイッチ）", "car", "PICKA"),
    (11, "q1", "ピックアップ B（切りかえスイッチ）", "car", "GND"),
    (12, "i12", "IGBT のゲート（G）", "car", "GATE"),
    (13, "b21", "負圧センサーの 5V", "car", "5V"),
    (14, "f21", "負圧センサーの出力", "car", "MAPOUT"),
    (15, "q22", "負圧センサーの GND", "car", "GND"),
    (16, "h24", "水温センサーの線", "car", "WT"),
]

# ---- 裏の裸線（まっすぐ。通る穴は全部つながる）----
BARE = [
    ("a2", "a23"),   # 5V の線
    ("r1", "r24"),   # GND の線
    ("a5", "g5"),    # LM393 8番 → 5V
    ("e7", "h7"),    # R2 → LM393 6番（基準）
    ("h6", "h7"), ("h6", "j6"),  # 6番 ↔ 2番（基準）
    ("f7", "f8"),    # R3 → 基準
    ("c8", "c9"),    # R3 → GND
    ("c9", "r9"),    # GND の縦線
    ("g8", "g9"), ("j8", "j9"),  # LM393 5番・4番 → GND
    ("c9", "c10"),   # C1 → GND
    ("j1", "j5"),    # LM393 1番（出口）→ D27 の穴
    ("i3", "k3"),    # 出口 → R4・R5
    ("c3", "e3"),    # 3V3（ジャンパ・ESP32・R4）
    ("j7", "n7"),    # LM393 3番（入口）
    ("m1", "m3"),    # ピックアップ A → R1
    ("q7", "r7"), ("n6", "n7"), ("q6", "r6"),  # ダイオード
    ("q1", "r1"),    # ピックアップ B → GND
    ("a12", "e12"),  # 2SA1015 E → 5V
    ("e14", "e15"), ("e14", "f14"), ("e13", "f13"),
    ("j14", "l14"),  # R8 → 2SC1815 C
    ("l13", "r13"),  # 2SC1815 E → GND
    ("j12", "j13"), ("n12", "n13"), ("i12", "j12"),
    ("l15", "m15"), ("q15", "r15"),
    ("k16", "l16"), ("l15", "l16"), ("f16", "g16"),
    ("q11", "r11"),  # ESP32 の GND
    ("a2", "b2"),    # ESP32 の 5V
    ("c18", "c19"), ("g18", "g19"), ("g19", "i19"), ("h18", "h19"),  # 電池
    ("m19", "r19"), ("j18", "r18"),
    ("f21", "g21"), ("k21", "m21"), ("q21", "r21"), ("l21", "l22"),   # 負圧
    ("a21", "b21"), ("q22", "r22"),
    ("d23", "d24"), ("h23", "h24"), ("h23", "i23"), ("m23", "m24"), ("m23", "n23"), ("p23", "r23"),
]

# ---- ジャンパ（被ふく線）----
JUMP = [("c3", "d24", "3V3")]

# ---- 回路（あるべきつながり）----
NETS = {
    "5V": ["U1.8", "R2.1", "C1.1", "Q2.E", "R9.1", "@1", "@13"],
    "3V3": ["R4.1", "R16.1", "@2"],
    "GND": ["U1.4", "U1.5", "R3.1", "C1.2", "D1.K", "D2.A", "Q1.E", "R7.2", "R11.2", "R13.2", "R15.2", "C2.2", "C3.2", "@3", "@11", "@15"],
    "REF": ["U1.2", "U1.6", "R2.2", "R3.2"],
    "INP": ["U1.3", "R1.2", "D1.A", "D2.K", "R5.2"],
    "OUT": ["U1.1", "R4.2", "R5.1", "@4"],
    "PICKA": ["R1.1", "@10"],
    "IGN": ["R6.1", "@5"],
    "Q1B": ["R6.2", "R7.1", "Q1.B"],
    "Q1C": ["Q1.C", "R8.2"],
    "Q2B": ["R8.1", "R9.2", "Q2.B"],
    "Q2C": ["Q2.C", "R10.1"],
    "GATE": ["R10.2", "R11.1", "@12"],
    "MAPOUT": ["R12.1", "@14"],
    "MAPIN": ["R12.2", "R13.1", "@6"],
    "IG12": ["R14.1", "@9"],
    "BATT": ["R14.2", "R15.1", "C2.1", "@7"],
    "WT": ["R16.2", "R17.1", "@16"],
    "WTIN": ["R17.2", "C3.1", "@8"],
}
NC = ["U1.7"]  # つながない


def line_holes(a, b):
    (c1, r1), (c2, r2) = H(a), H(b)
    assert c1 == c2 or r1 == r2, (a, b)
    out = []
    if c1 == c2:
        for r in range(min(r1, r2), max(r1, r2) + 1):
            out.append((c1, r))
    else:
        for c in range(min(c1, c2), max(c1, c2) + 1):
            out.append((c, r1))
    return out


def body_holes(p):
    """部品の体の下になる穴（足の穴は除く）"""
    hs = [H(v) for v in p["pins"].values()]
    k = p["kind"]
    if k in "RDC":
        (c1, r1), (c2, r2) = hs
        if c1 == c2:
            return [(c1, r) for r in range(min(r1, r2) + 1, max(r1, r2))]
        return [(c, r1) for c in range(min(c1, c2) + 1, max(c1, c2))]
    if k == "U":
        cs = [h[0] for h in hs]
        rs = [h[1] for h in hs]
        return [(c, r) for c in range(min(cs), max(cs) + 1) for r in range(min(rs) + 1, max(rs))]
    return []


def check():
    errs = []
    # 1. 穴の使いすぎ（足・外への線・ジャンパの端）
    use = {}
    def put(h, who):
        if h in use:
            errs.append(f"{name(h)} に 2 つ：{use[h]} と {who}")
        use[h] = who
    for p in PARTS:
        for pn, hv in p["pins"].items():
            put(H(hv), f"{p['id']}.{pn}")
    for n, hv, *_ in ATTACH:
        put(H(hv), f"@{n}")
    for a, b, _ in JUMP:
        put(H(a), "JW" + a)
        put(H(b), "JW" + b)
    # 2. 体の下に何か差していないか
    for p in PARTS:
        for h in body_holes(p):
            if h in use:
                errs.append(f"{p['id']} の体の下 {name(h)} に {use[h]}")
    # 3. つながりを計算
    parent = {}
    def f(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def u(a, b):
        parent[f(a)] = f(b)
    for a, b in BARE:
        hs = line_holes(a, b)
        for h in hs[1:]:
            u(hs[0], h)
    for a, b, _ in JUMP:
        u(H(a), H(b))
    pinhole = {}
    for p in PARTS:
        for pn, hv in p["pins"].items():
            pinhole[f"{p['id']}.{pn}"] = H(hv)
    for n, hv, *_ in ATTACH:
        pinhole[f"@{n}"] = H(hv)
    grp_net = {}
    listed = set()
    for net, members in NETS.items():
        gs = set()
        for m in members:
            assert m in pinhole, m
            listed.add(m)
            gs.add(f(pinhole[m]))
        if len(gs) != 1:
            errs.append(f"{net} が {len(gs)} つに分かれている：" + ", ".join(
                "/".join(m for m in members if f(pinhole[m]) == g) for g in gs))
        for g in gs:
            if g in grp_net and grp_net[g] != net:
                errs.append(f"{net} と {grp_net[g]} がつながっている（ショート）")
            grp_net[g] = net
    for m in NC:
        listed.add(m)
        g = f(pinhole[m])
        if g in grp_net:
            errs.append(f"{m} は空きのはずが {grp_net[g]} につながっている")
    for m in pinhole:
        if m not in listed:
            errs.append(f"{m} が回路の表にない")
    # 4. 裸線が足の無い所で止まっていないか（ぶら下がり）
    return errs, grp_net, f, pinhole


if __name__ == "__main__":
    errs, *_ = check()
    print("問題なし" if not errs else "\n".join(errs))
