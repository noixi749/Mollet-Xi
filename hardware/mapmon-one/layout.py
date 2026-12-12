# マップ見る君 1 枚基板（5×7cm・24列×18行）の配置データと検査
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
# kind: R（抵抗）D（ダイオード）U（DIP）H（ESP32 のヘッダ）J（ネジ端子台）E（電解コンデンサ）
# ESP32 はアンテナを左・USB を右。下のヘッダは k 行（10〜24 列）。
# 上のヘッダは ESP32 の幅で変わる：足の間が穴 10 個分なら a 行、9 個分なら b 行。
ESP_BOT = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
ESP_TOP = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND2", "3V3"]
TOP = "a"   # 検査の時に a と b の両方を試す


def esp_pins(top):
    p = {n: f"k{10 + i}" for i, n in enumerate(ESP_BOT)}
    p.update({n: f"{top}{10 + i}" for i, n in enumerate(ESP_TOP)})
    return p


def make_parts(top):
    return [
        dict(id="ESP", kind="H", val="ESP32", pins=esp_pins(top)),
        dict(id="D5", kind="D", val="P6KE18A", pins={"A": "o4", "K": "o9"}),
        dict(id="C4", kind="E", val="470µF", pins={"-": "o11", "+": "q11"}),
        dict(id="U1", kind="U", val="PC817", pins={"1": "p19", "2": "p20", "3": "m20", "4": "m19"}),
        dict(id="R1", kind="R", val="2.2kΩ", pins={"1": "p14", "2": "p18"}),
        dict(id="D1", kind="D", val="1N4007", pins={"A": "q20", "K": "q24"}),
        dict(id="R2", kind="R", val="4.7kΩ", pins={"1": "d19", "2": "h19"}),
        dict(id="R3", kind="R", val="2.2kΩ", pins={"1": "i4", "2": "i8"}),
        dict(id="R4", kind="R", val="4.7kΩ", pins={"1": "i9", "2": "m9"}),
        dict(id="R5", kind="R", val="100Ω", pins={"1": "d8", "2": "d4"}),
        dict(id="R6", kind="R", val="10kΩ", pins={"1": "f4", "2": "f8"}),
        dict(id="C1", kind="C", val="0.1µF", pins={"1": "l15", "2": "n15"}),
    ]


PARTS = make_parts(TOP)

# ---- 外へ出る線（はんだ付けする穴）----
ATTACH = [
    (1, "q6", "MP1584 の IN+（12V）", "mp", "IG12"),
    (2, "n6", "MP1584 の IN−（GND）", "mp", "GND"),
    (3, "g2", "MP1584 の OUT+（5V）", "mp", "5V"),
    (4, "h3", "負圧センサーの VC（5V）", "car", "5V"),
    (5, "i3", "負圧センサーの PIM（出力）", "car", "MAPOUT"),
    (6, "j3", "負圧センサーの E2（GND）", "car", "GND"),
    (7, "r24", "コイルの −", "car", "COIL"),
    (8, "e2", "水温センサーの線（純正）", "car", "WT"),
    (9, "q1", "IG の 12V（ヒューズ 2A を通して）", "pwr", "IG12"),
    (10, "o1", "エンジンのアース", "gnd", "GND"),
]

# ---- 裏の裸線（まっすぐ。通る穴は全部つながる）----
BARE = [
    ("n1", "n23"),   # GND の線
    ("q1", "q14"),   # 12V の線
    ("n1", "o1"),    # ⑩ アース → GND
    ("n4", "o4"),    # D5 → GND
    ("o9", "q9"),    # D5 → 12V
    ("n11", "o11"),  # C4 の − → GND
    ("k23", "n23"),  # ESP32 の GND
    ("m20", "n20"),  # PC817 3番 → GND
    ("m9", "n9"),    # R4 → GND
    ("j3", "n3"),    # センサーの E2 → GND
    ("a24", "b24"), ("b24", "d24"), ("d19", "d24"),  # 3V3 → R2
    ("h19", "m19"),  # R2 → D27 → PC817 4番
    ("i8", "i13"), ("i13", "k13"),  # D34 → R3・R4
    ("i3", "i4"),    # センサーの PIM → R3
    ("g2", "g3"), ("g3", "h3"),  # 5V（MP1584 → センサーの VC）
    ("j24", "k24"),  # ESP32 の VIN
    ("p14", "q14"),  # 12V → R1
    ("p18", "p19"),  # R1 → PC817 1番
    ("p20", "q20"),  # PC817 2番 → 1N4007
    ("q24", "r24"),  # 1N4007 → コイルの −
    ("d8", "d19"),   # 3V3 → R5（水温の引き上げ）
    ("d4", "f4"), ("e2", "e4"),  # 水温の線 → R5・R6
    ("f8", "f15"), ("f15", "l15"),  # R6 → D32 → C1
]

# ---- ジャンパ（被ふく線）----
JUMP = [("g3", "j24", "5V")]

# ---- 回路（あるべきつながり）----
NETS = {
    "5V": ["ESP.VIN", "@3", "@4"],
    "3V3": ["ESP.3V3", "R2.1", "R5.1"],
    "GND": ["ESP.GND", "D5.A", "C4.-", "U1.3", "R4.2", "C1.2", "@2", "@6", "@10"],
    "IG12": ["D5.K", "C4.+", "R1.1", "@1", "@9"],
    "WT": ["R5.2", "R6.1", "@8"],
    "WTIN": ["ESP.D32", "R6.2", "C1.1"],
    "OUT": ["ESP.D27", "R2.2", "U1.4"],
    "MAPIN": ["ESP.D34", "R3.2", "R4.1"],
    "MAPOUT": ["R3.1", "@5"],
    "LEDA": ["R1.2", "U1.1"],
    "LEDK": ["U1.2", "D1.A"],
    "COIL": ["D1.K", "@7"],
}
_USED = {"VIN", "3V3", "GND", "D27", "D34", "D32"}
NC = [f"ESP.{n}" for n in ESP_BOT + ESP_TOP if n not in _USED]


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
    for top in ("a", "b"):
        PARTS[:] = make_parts(top)
        errs, *_ = check()
        print(f"上のヘッダ {top} 行：", "問題なし" if not errs else "\n".join(errs))
    PARTS[:] = make_parts(TOP)
