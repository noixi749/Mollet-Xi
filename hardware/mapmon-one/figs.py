# 作り方のページの図（SHIRATAKI 基板・MP1584・ESP32 の足・車の配線）
from render import t, FONT_J, FONT_N, INK, MUT, KIND_COL

ACC = "#d3361b"


def badge(x, y, n, kind, r=12):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{KIND_COL[kind]}" stroke="#fff" stroke-width="2"/>' + t(x, y + 5, str(n), 14, "#fff")


def svg(W, H, o, label):
    return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">' + "".join(o) + "</svg>"


def shirataki():
    o = []
    o.append('<rect x="20" y="20" width="560" height="400" rx="10" fill="#1f6b45" stroke="#14462e" stroke-width="2"/>')
    # 300V の所
    o.append('<rect x="430" y="28" width="142" height="190" fill="#2a5a40" stroke="#e9f2ec" stroke-width="1.5" stroke-dasharray="6 4"/>')
    o.append(t(501, 116, "300V の所", 14, "#fff", font=FONT_J))
    o.append(t(501, 138, "何も付けない", 13, "#fff", w=400, font=FONT_J))
    o.append('<rect x="120" y="140" width="220" height="110" rx="4" fill="none" stroke="#cfe3d6" stroke-width="1.5" stroke-dasharray="6 4"/>')
    o.append(t(230, 192, "Arduino Nano：付けない", 14, "#e9f2ec", font=FONT_J))
    o.append(t(230, 214, "（点火の所は全部空けておく）", 12.5, "#cfe3d6", w=400, font=FONT_J))
    # J1
    o.append('<rect x="24" y="56" width="52" height="64" rx="3" fill="#2a78c8" stroke="#ffd60a" stroke-width="3"/>')
    o.append('<circle cx="50" cy="74" r="7" fill="#d6dbe0" stroke="#2b2e33" stroke-width="1.5"/><circle cx="50" cy="102" r="7" fill="#d6dbe0" stroke="#2b2e33" stroke-width="1.5"/>')
    o.append(t(84, 78, "GND", 12.5, "#fff", "start"))
    o.append(t(84, 106, "+12V", 12.5, "#fff", "start"))
    o.append(t(50, 142, "J1", 15, "#ffd60a", w=800))
    # D5
    o.append('<rect x="100" y="30" width="16" height="40" rx="3" fill="#202225" stroke="#ffd60a" stroke-width="2.5"/><rect x="100" y="30" width="16" height="8" fill="#d9dde1"/>')
    o.append(t(124, 56, "D5", 14, "#ffd60a", "start", 800))
    # C4
    o.append('<circle cx="176" cy="58" r="26" fill="#253a8f" stroke="#ffd60a" stroke-width="2.5"/>')
    o.append(t(176, 104, "C4", 14, "#ffd60a", w=800))
    # J6 / MP1584
    o.append('<rect x="100" y="300" width="130" height="100" rx="4" fill="none" stroke="#ffd60a" stroke-width="2.5" stroke-dasharray="8 5"/>')
    o.append(t(165, 340, "MP1584", 14, "#ffd60a", w=800))
    o.append(t(165, 364, "両面テープで貼る", 12.5, "#fff", w=400, font=FONT_J))
    for i, s in enumerate(("IN+", "GND", "OUT+")):
        y = 310 + i * 30
        o.append(f'<rect x="240" y="{y}" width="18" height="18" rx="2" fill="#d6dbe0" stroke="#ffd60a" stroke-width="2"/>')
        o.append(t(266, y + 14, s, 12.5, "#fff", "start"))
    o.append(t(249, 292, "J6", 15, "#ffd60a", w=800))
    # ESP32
    for x in (390, 540):
        o.append(f'<rect x="{x}" y="236" width="16" height="176" rx="2" fill="#16181b" stroke="#ffd60a" stroke-width="2.5"/>')
        for i in range(15):
            o.append(f'<circle cx="{x+8}" cy="{243+i*11.6:.1f}" r="2.4" fill="#d7a36a"/>')
    o.append(t(473, 300, "ESP32", 16, "#ffd60a", w=800))
    o.append(t(473, 324, "メスヘッダ 2 本", 12.5, "#fff", w=400, font=FONT_J))
    o.append(t(20, 446, "部品面から見た形。黄色の所だけ付ける。位置はだいたいなので、基板の白い文字（J1・D5・C4・J6）で確かめる", 13, MUT, "start", 400, FONT_J))
    return svg(600, 460, o, "SHIRATAKI 基板に付ける所")


