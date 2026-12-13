# マップ見る君（1 枚基板）の作り方 PDF（素人向け）
import html
import layout as L
import render as R
import figs as F
import stages as S

E = html.escape


def hole(h):
    return f'<span class="hole">{h}</span>'


def wn(n, kind):
    return f'<span class="wn k-{kind}">{n}</span>'


KIND = {n: k for n, _, _, k, _ in L.ATTACH}


def W(n):
    return wn(n, KIND[n])


def fig(svg, cap="", cls=""):
    return f'<figure class="{cls}">{svg}{f"<figcaption>{cap}</figcaption>" if cap else ""}</figure>'


def checks(items):
    li = []
    for it in items:
        tt, dd = it if isinstance(it, tuple) else (it, "")
        li.append(f'<li><span class="box"></span><div><b>{tt}</b>{f"<p>{dd}</p>" if dd else ""}</div></li>')
    return '<ul class="ck">' + "".join(li) + "</ul>"


def note(s, kind=""):
    return f'<div class="note {kind}">{s}</div>'


def table(head, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def front(done, new, **kw):
    w, h, o = S.front_stage(done, new, **kw)
    return S.svg(w, h, o, "部品面")


def back(done, new, **kw):
    w, h, o = S.back_stage(done, new, **kw)
    return S.svg(w, h, o, "裏")


# ---- 完成の図 ----
FULL = front(("ESP", "D5", "C4", "U1", "R1", "D1", "R2", "R3", "R4", "R5", "R6", "C1"), (), attaches=True)
FULL_NEW = front((), ("ESP", "D5", "C4", "U1", "R1", "D1", "R2", "R3", "R4", "R5", "R6", "C1"), attaches=True, rings=False)

# ---- 部品を付ける段階 ----
RES = ("R1", "R2", "R3", "R4", "R5", "R6")
DIO = ("D5", "D1", "C1")
F_STEPS = [
    ("抵抗 6 本", (), RES, [
        (f"R1：2.2kΩ（赤 赤 黒 茶 茶）→ {hole('p14')} と {hole('p18')}", "下の方。PC817 の左"),
        (f"R3：2.2kΩ（赤 赤 黒 茶 茶）→ {hole('i4')} と {hole('i8')}", "左の方"),
        (f"R4：4.7kΩ（黄 紫 黒 茶 茶）→ {hole('i9')} と {hole('m9')}", "たて向き"),
        (f"R2：4.7kΩ（黄 紫 黒 茶 茶）→ {hole('d19')} と {hole('h19')}", "たて向き。右上"),
        (f"R5：100Ω（茶 黒 黒 黒 茶）→ {hole('d4')} と {hole('d8')}", "左上。水温用"),
        (f"R6：10kΩ（茶 黒 黒 赤 茶）→ {hole('f4')} と {hole('f8')}", "R5 の 2 段下。水温用")],
     "R2・R5・R6 などは、あとで ESP32 の下に入る。寝かせて付ければ、ESP32 を差しても当たらない。抵抗に向きは無い。"),
    ("ダイオード 2 本・コンデンサ 1 個", RES, DIO, [
        (f"D5：P6KE18A → {hole('o4')} と {hole('o9')}", "帯を右（o9）に"),
        (f"D1：1N4007 → {hole('q20')} と {hole('q24')}", "帯を右（q24）に"),
        (f"C1：0.1µF（印字 104）→ {hole('l15')} と {hole('n15')}", "たて向き。向きは無い")],
     "ダイオードは向きを逆にすると動かない。付ける前に帯の位置をもう一度見る。"),
    ("PC817（IC）", RES + DIO, ("U1",), [
        (f"1 番 {hole('p19')}・2 番 {hole('p20')}・3 番 {hole('m20')}・4 番 {hole('m19')}", "丸い印（1 番）を左下に"),
        ("ソケットを使う時は、先にソケットだけはんだ付けする", "PC817 は全部終わってから差す（熱で傷めない）")],
     "足が 4 本とも穴に入っているか、裏から見て確かめてからはんだ付けする。"),
    ("電解コンデンサ C4", RES + DIO + ("U1",), ("C4",), [
        (f"− の足 → {hole('o11')}（上）", "帯の側"),
        (f"＋ の足 → {hole('q11')}（下）", "長い方の足")],
     "逆に付けると、電気を入れた時にふくらんだり破裂したりする。ここは 2 回確かめる。"),
    ("ESP32 のメスヘッダ 2 本", RES + DIO + ("U1", "C4"), ("ESP",), [
        (f"下のヘッダ → {hole('k10')}〜{hole('k24')}", "15 本の足ぜんぶ"),
        (f"上のヘッダ → {hole('a10')}〜{hole('a24')}（10 穴の ESP32）か {hole('b10')}〜{hole('b24')}（9 穴の ESP32）", "4 で数えた方。片方だけ"),
        ("ESP32 をヘッダに差した形のまま基板に乗せて、はんだ付けする", "まっすぐ付く。はんだ付けが終わったら ESP32 は抜いておく")],
     "ヘッダの足どうしは間がせまい。はんだを付けすぎて隣とくっつかないように、1 本ずつ少しずつ。"),
]

# ---- 裏の配線の段階（L.BARE の番号）----
B = {f"{a}-{b}": i for i, (a, b) in enumerate(L.BARE)}


def ix(*names):
    return tuple(B[n] for n in names)


B_STEPS = [
    ("長い線 2 本（GND と 12V）", (), ix("n1-n23", "q1-q14"), False, False, [
        (f"GND の線：{hole('n1')}〜{hole('n23')}（n 行を横に 23 穴）", "黒の線。PC817 の下（n19・n20）も通る"),
        (f"12V の線：{hole('q1')}〜{hole('q14')}（q 行を横に 14 穴）", "紫の線")],
     "長い裸線は、ペンチで引っぱってまっすぐにしてから置く。曲がっていると隣の穴にさわる。"),
    ("電源まわりの短い線", ix("n1-n23", "q1-q14"), ix("n1-o1", "n4-o4", "o9-q9", "n11-o11", "p14-q14"), False, False, [
        (f"{hole('n1')}〜{hole('o1')}", "⑩（アース）→ GND の線"),
        (f"{hole('n4')}〜{hole('o4')}", "D5 → GND の線"),
        (f"{hole('o9')}〜{hole('q9')}", "D5 の帯の側 → 12V の線"),
        (f"{hole('n11')}〜{hole('o11')}", "C4 の − → GND の線"),
        (f"{hole('p14')}〜{hole('q14')}", "R1 → 12V の線")],
     "部品の足をとなりの穴の方へ曲げて寝かせると、これが一番かんたん。"),
    ("ESP32 まわりの線", ix("n1-n23", "q1-q14", "n1-o1", "n4-o4", "o9-q9", "n11-o11", "p14-q14"),
     ix("k23-n23", "a24-b24", "b24-d24", "d19-d24", "d8-d19", "h19-m19", "i8-i13", "i13-k13", "j24-k24", "m9-n9"), False, False, [
        (f"{hole('k23')}〜{hole('n23')}", "ESP32 の GND → GND の線"),
        (f"{hole('a24')}〜{hole('b24')}・{hole('b24')}〜{hole('d24')}・{hole('d8')}〜{hole('d24')}", "3V3 → R2・R5（青の線。d 行は 8〜24 列を 1 本で）。a24 と b24 の両方につなぐので、ESP32 の幅がどちらでも届く"),
        (f"{hole('h19')}〜{hole('m19')}", "R2 → ESP32 の D27 → PC817 の 4 番"),
        (f"{hole('i8')}〜{hole('i13')}・{hole('i13')}〜{hole('k13')}", "R3・R4 → ESP32 の D34"),
        (f"{hole('m9')}〜{hole('n9')}", "R4 → GND の線"),
        (f"{hole('j24')}〜{hole('k24')}", "ESP32 の VIN（5V の入口）")],
     "ヘッダの足（k 行）にさわってよいのは k13・k19・k23・k24（あとで k15 も）だけ。ほかの足にはんだが流れていないか、ルーペで見る。"),
    ("PC817 とコイルの線", None, ix("m20-n20", "p18-p19", "p20-q20", "q24-r24"), False, False, [
        (f"{hole('m20')}〜{hole('n20')}", "PC817 の 3 番 → GND の線"),
        (f"{hole('p18')}〜{hole('p19')}", "R1 → PC817 の 1 番"),
        (f"{hole('p20')}〜{hole('q20')}", "PC817 の 2 番 → D1"),
        (f"{hole('q24')}〜{hole('r24')}", "D1 の帯の側 → ⑦（コイルの −）")],
     "q24・r24 はコイルの高い電圧が来る所。はんだをはみ出させない。"),
    ("センサー・水温・5V の線、被ふく線 1 本", None, ix("j3-n3", "i3-i4", "g2-g3", "g3-h3", "d4-f4", "e2-e4", "f8-f15", "f15-l15"), True, True, [
        (f"{hole('j3')}〜{hole('n3')}", "⑥（センサーの GND）→ GND の線"),
        (f"{hole('i3')}〜{hole('i4')}", "⑤（センサーの出力）→ R3"),
        (f"{hole('g2')}〜{hole('g3')}・{hole('g3')}〜{hole('h3')}", "③（MP1584 の 5V）→ ④（センサーの 5V）"),
        (f"{hole('d4')}〜{hole('f4')}・{hole('e2')}〜{hole('e4')}", "⑧（水温の線）→ R5・R6（緑の線）"),
        (f"{hole('f8')}〜{hole('f15')}・{hole('f15')}〜{hole('l15')}", "R6 → ESP32 の D32 → C1（緑の線）"),
        (f"被ふく線：{hole('g3')} → {hole('j24')}", "ビニールの付いた線で、g 行と h 行の間を通して渡す。両はしだけはんだ付け")],
     "これで裏の線は全部。次のページの表で、全部の線をもう一度見直す。"),
]
_all = set()
for i, st in enumerate(B_STEPS):
    if st[1] is None:
        B_STEPS[i] = (st[0], tuple(sorted(_all)),) + st[2:]
    _all |= set(B_STEPS[i][1]) | set(B_STEPS[i][2])
assert _all == set(range(len(L.BARE))), sorted(set(range(len(L.BARE))) - _all)

DESC = {"n1-n23": "GND の線", "q1-q14": "12V の線", "n1-o1": "⑩ → GND", "n4-o4": "D5 → GND", "o9-q9": "D5 → 12V",
        "n11-o11": "C4 の − → GND", "k23-n23": "ESP32 の GND → GND", "m20-n20": "PC817 の 3 番 → GND", "m9-n9": "R4 → GND",
        "j3-n3": "⑥ → GND", "a24-b24": "3V3（a と b をつなぐ）", "b24-d24": "3V3", "d19-d24": "3V3 → R2", "h19-m19": "R2 → D27 → PC817 の 4 番",
        "i8-i13": "R3・R4 → D34", "i13-k13": "→ ESP32 の D34", "i3-i4": "⑤ → R3", "g2-g3": "③ → 5V", "g3-h3": "5V → ④",
        "j24-k24": "ESP32 の VIN", "p14-q14": "12V → R1", "p18-p19": "R1 → PC817 の 1 番", "p20-q20": "PC817 の 2 番 → D1", "q24-r24": "D1 → ⑦",
        "d8-d19": "3V3 → R5", "d4-f4": "水温 → R5・R6", "e2-e4": "⑧ → 水温", "f8-f15": "R6 → D32", "f15-l15": "→ ESP32 の D32 → C1"}
assert set(DESC) == {f"{a}-{b}" for a, b in L.BARE}

# ---- テスターの表 ----
def HP(name):
    return f'<span class="pin">ヘッダの {name}</span>'


CHECKS = [
    (f"{W(9)} と {W(10)}", "0Ω ではない", "12V と GND がくっついていないか"),
    (f"{W(3)} と {W(2)}", "0Ω ではない", "5V と GND"),
    (f"{W(9)} と {W(3)}", "0Ω ではない", "12V と 5V（ここがくっついていると ESP32 が壊れる）"),
    (f"{HP('VIN')} と {W(4)}", "0Ω（ピー）", "5V の被ふく線"),
    (f"{HP('3V3')} と {HP('D27')}", "4.7kΩ", "R2"),
    (f"{W(5)} と {HP('D34')}", "2.2kΩ", "R3"),
    (f"{HP('D34')} と {W(6)}", "4.7kΩ", "R4"),
    (f"{W(7)} と {HP('D27')}", "つながっていない", "コイルの側と ESP32 の側が分かれているか"),
    (f"{W(8)} と {HP('3V3')}", "100Ω", "R5"),
    (f"{W(8)} と {HP('D32')}", "10kΩ", "R6"),
    (f"{HP('GND')} と {W(10)}", "0Ω（ピー）", "GND の線"),
]

TROUBLE = [
    ("電気を入れても ESP32 の LED が点かない", "⑨ と ⑩ が逆。ヒューズ。③ と ② の間が 5.0V か"),
    ("Wi-Fi「MapMiru-L500V」が出てこない", "ESP32 の向き（USB が右）と、上のヘッダの行（a か b）。書き込み直して、モニタの st で「マップ見る君 1.1.1」と出るか"),
    ("アプリで「接続」してもつながらない", "A5L（Android 9）などは、先に設定の Wi-Fi で MapMiru-L500V（パスワード molletxi）につないでからアプリを開く。ブラウザで http://192.168.4.1 も試す"),
    ("エンジンがかかっても回転 0", "⑦ の線と分けた所。PC817 の向き（丸い印が左下）。D1 の向き（帯が右）。⑨ に 12V が来ているか"),
    ("回転がふらつく・倍に出る", "⑦ の線を、プラグコードとコイルの太い線から離して通す"),
    ("負圧の数字がおかしい", "アプリの「設定」→ 負圧センサーの種類が「スズキ 18590-82C00」か。止まっている時に「大気で合わせる」。ホースの抜けと、取り場所（インマニ）"),
    ("水温が「センサーなし」", "⑧ の線が切れている。R5・R6 が付いていない。センサーのアースと ⑩ が同じエンジンにつながっているか"),
    ("水温の数字が合わない", "アプリの「設定」→「水温を合わせる」で、朝イチ（その日の気温）か、サーモが開いた時（上のホースが急に熱くなった時、だいたい 84℃）に押す。メーターにつながっていた線は外して、箱だけにつなぐ"),
    ("エンジンの調子が変わった", "見るだけなので点火は変わらないはず。⑦ の分けた所が、ほかの線や車体にさわっていないか。⑦ を外せば元どおり"),
    ("はんだが隣とくっついた", "はんだ吸い取り線を当てて、上からこてで温めると吸い取れる"),
]


def step_block(no, ttl, svg, items, tip, cap):
    return f'''<section class="step"><h3><span class="sn">{no}</span>{ttl}</h3>
<div class="srow">{fig(svg, cap, 'stepfig')}<div>{checks(items)}{note(tip)}</div></div></section>'''


fsteps = "".join(
    step_block(f"5-{i+1}", ttl, front(done, new), items, tip, "うすい部品はもう付けた物。<b class=r>赤い輪</b>の穴に、今の部品を差す")
    
    for i, (ttl, done, new, items, tip) in enumerate(F_STEPS))

bsteps = "".join(
    step_block(f"6-{i+1}", ttl, back(done, new, jump=jp, jump_new=jn), items, tip, "裏から見た所（左右が逆）。うすい線はもう張った線。<b class=r>赤い輪</b>から赤い輪まで張る")
    
    for i, (ttl, done, new, jp, jn, items, tip) in enumerate(B_STEPS))

BOM = [
    ("穴あき基板 5×7cm（24×18 穴）", "1 枚", "メーター用シラタキと同じ物"),
    ("ESP32 DevKit 30 ピン（ESP32-WROOM-32）", "1 個", "今使っているのと同じ型"),
    ("メスヘッダ 1×15", "2 本", "ESP32 を抜き差しするソケット"),
    ("P6KE18A", "1 本", "D5。電気の跳ね返りを止める"),
    ("電解コンデンサ 470µF 25V（足の間隔 5mm）", "1 個", "C4"),
    ("PC817", "1 個", "U1。4 ピンの IC ソケットもあると楽"),
    ("1N4007", "1 本", "D1"),
    ("抵抗 2.2kΩ 1/4W（赤 赤 黒 茶 茶）", "2 本", "R1・R3"),
    ("抵抗 4.7kΩ 1/4W（黄 紫 黒 茶 茶）", "2 本", "R2・R4"),
    ("抵抗 100Ω 1/4W（茶 黒 黒 黒 茶）", "1 本", "R5（水温）"),
    ("抵抗 10kΩ 1/4W（茶 黒 黒 赤 茶）", "1 本", "R6（水温）"),
    ("セラミックコンデンサ 0.1µF（印字 104）", "1 個", "C1（水温）"),
    ("MP1584（降圧モジュール）", "1 個", "12V を 5V に下げる。箱に貼る"),
    ("細い被ふく線（0.3〜0.5sq）", "数 m", "外への線と、5V の被ふく線"),
    ("ヒューズ 2A とホルダー", "1 組", "車の 12V → ⑨"),
    ("負圧センサー スズキ 18590-82C00（3 ピン）", "1 個", "ジムニー JA11 用。ホースと、インマニから取る口も"),
    ("水温センサー", "—", "エンジンに付いている純正の物をそのまま使う"),
    ("エレタップ、または熱収縮チューブ", "少し", "コイルの − から線を分ける所"),
    ("箱・両面テープ", "1 式", "車内に付ける"),
]
TOOLS = [
    ("はんだごて（30〜60W。温度調整付きなら 340℃くらい）", "こて台も"),
    ("はんだ（太さ 0.8mm くらい）", "やに入りの物"),
    ("ニッパー・ラジオペンチ・ワイヤーストリッパー", "足を切る・曲げる・線のビニールをむく"),
    ("テスター", "ブザー（導通）・Ω・直流 V が測れる物"),
    ("ルーペ（虫めがね）", "はんだがくっついていないか見る"),
    ("はんだ吸い取り線", "失敗した時に、はんだを吸い取る"),
    ("12V の電源", "マキタの 12V バッテリーでいい。ヒューズ 2A を入れる"),
    ("スマホ・OTG アダプタ・USB ケーブル", "書き込み（書き込む君）と、見る（MapMiru）"),
]

PAGE = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><title>マップ見る君 の作り方（1 枚基板）</title>
<style>
@page {{ size: A4; margin: 13mm 13mm 15mm 13mm; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: "Noto Sans CJK JP", sans-serif; font-size: 10.5pt; line-height: 1.6; color: #16181b; }}
h1 {{ font-size: 28pt; line-height: 1.15; margin: 0 0 6mm; }}
h2 {{ font-size: 17pt; margin: 0 0 3mm; padding-bottom: 2mm; border-bottom: 2.5px solid #16181b; break-after: avoid; }}
h2 .no {{ display: inline-block; background: #d3361b; color: #fff; border-radius: 6px; padding: 0 9px; margin-right: 8px; }}
h3 {{ font-size: 13pt; margin: 0 0 2mm; break-after: avoid; display: flex; align-items: center; gap: 8px; }}
h3 .sn {{ background: #16181b; color: #fff; border-radius: 5px; padding: 0 7px; font-size: 11pt; }}
p {{ margin: 0 0 2.5mm; }}
.lead {{ color: #444b52; }}
.pb {{ break-after: page; }}
section.chap {{ break-before: page; }}
section.step {{ break-inside: avoid; margin-bottom: 4mm; padding-bottom: 3mm; border-bottom: 1px dashed #c9ced4; }}
figure {{ margin: 0 0 3mm; break-inside: avoid; }}
figure svg {{ width: 100%; height: auto; display: block; }}
figure.half svg {{ width: 72%; margin: 0 auto; }}
figure.small svg {{ width: 82%; margin: 0 auto; }}
figure.stepfig svg {{ width: 100%; }}
.srow {{ display: grid; grid-template-columns: 60% 1fr; gap: 4mm; align-items: start; }}
.srow .ck b {{ font-size: 9.8pt; }}
.srow .note {{ font-size: 9.3pt; }}
figure.mini svg {{ width: 66%; margin: 0 auto; }}
figure.tiny svg {{ width: 52%; margin: 0 auto; }}
figcaption {{ font-size: 9pt; color: #59616a; margin-top: 1mm; text-align: center; }}
b.r {{ color: #d3361b; }}
.ck {{ list-style: none; padding: 0; margin: 0 0 2.5mm; }}
.ck li {{ display: flex; gap: 8px; padding: 1.3mm 0; border-bottom: 1px solid #e1e4e7; break-inside: avoid; }}
.ck .box {{ flex: none; width: 4.2mm; height: 4.2mm; border: 1.6px solid #16181b; border-radius: 1mm; margin-top: 0.9mm; }}
.ck b {{ font-weight: 700; }}
.ck p {{ margin: 0; color: #59616a; font-size: 9.5pt; }}
.note {{ border-left: 4px solid #d3361b; background: #f6f2f0; padding: 2mm 3mm; margin: 0 0 3mm; font-size: 10pt; border-radius: 0 6px 6px 0; break-inside: avoid; }}
.note.warn {{ background: #fff1ec; border-color: #c62828; }}
.note.info {{ border-color: #2563c9; background: #eef3fb; }}
table {{ width: 100%; border-collapse: collapse; margin: 0 0 3mm; font-size: 9.8pt; }}
th, td {{ border-bottom: 1px solid #d4d8dc; padding: 1.6mm 2mm; text-align: left; vertical-align: top; }}
th {{ border-bottom: 1.6px solid #16181b; font-size: 9pt; color: #59616a; }}
tr {{ break-inside: avoid; }}
table.ckt td:first-child {{ width: 7mm; }}
.hole {{ display: inline-block; font-weight: 700; border: 1.3px solid #16181b; border-radius: 4px; padding: 0 4px; line-height: 1.35; background: #fff; white-space: nowrap; }}
.wn {{ display: inline-grid; place-items: center; min-width: 6mm; height: 6mm; padding: 0 1.2mm; border-radius: 999px; color: #fff; font-weight: 800; font-size: 10pt; vertical-align: -1mm; }}
.k-car {{ background: #e07b00; }} .k-mp {{ background: #2563c9; }} .k-pwr {{ background: #c62828; }}
.pin {{ font-weight: 700; border-bottom: 2px solid #2563c9; white-space: nowrap; }}
.cover {{ display: flex; flex-direction: column; min-height: 240mm; }}
.cover figure svg {{ width: 90%; margin: 0 auto; }}
.cover .kicker {{ font-size: 12pt; color: #d3361b; font-weight: 700; margin-bottom: 2mm; }}
.flow {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 4mm 0; }}
.flow div {{ border: 1.6px solid #16181b; border-radius: 3mm; padding: 2mm 2.5mm; font-size: 9pt; line-height: 1.45; }}
.flow b {{ display: block; font-size: 10.5pt; }}
.meta {{ margin-top: auto; font-size: 9.5pt; color: #59616a; border-top: 1px solid #d4d8dc; padding-top: 3mm; }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; }}
.gl {{ margin: 0; }} .gl dt {{ font-weight: 700; }} .gl dd {{ margin: 0 0 1.2mm 0; color: #444b52; }}
.cbox {{ display: inline-block; width: 4mm; height: 4mm; border: 1.6px solid #16181b; border-radius: 1mm; vertical-align: -0.8mm; }}
</style></head><body>

<section class="cover">
  <div class="kicker">素人でも作れる 製作マニュアル</div>
  <h1>マップ見る君 の作り方<br><span style="font-size:17pt">5×7cm の穴あき基板 1 枚版</span></h1>
  <p class="lead" style="font-size:11.5pt">L500V の回転・負圧・水温を読んで、点火マップの上で「今どこを走っているか」をスマホや A5L に出す箱。点火にはさわらない（見るだけ）。このマニュアルの順番どおりにやれば、電子工作をやったことがなくても作れる。終わった所は □ に印を付けていく。</p>
  <div class="flow">
    <div><b>入力</b>コイルの −・負圧センサー・水温センサー・車の 12V</div>
    <div><b>基板の下半分・左</b>PC817 で火花を拾う。負圧と水温の電圧を ESP32 に合わせる</div>
    <div><b>基板の上半分</b>ESP32 が回転・負圧・水温を計る</div>
    <div><b>出力</b>Wi-Fi でスマホ・A5L のアプリに出す</div>
  </div>
  {fig(FULL_NEW, "できあがりの部品面。丸い番号は、外へ線を出す穴（青＝MP1584 へ、橙＝センサーとコイルへ、赤・黒＝車の 12V とアース）")}
  <div class="meta">ファーム マップ見る君 1.1.1 ／ アプリ MapMiru 1.2.0 ／ 製作者 Naohisa Akiyama<br>
  もくじ：1 安全のこと・道具 ／ 2 部品 ／ 3 基本のわざ ／ 4 ESP32 の幅を数える ／ 5 部品を付ける ／ 6 裏の配線 ／ 7 外への線 ／ 8 テスターで確かめる ／ 9 5V に合わせる・書き込み ／ 10 机で試す ／ 11 車に付ける ／ 12 見る ／ 13 困った時 ／ 付録</div>
</section>

<section class="chap">
  <h2><span class="no">1</span>安全のこと・道具</h2>
  {note("<b>はんだごては 300℃以上になる。</b>使わない時は必ずこて台に置く。コードを引っかけない。はんだの煙は吸わないように、窓を開ける。", "warn")}
  {note("<b>ESP32 は 5V より高い電気で壊れる。</b>9 の手順で 5.0V を確かめるまで、ESP32 を基板に差さない。", "warn")}
  {note("<b>コイルの − は、火花の時に数百 V になる。</b>車の配線はキーを抜いてから。エンジンがかかっている間は ⑦ の線にさわらない。", "warn")}
  {note("<b>12V には必ずヒューズ 2A を入れる。</b>机で試す時もマキタのバッテリーとの間に入れる。部品の足を切る時は、足が飛ぶので手で押さえる。", "warn")}
  <h3>使う道具</h3>
  {checks(TOOLS)}
  <h3>出てくる言葉</h3>
  <dl class="gl two">
    <div><dt>GND（グランド）</dt><dd>マイナス側、0V の線。車ではアース（車体）</dd>
    <dt>12V</dt><dd>車のバッテリーの電気</dd>
    <dt>5V・3V3</dt><dd>ESP32 が使う電気。5V は MP1584 で作る。3V3（3.3V）は ESP32 が自分で作る</dd></div>
    <div><dt>ショート</dt><dd>つながってはいけない所が、はんだなどでくっつくこと</dd>
    <dt>ヘッダ</dt><dd>ESP32 を抜き差しするソケット</dd>
    <dt>裸線・被ふく線</dt><dd>ビニールの無い線と、ビニールの付いた線</dd></div>
  </dl>
</section>

<section class="chap">
  <h2><span class="no">2</span>部品</h2>
  <p class="lead">そろったら □ に印。抵抗はみんな 1/4W の 5 本線（誤差 1%・茶の帯）。</p>
  {table(["", "部品", "数", "メモ"], [['<span class="cbox"></span>', a, b, c] for a, b, c in BOM], "ckt")}
  <h3>書き込みとアプリ</h3>
  {checks([("MolletXi_MapMon.merged.bin（1.1.1）", "書き込みページ https://noixi749.github.io/Mollet-Xi/flash/ の「マップ見る君」"), ("アプリ MapMiru.apk（1.2.0）", "https://noixi749.github.io/Mollet-Xi/apk/MapMiru.apk"), ("スマホの「書き込む君」", "ESP32 にファームを書き込むアプリ")])}
</section>

<section class="chap">
  <h2><span class="no">3</span>基本のわざ</h2>
  <h3>穴の番地の読み方</h3>
  <p>穴は「行（よこ）」と「列（たて）」で呼ぶ。基板は長い方を横にして使い、行は上から a〜r、列は左から 1〜24。このマニュアルの {hole("p19")} は「p 行の 19 列目」。</p>
  {fig(S.fig_grid(), "", "tiny")}
  <h3>はんだ付けのしかた</h3>
  <p>部品を表から差して、裏で足を少し広げて落ちないようにする。裏からはんだ付けして、余った足はニッパーで切る（裸線に使うので捨てない）。</p>
  {fig(S.fig_solder())}
  <h3>裸線の張り方</h3>
  {fig(S.fig_bare(), "", "tiny")}
</section>

<section class="chap">
  <h2><span class="no">3</span>基本のわざ（つづき）</h2>
  <h3>部品の見分け方と向き</h3>
  <p>抵抗以外は向きがある。<b>向きを間違えると動かない・壊れる</b>ので、差したらはんだ付けの前にもう一度見る。</p>
  {fig(S.fig_parts(), "", "mini")}
  <h3>テスターの使い方</h3>
  {fig(S.fig_tester())}
  <p>Ω や ブザーで測る時は、<b>必ず電気を切ってから</b>。電気が入っている所で Ω を測ると、テスターが壊れることがある。</p>
</section>

<section class="chap">
  <h2><span class="no">4</span>ESP32 の幅を数える（最初に 1 回）</h2>
  <p class="lead">ESP32 DevKit は、物によって左右の足の間がちがう。上のヘッダを付ける行がこれで決まる。</p>
  {checks([("メスヘッダ 2 本を ESP32 の足に差す", "ヘッダを付けたまま、穴あき基板の上に乗せる"), (f"下の足を {hole('k10')}〜{hole('k24')} に合わせる", "アンテナ（金属の四角の先の、模様だけの所）を左、USB を右"), ("上の足が何行目に来るか見る", f"足の間が穴 10 個分（25.4mm）なら上は <b>a 行</b>。9 個分（22.9mm）なら上は <b>b 行</b>"), ("a か b か、ここに書いておく：　＿＿＿ 行", "")])}
  {note("どちらの幅でも同じように動くように、3V3 の所だけ a24 と b24 の両方につないである。ほかは同じ。", "info")}
  {fig(FULL_NEW, "ESP32（青い点線）は上から差す。下のヘッダは k 行、上は a 行か b 行の片方")}
</section>

<section class="chap">
  <h2><span class="no">5</span>部品を付ける</h2>
  <p class="lead">背の低い物から順に付ける。1 段ずつ、差す → 向きを見る → 裏ではんだ付け → 足を少し残して切る。</p>
  {fsteps}
</section>

<section class="chap">
  <h2><span class="no">6</span>裏の配線</h2>
  <p class="lead">基板を裏返して作業する。<b>裏から見ると左右が逆になる</b>（図の上の数字も 24 → 1 と並ぶ）。線の色は役目の目印で、実物はどれも裸線：黒＝GND、紫＝12V、赤＝5V、青＝3V3、橙＝コイルの −、茶＝そのほか。</p>
  {bsteps}
</section>

<section class="chap">
  <h2><span class="no">6</span>裏の配線（できあがり）</h2>
  {fig(back(tuple(range(len(L.BARE))), (), jump=True, attaches=True), "裏の配線のできあがり（裏から見た所）。点線の丸は、上のヘッダが b 行の時の足")}
  {checks([("隣どうしで違う線の所に、はんだがくっついていない", f"{hole('m19')} と {hole('m20')}、{hole('p19')} と {hole('p20')}（PC817 の足どうし）、{hole('h3')}・{hole('i3')}・{hole('j3')}、{hole('k15')} のとなりのヘッダの足"), ("線の通る穴が、全部はんだでつながっている", "両はしだけ止まっていて、間が浮いていないか"), ("付録の「裏の線の一覧」と見比べて、全部ある", "")])}
</section>

<section class="chap">
  <h2><span class="no">7</span>外への線</h2>
  <p class="lead">丸い番号の穴に、被ふく線を表からはんだ付けする。①〜③ は MP1584 へ、④〜⑥ は負圧センサーへ、⑦ はコイルの − へ、⑧ は水温センサーへ、⑨ ⑩ は車の 12V とアースへ。</p>
  {table(["番号", "穴", "行き先"], [[wn(n, k), hole(h), E(d)] for n, h, d, k, _ in L.ATTACH])}
  {fig(F.mp1584(), "MP1584 の 3 本。OUT− は使わない。MP1584 は箱の中に両面テープで貼る", "small")}
  {note("負圧センサー（スズキ 18590-82C00）は 3 ピン：5V・出力・GND。どのピンがどれかは本体の刻印か商品ページで確かめる。わからない時はつながずに確かめてから（5V をまちがった足に入れると壊れることがある）。⑦ の線は、プラグコードやコイルの太い線から離して通す。")}
  {note("⑨ ⑩ は外へ出す太めの線（0.5sq くらい）。⑨ は赤、⑩ は黒にしておくと逆につなぎにくい。振動で根元が折れやすいので、基板の空いた穴に結束バンドを通して線を止めるか、根元をホットボンドで固める。先にギボシ端子か 2 ピンのコネクタを付けておくと、箱を外す時に楽。", "info")}
</section>

<section class="chap">
  <h2><span class="no">8</span>テスターで確かめる（電気を入れる前）</h2>
  <p class="lead">ESP32 は差さないで、⑨ ⑩ に何もつながない状態で測る。「ヘッダの ○○」は、メスヘッダのその足の穴にテスターの棒を差す。<b>ひとつでも合わなければ、電気を入れずに 6 の裏の配線を見直す。</b></p>
  {table(["", "テスターの棒を当てる所", "こうなれば OK", "見ている所"], [['<span class="cbox"></span>', a, f"<b>{c}</b>", d] for a, c, d in CHECKS], "ckt")}
  {note("「0Ω ではない」は、ブザーが鳴らなければ OK。数字が少しずつ動く所（コンデンサがある所）は、止まった数字を見る。", "info")}
</section>

<section class="chap">
  <h2><span class="no">9</span>5V に合わせる・書き込み</h2>
  <h3>MP1584 を 5.0V にする（ESP32 を差す前に必ず）</h3>
  {checks([("ESP32 は差さずに、⑨ に 12V、⑩ に − をつなぐ", "マキタの 12V に、ヒューズ 2A を挟んで。＋ と − を逆にしない"), ("テスターを直流 V にして、③ と ② の間を測る", "MP1584 の小さいネジを回して、5.0V にする。回しても変わらない時は、多めに回す（20 回くらい回る物がある）"), ("ヘッダの VIN と GND の間も 5.0V", "被ふく線が届いているか"), ("12V を外して、ESP32 を差す", "アンテナを左、USB を右。上の足は 4 で決めた行")])}
  <h3>書き込み</h3>
  {checks([("書き込みページで MolletXi_MapMon.merged.bin を落とす", "https://noixi749.github.io/Mollet-Xi/flash/ の「マップ見る君」（1.1.1）"), ("ESP32 をスマホに OTG でつないで、書き込む君で書く", "⑨ の 12V は外しておく。基板に差したままでいい"), ("書き込む君のモニタで st と打つ", "「マップ見る君 1.1.1」と出れば OK")])}
</section>

<section class="chap">
  <h2><span class="no">10</span>机で試す</h2>
  {checks([("⑨ にマキタの 12V（ヒューズ 2A を挟む）、⑩ に −", "ESP32 の青い LED がゆっくり点滅すれば OK（回転が来ていない時の点滅）"), ("⑦ の線の先を ⑩ に、ちょんちょんと何回かさわらせる", "モニタの st で「パルス」の数が増えれば、回転の入口は OK（離した時に 1 回数える）"), ("負圧センサーを 3 本つなぐ（④ 5V・⑤ 出力・⑥ GND）", ""), ("st で負圧が 95〜105kPa くらい（大気のまま）", "D34 は 1770mV くらい。センサーの口を吸うと下がれば OK"), ("⑧ と ⑩ の間に 100Ω の抵抗をつなぐ", "st の水温が 70℃くらいに出れば、水温の入口は OK（目安の曲線の値）"), ("スマホの Wi-Fi に「MapMiru-L500V」が出る", "アプリ MapMiru を開いて「接続」。回転 0 で画面が出れば OK")])}
  {note("負圧センサーの種類は、初めから「スズキ 18590-82C00」になっている（アプリの「設定」で変えられる）。このセンサーは大気で約 2.6V、0.0025V/mmHg として計算している。ずれる時は、エンジンを止めてキー ON の時に「設定」→「大気で合わせる」を押す。", "info")}
</section>

<section class="chap">
  <h2><span class="no">11</span>車に付ける</h2>
  <p class="lead">点火は純正のまま。コイルの − から細い線を 1 本分けて取るだけで、純正の線は切らない。作業はキーを抜いてから。</p>
  {fig(F.car_mm(), "コイルの − から ⑦ を分けて取る。電源と負圧センサー")}
  {checks([("箱を車内に付ける", "線は箱の外へまとめて出す。MP1584 は箱の中に貼る"), ("IG の 12V をヒューズ 2A を通して ⑨ へ。エンジンのアースを ⑩ へ", "キー ON で 12V が来る線から取る"), ("コイルの − から細い線を分けて ⑦ へ", "コイルの細い端子のうち、イグナイターへ行く方。分けた所はテープか熱収縮チューブで巻く"), ("負圧センサーのホースを、インマニの負圧から取る", "デスビの負圧進角のホースではない。センサーはエンジンの熱から離して止める"),
    ("純正の水温センサーの線を ⑧ へ", "メーターにつながっていた線は外して、箱だけにつなぐ。センサーはエンジンでアースされている"), ("エンジンをかけて、回転が出るか見る", "アイドルの回転くらいの数字が出て、吹かすと上がれば OK")])}
</section>

<section class="chap">
  <h2><span class="no">12</span>見る</h2>
  <p>アプリの画面は、右に正方形の点火マップ、左にタコ（回転）と数字（負圧・水温・進角・最大回転）。マップの黄色い枠が今いるマス、白い点が今の位置。</p>
  {checks([("MapMiru.apk（1.2.0）を入れる", "https://noixi749.github.io/Mollet-Xi/apk/MapMiru.apk"), ("箱の電源を入れて、アプリを開く", "「MapMiru-L500V につなぎますか」と出たら「接続」"), ("A5L で見る時", "Android 9 なので、先に A5L の設定 → Wi-Fi で MapMiru-L500V（パスワード molletxi）につないでから、アプリを開く"), ("「全画面」で横向き", "画面はつけっぱなしになる。「進角」を押すと「滞在」に変わり、どのマスに何％いたかが出る"), ("「デモ」を押すと、箱が無くても動く", "走っているつもりで回転・負圧・水温が動く。見た目を確かめる時に。もう一度押すと止まる")])}
  <h3>専用スマホにする（エンジンをかけたら勝手に開く）</h3>
  {checks([("アプリの「設定」→「自動で開く：入」", "専用のスマホ（Xperia など）にする時"), ("その下の「許可する」を全部押す", "他のアプリの上に重ねて表示・通知・全画面の通知、と「電池の最適化から外す」"), ("スマホの Wi-Fi 設定で、一度 MapMiru-L500V（パスワード molletxi）につないで保存", "次からは自動でつながる。「インターネットに接続していません」と出たら「このまま接続」"), ("画面ロックは「なし」にする", ""), ("スマホは車の USB（キー ON で電気が来る所）で充電する", "エンジンをかける（充電が始まる）と画面が勝手に出て、全画面・横向き。エンジンを切って 20 秒で閉じる")])}
  {note("水温は、黄色が 95℃、赤が 100℃から。60℃より下は青（冷えている）。色の温度は「設定」→「水温の色」で変えられる。数字が合わない時は「設定」→「水温を合わせる」：朝イチにその日の気温、サーモが開いた時（上のホースが急に熱くなった時）に 84℃ を入れて押す。", "info")}
  {note("マップの進角の数字は、SHIRATAKI 4スト の仮のマップの値。点火は純正のままなので、実際の点火時期ではない。わかるのは「今どのマスにいるか」と「どのマスに長くいたか」。", "info")}
  <h2 style="margin-top:8mm"><span class="no">13</span>困った時</h2>
  {table(["こうなった", "見る所"], [[f"<b>{a}</b>", b] for a, b in TROUBLE])}
  <p>ESP32 の青い LED：点きっぱなし＝回転が来ている、ゆっくり点滅＝回転が来ていない。おかしい時は、モニタの st の画面とアプリの画面を送ってくれれば見る。</p>
</section>

<section class="chap">
  <h2><span class="no">付録</span>部品の穴の一覧</h2>
  {table(["記号", "部品", "穴", "向き"], [
    ["R1", "2.2kΩ（赤 赤 黒 茶 茶）", f"{hole('p14')} {hole('p18')}", "無い"],
    ["R2", "4.7kΩ（黄 紫 黒 茶 茶）", f"{hole('d19')} {hole('h19')}", "無い"],
    ["R3", "2.2kΩ（赤 赤 黒 茶 茶）", f"{hole('i4')} {hole('i8')}", "無い"],
    ["R4", "4.7kΩ（黄 紫 黒 茶 茶）", f"{hole('i9')} {hole('m9')}", "無い"],
    ["D5", "P6KE18A", f"{hole('o4')} {hole('o9')}", "帯を右（o9）"],
    ["D1", "1N4007", f"{hole('q20')} {hole('q24')}", "帯を右（q24）"],
    ["U1", "PC817", f"1 {hole('p19')} 2 {hole('p20')} 3 {hole('m20')} 4 {hole('m19')}", "丸い印を左下"],
    ["C4", "470µF 25V", f"− {hole('o11')} ＋ {hole('q11')}", "− の帯を上"],
    ["R5", "100Ω（茶 黒 黒 黒 茶）", f"{hole('d4')} {hole('d8')}", "無い"],
    ["R6", "10kΩ（茶 黒 黒 赤 茶）", f"{hole('f4')} {hole('f8')}", "無い"],
    ["C1", "0.1µF（104）", f"{hole('l15')} {hole('n15')}", "無い"],
    ["ESP32", "メスヘッダ 2 本", f"{hole('k10')}〜{hole('k24')} と、{hole('a10')}〜{hole('a24')} か {hole('b10')}〜{hole('b24')}", "USB を右"],
  ])}
  <h2 style="margin-top:6mm"><span class="no">付録</span>裏の線の一覧</h2>
  {table(["", "穴（〜は間を全部）", "線"], [['<span class="cbox"></span>', f"{hole(a)}〜{hole(b)}", DESC[f"{a}-{b}"]] for a, b in L.BARE] + [['<span class="cbox"></span>', f"{hole('g3')} → {hole('j24')}", "被ふく線（5V）"]], "ckt")}
</section>

</body></html>'''

if __name__ == "__main__":
    open("manual.html", "w", encoding="utf-8").write(PAGE)
    print(len(PAGE))