ESP_L = ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"]
ESP_R = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
USE = {"VIN": (1, "esp"), "3V3": (2, "esp"), "GND": (3, "esp"), "D27": (4, "esp"), "D34": (5, "esp")}


def esp32():
    o = []
    x0, y0, w, h = 170, 30, 200, 430
    o.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="8" fill="#1d3b6e"/>')
    o.append(f'<rect x="{x0+40}" y="{y0+12}" width="{w-80}" height="96" rx="4" fill="#b8bec6" stroke="#7d848c"/>')
    o.append(t(x0 + w / 2, y0 + 66, "ESP32-WROOM", 13, "#3a4048"))
    o.append(f'<rect x="{x0+w/2-22}" y="{y0+h-26}" width="44" height="30" rx="4" fill="#c8ccd1" stroke="#6b737b"/>')
    o.append(t(x0 + w / 2, y0 + h + 22, "USB", 13, MUT))
    for side, names in (("L", ESP_L), ("R", ESP_R)):
        px = x0 + 14 if side == "L" else x0 + w - 14
        for i, n in enumerate(names):
            py = y0 + 140 + i * 18.5
            used = n in USE and not (n == "GND" and side == "L") if False else n in USE and not (n == "GND" and side == "R")
            col = "#d7a36a"
            o.append(f'<circle cx="{px}" cy="{py:.1f}" r="5" fill="{col}" stroke="#7a4f1e"/>')
            tx = px + 12 if side == "L" else px - 12
            o.append(t(tx, py + 4.5, n, 12.5, "#fff", "start" if side == "L" else "end", 700 if used else 400))
            if used:
                num, kind = USE[n]
                bx = x0 - 40 if side == "L" else x0 + w + 40
                o.append(f'<line x1="{px}" y1="{py:.1f}" x2="{bx}" y2="{py:.1f}" stroke="{KIND_COL[kind]}" stroke-width="3"/>')
                o.append(badge(bx, round(py), num, kind, 11))
    o.append(t(x0 + w / 2, y0 + h + 44, "上から見た ESP32（アンテナが上）。番号はサブ基板の穴の番号と同じ", 13, MUT, font=FONT_J, w=400))
    return svg(540, 520, o, "ESP32 の足と線の番号")


def _box(x, y, w, h, title, sub="", fill="#f2f3f4", stroke=INK, tsize=14):
    r = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="2"/>']
    ty = y + (h / 2 + 5 if not sub else h / 2 - 3)
    r.append(t(x + 12, ty, title, tsize, INK, "start", 700, FONT_J))
    if sub:
        r.append(t(x + 12, ty + 19, sub, 12, MUT, "start", 400, FONT_J))
    return r


def _wire(pts, col, wd=3):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{wd}" stroke-linejoin="round" stroke-linecap="round"/>'


def car():
    """切りかえスイッチ：1 極ずつ横に並べる（線が交わらない）"""
    o = []
    rows = [("ピックアップ A", "デスビから来ている線", "イグナイターへ（元の A の線）", ("b", 10, "サブ基板 ⑩"), "#e07b00", 3.5),
            ("ピックアップ B", "デスビから来ている線", "イグナイターへ（元の B の線）", ("b", 11, "サブ基板 ⑪"), "#e07b00", 3.5),
            ("コイルの −", "コイルの細い端子の − 側", "イグナイターへ（元のコイルの線）", ("t", 0, "IGBT の C（真ん中の足）"), "#16181b", 5)]
    o.append('<rect x="318" y="14" width="150" height="372" rx="12" fill="#fff7e0" stroke="#b07a00" stroke-width="2"/>')
    o.append(t(393, 40, "切りかえスイッチ", 14, "#8a5a00", w=700, font=FONT_J))
    o.append(t(393, 58, "3 極・ON-ON", 12, MUT, w=400, font=FONT_J))
    for i, (nm, sub, std, box, col, wd) in enumerate(rows):
        y = 120 + i * 105
        o += _box(20, y - 30, 240, 60, nm, sub)
        o.append(t(338, y - 44, f"{i+1} 極目", 12.5, "#8a5a00", "start", 700, FONT_J))
        o.append(_wire([(260, y), (338, y)], col, wd))
        o.append(f'<circle cx="338" cy="{y}" r="6" fill="{INK}"/>')
        o.append(f'<circle cx="448" cy="{y-28}" r="6" fill="#fff" stroke="{INK}" stroke-width="2.5"/>')
        o.append(f'<circle cx="448" cy="{y+28}" r="6" fill="#fff" stroke="{INK}" stroke-width="2.5"/>')
        o.append(_wire([(338, y), (442, y + 25)], INK, 3.5))
        o.append(_wire([(338, y), (442, y - 25)], "#c9ced4", 2.5))
        # 純正
        o.append(_wire([(454, y - 28), (530, y - 28)], "#9aa0a6", 2.5))
        o.append(t(538, y - 23, std, 13, MUT, "start", 400, FONT_J))
        # 箱
        o.append(_wire([(454, y + 28), (530, y + 28)], col, wd))
        if box[0] == "b":
            o.append(badge(548, y + 28, box[1], "car"))
            o.append(t(568, y + 33, box[2], 14, INK, "start", 700, FONT_J))
        else:
            o.append(t(538, y + 33, box[2], 14, INK, "start", 700, FONT_J))
    o.append(t(338, 410, "レバーを倒した側（箱）で、真ん中の端子とつながる。図は「箱」に倒した時。", 13, MUT, "start", 400, FONT_J))
    return svg(900, 424, o, "切りかえスイッチのつなぎ方")


def igbt():
    """IGBT・電源・アース・センサー"""
    o = []
    o.append('<rect x="40" y="40" width="190" height="70" rx="6" fill="#9aa3ad" stroke="#5b636b" stroke-width="2"/>')
    o.append('<circle cx="135" cy="68" r="10" fill="#fff" stroke="#5b636b" stroke-width="2"/>')
    o.append(t(40, 28, "放熱板（あいだに絶縁シート）", 12.5, MUT, "start", 400, FONT_J))
    o.append('<rect x="80" y="106" width="110" height="64" rx="3" fill="#2b2e33"/>')
    o.append(t(135, 134, "ISL9V3040", 13, "#fff"))
    for x, s in zip((100, 135, 170), ("G", "C", "E")):
        o.append(t(x, 162, s, 14, "#ffd60a", w=800))
        o.append(f'<rect x="{x-5}" y="170" width="10" height="50" rx="2" fill="#b9bfc6" stroke="#6b737b"/>')
    o.append(t(248, 132, "文字の面を見て", 12.5, MUT, "start", 400, FONT_J))
    o.append(t(248, 150, "左から G・C・E", 12.5, MUT, "start", 700, FONT_J))
    o.append(t(248, 176, "背中の金属はコレクタ（数百 V）", 12.5, "#c62828", "start", 700, FONT_J))
    rows = [(100, 260, "#e07b00", 3, None), (135, 300, "#16181b", 5, "切りかえスイッチ 3 極目の「箱」側（太い線）"), (170, 340, "#16181b", 5, "エンジンのアース（太い線・短く）")]
    for x, y, col, wd, lab in rows:
        o.append(_wire([(x, 220), (x, y), (300, y)], col, wd))
        if lab:
            o.append(t(312, y + 5, lab, 14, INK, "start", 700, FONT_J))
    o.append(badge(316, 260, 12, "car"))
    o.append(t(336, 265, "サブ基板 ⑫（ゲート）", 14, INK, "start", 700, FONT_J))
    # 下の 3 つ
    bw = 278
    xs = [20, 20 + bw + 13, 20 + 2 * (bw + 13)]
    for x in xs:
        o.append(f'<rect x="{x}" y="380" width="{bw}" height="140" rx="9" fill="#f2f3f4" stroke="{INK}" stroke-width="2"/>')
    x = xs[0] + 14
    o.append(t(x, 406, "箱の電源とアース", 14, INK, "start", 700, FONT_J))
    o.append(t(x, 432, "IG 12V → ヒューズ 2A → J1 +12V", 13, "#c62828", "start", 700, FONT_J))
    o.append(t(x, 456, "J1 GND → エンジンのアース", 13, INK, "start", 700, FONT_J))
    o.append(t(x, 476, "（IGBT の E と同じ所に共締め）", 12, MUT, "start", 400, FONT_J))
    o.append(badge(x + 10, 501, 9, "pwr", 11))
    o.append(t(x + 28, 506, "は箱の中で J1 の +12V から", 12.5, INK, "start", 400, FONT_J))
    x = xs[1] + 14
    o.append(t(x, 406, "負圧センサー（3 本）", 14, INK, "start", 700, FONT_J))
    for i, (n, s) in enumerate(((13, "5V"), (14, "出力"), (15, "GND"))):
        o.append(badge(x + 12 + i * 84, 440, n, "car", 11))
        o.append(t(x + 28 + i * 84, 445, s, 13, INK, "start", 700, FONT_J))
    o.append(t(x, 478, "ホースはインマニの 3 本の", 12.5, MUT, "start", 400, FONT_J))
    o.append(t(x, 498, "ランナーからまとめて取る", 12.5, MUT, "start", 400, FONT_J))
    x = xs[2] + 14
    o.append(t(x, 406, "水温センサー（純正・1 本）", 14, INK, "start", 700, FONT_J))
    o.append(badge(x + 12, 440, 16, "car", 11))
    o.append(t(x + 30, 445, "センサーの線", 13, INK, "start", 700, FONT_J))
    o.append(t(x, 478, "古いメーターからは外して", 12.5, MUT, "start", 400, FONT_J))
    o.append(t(x, 498, "箱だけにつなぐ", 12.5, MUT, "start", 400, FONT_J))
    return svg(900, 536, o, "IGBT と電源とセンサーのつなぎ方")


def mp1584():
    o = []
    o.append('<rect x="170" y="44" width="200" height="120" rx="8" fill="#2457b8"/>')
    o.append('<rect x="240" y="74" width="44" height="44" rx="4" fill="#202225"/>')
    o.append('<rect x="306" y="56" width="34" height="34" rx="4" fill="#3b6fd8" stroke="#123a85"/><circle cx="323" cy="73" r="10" fill="#d9b44a" stroke="#7a5e12"/><line x1="317" y1="73" x2="329" y2="73" stroke="#7a5e12" stroke-width="3"/>')
    for x, y, s, a in ((186, 60, "IN+", "start"), (186, 148, "IN−", "start"), (354, 116, "OUT+", "end"), (354, 148, "OUT−", "end")):
        o.append(f'<circle cx="{x}" cy="{y}" r="8" fill="#d7a36a" stroke="#6f4d22"/>')
        o.append(t(x + (14 if a == "start" else -14), y + 4.5, s, 12.5, "#fff", a))
    o.append('<path d="M186 60 C 130 60, 110 44, 60 44" fill="none" stroke="#c62828" stroke-width="4"/>')
    o.append('<path d="M186 148 C 130 148, 110 164, 60 164" fill="none" stroke="#16181b" stroke-width="4"/>')
    o.append('<path d="M354 116 C 400 116, 420 100, 460 100" fill="none" stroke="#e07b00" stroke-width="4"/>')
    o.append(t(8, 34, "穴 ①（12V）", 13, "#c62828", "start", 700, FONT_J))
    o.append(t(8, 186, "穴 ②（GND）", 13, INK, "start", 700, FONT_J))
    o.append(t(466, 96, "穴 ③（5V）", 13, "#e07b00", "start", 700, FONT_J))
    o.append(t(323, 36, "ネジを回す", 12.5, "#7a5e12", w=700, font=FONT_J))
    o.append('<rect x="430" y="124" width="110" height="62" rx="8" fill="#f2f3f4" stroke="#16181b" stroke-width="1.6"/>')
    o.append(t(485, 152, "5.00 V", 18, INK, w=800))
    o.append(t(485, 175, "テスター", 12, MUT, w=400, font=FONT_J))
    return svg(560, 210, o, "MP1584 の線と 5.0V の合わせ方")


def car_mm():
    """コイルの − から回転を分けて取る・電源・負圧センサー"""
    o = []
    OR = "#e07b00"
    # コイル
    o.append('<rect x="60" y="70" width="190" height="124" rx="10" fill="#3a3f45" stroke="#16181b" stroke-width="2"/>')
    o.append(t(155, 124, "イグニッションコイル", 14, "#fff", font=FONT_J))
    o.append(t(155, 148, "太い線が出ている物", 12, "#cfd3d8", w=400, font=FONT_J))
    o.append('<rect x="138" y="46" width="34" height="24" rx="4" fill="#3a3f45" stroke="#16181b" stroke-width="2"/>')
    o.append(_wire([(155, 46), (155, 26), (300, 26)], "#16181b", 7))
    o.append(t(312, 31, "プラグコード（太い線）→ デスビ", 13, MUT, "start", 700, FONT_J))
    # 端子
    for y, s in ((100, "+"), (164, "−")):
        o.append(f'<circle cx="250" cy="{y}" r="9" fill="#d6dbe0" stroke="#16181b" stroke-width="2"/>')
        o.append(t(232, y + 5, s, 16, "#fff", w=800))
    # + 側
    o.append(_wire([(259, 100), (560, 100)], "#c62828", 3))
    o.append(t(572, 105, "IG 12V（キー ON で 12V）", 13.5, "#c62828", "start", 700, FONT_J))
    # − 側 → イグナイター
    o.append(_wire([(259, 164), (640, 164)], OR, 4))
    o.append(t(300, 154, "コイルの −", 14, OR, "start", 700, FONT_J))
    o.append('<rect x="640" y="132" width="200" height="64" rx="9" fill="#f2f3f4" stroke="#16181b" stroke-width="2"/>')
    o.append(t(654, 160, "イグナイター", 14, INK, "start", 700, FONT_J))
    o.append(t(654, 180, "細い線だけの箱（そのまま）", 12, MUT, "start", 400, FONT_J))
    # 分ける所
    o.append(f'<circle cx="460" cy="164" r="7" fill="{OR}" stroke="#fff" stroke-width="2"/>')
    o.append(_wire([(460, 164), (460, 238), (520, 238)], OR, 2.5))
    o.append(badge(540, 238, 7, "car"))
    o.append(t(560, 243, "基板の ⑦（細い線で分けて取る）", 14, INK, "start", 700, FONT_J))
    o.append(t(474, 200, "ここで分ける", 12.5, OR, "start", 700, FONT_J))
    # 下の 3 つ
    bw, y0 = 278, 290
    xs = [20, 20 + bw + 13, 20 + 2 * (bw + 13)]
    for x in xs:
        o.append(f'<rect x="{x}" y="{y0}" width="{bw}" height="150" rx="9" fill="#f2f3f4" stroke="{INK}" stroke-width="2"/>')
    x = xs[0] + 14
    o.append(t(x, y0 + 26, "箱の電源とアース", 14, INK, "start", 700, FONT_J))
    o.append(badge(x + 10, y0 + 50, 9, "pwr", 11))
    o.append(t(x + 28, y0 + 55, "← ヒューズ 2A ← IG 12V", 13, "#c62828", "start", 700, FONT_J))
    o.append(badge(x + 10, y0 + 82, 10, "gnd", 11))
    o.append(t(x + 28, y0 + 87, "← エンジンのアース", 13, INK, "start", 700, FONT_J))
    o.append(t(x, y0 + 118, "キー ON で 12V が来る線から取る", 12.5, MUT, "start", 400, FONT_J))
    x = xs[1] + 14
    o.append(t(x, y0 + 26, "センサー（負圧 3 本・水温 1 本）", 14, INK, "start", 700, FONT_J))
    for i, (n, s) in enumerate(((4, "5V"), (5, "出力"), (6, "GND"))):
        o.append(badge(x + 12 + i * 84, y0 + 60, n, "car", 11))
        o.append(t(x + 28 + i * 84, y0 + 65, s, 13, INK, "start", 700, FONT_J))
    o.append(t(x, y0 + 90, "ホースはインマニの負圧から", 12.5, MUT, "start", 400, FONT_J))
    o.append(badge(x + 12, y0 + 122, 8, "car", 11))
    o.append(t(x + 30, y0 + 127, "純正の水温センサーの線", 13, INK, "start", 700, FONT_J))
    x = xs[2] + 14
    o.append(t(x, y0 + 26, "気をつける", 14, "#c62828", "start", 700, FONT_J))
    o.append(t(x, y0 + 52, "コイルの − は火花の時に数百 V", 12.5, INK, "start", 700, FONT_J))
    o.append(t(x, y0 + 76, "エンジンがかかっている間は", 12.5, INK, "start", 400, FONT_J))
    o.append(t(x, y0 + 96, "⑦ の線にさわらない", 12.5, INK, "start", 400, FONT_J))
    o.append(t(x, y0 + 120, "分けた所はテープで巻く", 12.5, INK, "start", 400, FONT_J))
    return svg(900, 456, o, "コイルの − から分けて取る線と、電源と負圧センサー")


if __name__ == "__main__":
    for n, f in (("shirataki", shirataki), ("esp32", esp32), ("carmm", car_mm), ("mp", mp1584)):
        open(n + ".svg", "w").write(f())
    print("ok")
