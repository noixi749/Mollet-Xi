# SHIRATAKI 4スト の作り方（ページを作る）
import html
import layout as L
import render as R
import figs as F

E = html.escape


def fig(svg, cap, big=False):
    return f'<figure class="fig{" big" if big else ""}"><div class="scroll fs">{svg}</div><figcaption><span>{cap}</span><button type="button" class="zb" aria-pressed="false">大きくする</button></figcaption></figure>'


def steps(prefix, items):
    li = []
    for i, it in enumerate(items):
        tt, dd = it if isinstance(it, tuple) else (it, "")
        li.append(f'<li><label><input type="checkbox" id="{prefix}{i+1}"><span class="t">{tt}</span>{f"<span class=d>{dd}</span>" if dd else ""}</label></li>')
    return '<ul class="steps">' + "".join(li) + "</ul>"


def hole(h):
    return f'<span class="hole">{h}</span>'


def wn(n, kind):
    return f'<span class="wn k-{kind}">{n}</span>'


KIND = {n: k for n, _, _, k, _ in L.ATTACH}


def W(n):
    return wn(n, KIND[n])


# ---- 図 ----
W1, H1, o1 = R.front()
FRONT = R.svg(W1, H1, o1, "サブ基板の部品面")
W2, H2, o2 = R.back()
BACK = R.svg(W2, H2, o2, "サブ基板の裏（はんだ面）")

# ---- 部品表（付ける順）----
NAME = {"R": "抵抗", "D": "ダイオード", "C": "セラミックコンデンサ", "Q": "トランジスタ", "U": "IC"}
ORDER = ["R", "D", "C", "U", "Q"]
DIR = {"D1": "帯（黒い線）を下（q7）", "D2": "帯を上（n6）", "U1": "くぼみを左。● の足（1 番）が左下 j5",
       "Q1": "平らな面を下（手前）。左から E・C・B", "Q2": "平らな面を下（手前）。左から E・C・B"}
rows = []
for k in ORDER:
    for p in L.PARTS:
        if p["kind"] != k:
            continue
        pins = " ".join(f'{hole(v)}' if k in "RDC" else f'{pn}{hole(v)}' for pn, v in p["pins"].items())
        col = R.RTXT.get(p["val"], "印字 104" if k == "C" else "")
        rows.append(f'<tr><td><b>{p["id"]}</b></td><td>{p["val"]}</td><td>{col}</td><td class="hs">{pins}</td><td>{DIR.get(p["id"], "向きは無い" if k in "RC" else "")}</td></tr>')
PARTS_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>記号</th><th>部品</th><th>色・印字</th><th>穴</th><th>向き</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>"

# ---- 裏の配線（まとめて書く）----
BW = [
    ("5V の線", "a2〜a23（a 行を横に全部）", "上の端の 1 本。①・⑬ と R2・C1・R9 の上の足、2SA1015 の E がここにつながる"),
    ("GND の線", "r1〜r24（r 行を横に全部）", "下の端の 1 本"),
    ("GND の縦線", "c9〜r9（9 列を縦に）、c8〜c10", "LM393 の 4・5 番と R3・C1 の GND"),
    ("LM393 の電源", "a5〜g5", "8 番 → 5V の線"),
    ("基準（約 0.05V）", "e7〜h7、h6〜h7、h6〜j6、f7〜f8", "R2・R3 → LM393 の 6 番と 2 番。IC の下を通る"),
    ("LM393 の 5・4 番 → GND", "g8〜g9、j8〜j9", "隣の縦線へ 1 穴ずつ"),
    ("出口（D27 へ）", "j1〜j5、i3〜k3", "LM393 の 1 番 → ④・R4・R5"),
    ("3V3", "c3〜e3", "②・R4・ジャンパ"),
    ("入口（ピックアップ）", "j7〜n7、n6〜n7、m1〜m3", "LM393 の 3 番 → R1・R5・D1・D2、⑩ → R1"),
    ("ダイオード → GND", "q7〜r7、q6〜r6、q1〜r1", "D1・D2 の下の足、⑪"),
    ("2SA1015 まわり", "a12〜e12、e13〜f13、e14〜f14、e14〜e15", "E → 5V、C → R10、B → R8・R9"),
    ("2SC1815 まわり", "j14〜l14、l13〜r13、l15〜m15、l15〜l16、k16〜l16、q15〜r15", "C ← R8、E → GND、B ← R6・R7"),
    ("ゲート（⑫）", "i12〜j12、j12〜j13、n12〜n13", "R10・R11 → ⑫、R11 の下 → GND"),
    ("D25（⑤）", "f16〜g16", "⑤ → R6"),
    ("ESP32 の GND・5V", "q11〜r11、a2〜b2", "③ と ①"),
    ("電池", "c18〜c19、g18〜g19、g19〜i19、h18〜h19、j18〜r18、m19〜r19", "⑨ → R14 → ⑦・C2・R15 → GND"),
    ("負圧", "f21〜g21、k21〜m21、l21〜l22、q21〜r21、a21〜b21、q22〜r22", "⑭ → R12 → ⑥・R13 → GND、⑬ は 5V、⑮ は GND"),
    ("水温", "d23〜d24、h23〜i23、h23〜h24、m23〜n23、m23〜m24、p23〜r23", "ジャンパ → R16 → ⑯・R17 → ⑧・C3 → GND"),
]
BARE_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>線</th><th>穴（〜は間を全部）</th><th>つなぐ物</th></tr></thead><tbody>' + "".join(
    f"<tr><td><b>{a}</b></td><td class=hs>{b}</td><td>{c}</td></tr>" for a, b, c in BW) + "</tbody></table></div>"

# 裸線の数の確認（表に全部あるか）
import re as _re
_rng = [(_m.group(1), _m.group(2)) for _, b, _ in BW for _m in _re.finditer(r"([a-r]\d+)〜([a-r]\d+)", b)]
_cov = [set(L.line_holes(a, b)) for a, b in _rng]
_missing = [f"{a}〜{b}" for a, b in L.BARE if not any(set(L.line_holes(a, b)) <= c for c in _cov)]
_extra = [f"{a}〜{b}" for a, b in _rng if not any(set(L.line_holes(a, b)) <= set(L.line_holes(x, y)) | set().union(*[set(L.line_holes(p, q)) for p, q in L.BARE if set(L.line_holes(p, q)) & set(L.line_holes(a, b))]) for x, y in L.BARE)]
assert not _missing, _missing
# 表にあって、配置に無い線（穴の全部が配置の裸線で覆われていること）
_allh = set().union(*[set(L.line_holes(a, b)) for a, b in L.BARE])
_bad = [f"{a}〜{b}" for a, b in _rng if not set(L.line_holes(a, b)) <= _allh]
assert not _bad, _bad

# ---- 外への線 ----
WIRE = {1: "細い線", 2: "細い線", 3: "細い線", 4: "細い線", 5: "細い線", 6: "細い線", 7: "細い線", 8: "細い線", 9: "細い線（箱の中）",
        10: "細い線（よる）", 11: "細い線（10 とよる）", 12: "細い線（短く）", 13: "細い線", 14: "細い線", 15: "細い線", 16: "細い線"}
OUT_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>番号</th><th>穴</th><th>行き先</th><th>線</th></tr></thead><tbody>' + "".join(
    f"<tr><td>{wn(n, k)}</td><td>{hole(h)}</td><td>{E(d)}</td><td>{WIRE[n]}</td></tr>" for n, h, d, k, _ in L.ATTACH) + "</tbody></table></div>"

CHECKS = [
    ("1", "3", "0Ω ではない", "5V と GND のショート"),
    ("2", "3", "0Ω ではない", "3V3 と GND のショート"),
    ("9", "1", "200kΩ 以上（0Ω ではない）", "12V と 5V のショート（ESP32 が壊れる）"),
    ("9", "7", "100kΩ", "R14"),
    ("7", "3", "22kΩ", "R15（C2 があるので数字が動いてから止まる）"),
    ("14", "6", "2.2kΩ", "R12"),
    ("6", "3", "4.7kΩ", "R13"),
    ("2", "16", "100Ω", "R16"),
    ("16", "8", "10kΩ", "R17"),
    ("12", "3", "約 1kΩ", "R11"),
    ("1", "13", "0Ω", "5V の線"),
    ("3", "15", "0Ω", "GND の線"),
    ("3", "11", "0Ω", "GND の線"),
]
CHECK_TABLE = '<div class="tw"><table class="stack test"><thead><tr><th>テスターの棒</th><th>こうなれば OK</th><th>見ている所</th></tr></thead><tbody>' + "".join(
    f"<tr><td>{W(int(a))} と {W(int(b))}</td><td><b>{c}</b></td><td>{d}</td></tr>" for a, b, c, d in CHECKS) + "</tbody></table></div>"

TROUBLE = [
    ("アプリでつながらない", "ESP32 の青い LED が付くか。書き込み直して、モニタで st が 1.3.0 か。スマホの Bluetooth と「付近のデバイス」の許可"),
    ("エンジンがかかっても回転 0", "切りかえスイッチが「箱」か。⑩⑪ の線。アプリの「パルスの向き」を立ち上がりにしてみる"),
    ("回転がふらつく・とぶ", "⑩⑪ の線をよって、プラグコードとコイルから離す。⑩ と ⑪ を入れかえてみる"),
    ("火が飛ばない", "⑫ の線と IGBT の向き（G・C・E）。モニタで test 3000 にして、⑫ と ③ の間が 0V から数 V に上がるか"),
    ("タイミングライトの角度がふらつく", "⑩ と ⑪ を入れかえる。位置合わせをやり直す"),
    ("負圧が 100 から動かない", "アプリの負圧センサーの種類。ホースの抜け。センサーの 3 本の並び（5V・出力・GND）"),
    ("負圧がアイドルで 90 以上", "ホースの取り場所（インマニ。デスビの負圧ではない）"),
    ("水温が「センサーなし」", "⑯ の線が切れている、R16 が付いていない。センサーのアースと J1 の GND が同じエンジンにつながっているか"),
    ("水温の数字が合わない", "お湯で校正（11 の手順）。引き上げ抵抗の数字（100）がアプリと合っているか"),
    ("純正に戻したい", "エンジンを止めて切りかえスイッチを「純正」に倒す。箱はそのままでいい"),
]
TROUBLE_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>こうなった</th><th>見る所</th></tr></thead><tbody>' + "".join(
    f"<tr><td><b>{a}</b></td><td>{b}</td></tr>" for a, b in TROUBLE) + "</tbody></table></div>"

PAGE = f'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SHIRATAKI 4スト の作り方</title>
<meta name="claude:search" content="ESP32 と穴あき基板で作る、車のエンジンの点火をマップで決めて、水温・回転・負圧をスマホに出す箱の製作手順書。穴の番地つきの部品配置図と裏の配線図、外への線の表、テスターでの確かめ方、書き込み、車への配線と最初の合わせ方を作業順に並べた整備書風のページ。チェックした所は残る。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=BIZ+UDPGothic:wght@400;700&family=Sofia+Sans+Condensed:wght@700;800&display=swap" rel="stylesheet">
<style>
/* VOICE: 製作マニュアル。手を動かす順に、穴の番地まで正確に。飾らない
   COLOUR and TYPE: 白い紙・墨・朱 1 色。線の印は 3 色（ESP32＝青・12V＝赤・車＝橙）／BIZ UDPGothic と Sofia Sans Condensed */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#101214);--ink:light-dark(#16181b,#eceeef);--mut:light-dark(#59616a,#9da5ac);--line:light-dark(#d4d8dc,#2d3237);--sunk:light-dark(#f2f3f4,#181b1e);--acc:light-dark(#d3361b,#ff6a46)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "BIZ UDPGothic","Hiragino Kaku Gothic ProN","Yu Gothic UI","Noto Sans CJK JP",system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{line-height:1.2;text-wrap:balance;margin:0}}h2{{font-size:clamp(24px,3.4vw,32px)}}h3{{font-size:19px;margin-top:22px}}
p{{margin:0}}a{{color:var(--acc)}}
.band{{padding:clamp(28px,4vw,56px) max(4vw,16px)}}.in{{max-width:1000px;margin:0 auto}}.alt{{background:var(--sunk)}}
pre,.scroll{{overflow-x:auto}}.scroll a{{flex:none}}code{{overflow-wrap:anywhere}}html{{scroll-padding-top:70px}}
:focus-visible{{outline:3px solid var(--acc);outline-offset:2px}}
.lead{{margin-top:10px;max-width:66ch;color:var(--mut)}}
.wn{{display:inline-grid;place-items:center;min-width:26px;height:26px;padding:0 5px;border-radius:999px;color:#fff;font:800 14px "Sofia Sans Condensed",sans-serif;vertical-align:-2px}}
.k-car{{background:#e07b00}}.k-pwr{{background:#c62828}}.k-esp{{background:#2563c9}}
.hole{{display:inline-block;font:800 15px/1 "Sofia Sans Condensed",sans-serif;border:1.5px solid var(--ink);border-radius:5px;padding:3px 5px 2px;background:var(--bg);white-space:nowrap}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head>
<body>
<style>
.top h1{{font-size:clamp(32px,5vw,48px);line-height:1.1}}
.meta{{margin-top:8px;font-size:14px;color:var(--mut)}}
.flow{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-top:24px}}
.fc{{border:2px solid var(--ink);border-radius:14px;padding:14px 16px;background:var(--bg);position:relative}}
.fc h3{{margin:0 0 6px;font-size:18px}}.fc p{{font-size:14.5px;color:var(--mut);line-height:1.55}}
.fc .tag{{display:inline-block;font:800 13px "Sofia Sans Condensed",sans-serif;color:#fff;border-radius:6px;padding:1px 8px;margin-bottom:6px}}
.fc:not(:last-child)::after{{content:"";position:absolute;right:-13px;top:50%;width:12px;height:12px;border-top:3px solid var(--acc);border-right:3px solid var(--acc);transform:translate(0,-50%) rotate(45deg)}}
.legend{{display:flex;flex-wrap:wrap;gap:8px 18px;margin-top:16px;font-size:14.5px;color:var(--mut)}}.legend span{{display:inline-flex;align-items:center;gap:6px}}
@media(max-width:760px){{.flow{{grid-template-columns:minmax(0,1fr)}}.fc:not(:last-child)::after{{right:50%;top:auto;bottom:-14px;transform:translate(50%,0) rotate(135deg)}}}}
</style>
<header class="band top"><div class="in">
  <h1>SHIRATAKI 4スト の作り方</h1>
  <p class="lead">L500V の点火時期を「回転 × 負圧」のマップで決めて、回転（タコ）・負圧・水温をスマホに出す箱。SHIRATAKI のプリント基板には電源と ESP32 だけを付け、ピックアップの入口・コイルを切る所・負圧・電池・水温は 5×7cm の穴あき基板（サブ基板）にまとめる。上から順にやれば完成する。チェックを付けた所は、このページを開き直しても残る。</p>
  <p class="meta">ファーム 1.3.0 ／ アプリ「SHIRATAKI 4スト」1.3.0 ／ 製作者 Naohisa Akiyama</p>
  <div class="flow">
    <div class="fc"><span class="tag" style="background:#e07b00">入力</span><h3>エンジンの線</h3><p>デスビのピックアップ・負圧センサー・水温センサー・IG の 12V</p></div>
    <div class="fc"><span class="tag" style="background:#16181b">サブ基板</span><h3>整えて下げる</h3><p>ピックアップの波を LM393 で四角に。負圧・電池・水温の電圧を ESP32 が読める大きさに</p></div>
    <div class="fc"><span class="tag" style="background:#2563c9">SHIRATAKI 基板</span><h3>ESP32 が決める</h3><p>回転と負圧からマップで進角を決めて、コイルを切る時を計る。スマホと Bluetooth で話す</p></div>
    <div class="fc"><span class="tag" style="background:#d3361b">出力</span><h3>コイルとスマホ</h3><p>トランジスタ 2 つ → IGBT でコイルの − を切って火を飛ばす。数字はアプリに出る</p></div>
  </div>
  <div class="legend"><span>{wn(4, "esp")} ESP32 へ</span><span>{wn(9, "pwr")} J1 の 12V</span><span>{wn(10, "car")} 車へ</span><span>番号は、線をはんだ付けするサブ基板の穴の印（図と表で同じ）</span></div>
</div></header>

<style>
nav.scroll{{display:flex;gap:4px;padding:8px max(4vw,16px);border-block:1.5px solid var(--ink);background:var(--bg);white-space:nowrap}}
nav.scroll a{{color:var(--ink);text-decoration:none;font-size:15px;padding:8px 12px;border-radius:999px;min-height:40px;display:inline-flex;align-items:center}}
nav.scroll a:hover{{background:var(--sunk)}}
@media(min-width:900px){{nav.scroll{{position:sticky;top:0;z-index:5;justify-content:center}}}}
.tw{{margin-top:14px;overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:15px}}
th,td{{text-align:left;vertical-align:top;padding:9px 10px;border-bottom:1px solid var(--line)}}
th{{font-size:14px;color:var(--mut);font-weight:700;border-bottom:1.5px solid var(--ink)}}
td.hs .hole{{margin:1px 0}}
.fig{{margin:18px 0 0}}
.fs{{background:#fff;border:1.5px solid var(--line);border-radius:12px;padding:10px;color:#16181b}}
.fs svg{{display:block;width:100%;height:auto}}
.fig.zoom .fs svg{{width:auto;max-width:none}}
.fig figcaption{{font-size:14px;color:var(--mut);margin-top:6px;display:flex;gap:10px;align-items:flex-start;justify-content:space-between}}
.zb{{display:none;flex:none;min-height:40px;padding:0 14px;border:1.5px solid var(--ink);border-radius:999px;background:var(--bg);color:var(--ink);font:inherit;font-size:14px;cursor:pointer}}
.zb[aria-pressed=true]{{background:var(--ink);color:var(--bg)}}
@media(max-width:760px){{.zb{{display:inline-flex;align-items:center}}}}
.steps{{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:8px}}
.steps label{{display:grid;grid-template-columns:28px minmax(0,1fr);gap:4px 12px;padding:12px 14px;border:1.5px solid var(--line);border-radius:12px;cursor:pointer;background:var(--bg)}}
.steps input{{width:22px;height:22px;margin:2px 0 0;accent-color:var(--acc);grid-row:span 2}}
.steps .t{{font-weight:700}}.steps .d{{color:var(--mut);font-size:15px;grid-column:2}}
.steps label:has(input:checked){{border-color:var(--ink)}}.steps label:has(input:checked) .t{{text-decoration:line-through;text-decoration-color:var(--acc)}}
.note{{margin-top:14px;padding:12px 14px;border-left:4px solid var(--acc);background:var(--sunk);border-radius:0 10px 10px 0;font-size:15px}}
.alt .note{{background:var(--bg)}}
.two{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;align-items:start}}
@media(max-width:820px){{.two{{grid-template-columns:minmax(0,1fr)}}}}
@media(max-width:600px){{table{{font-size:14px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px;border-bottom:1px solid var(--line)}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:7em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:6.5em;margin-inline-start:-7em;white-space:normal;color:var(--mut);font-size:13px;padding-top:2px}}.stack td:empty{{display:none}}}}
</style>
<nav class="scroll" aria-label="もくじ"><a href="#need">要る物</a><a href="#pcb">基板</a><a href="#v5">5V</a><a href="#front">部品</a><a href="#back">裏の配線</a><a href="#out">外への線</a><a href="#test">確かめる</a><a href="#write">書き込み</a><a href="#bench">机で試す</a><a href="#car">車</a><a href="#set">合わせる</a><a href="#trouble">困った時</a></nav>

<section class="band" id="need"><div class="in">
  <h2>1　要る物</h2>
  <p class="lead">そろったらチェック。抵抗はみんな 1/4W。色は左から読む（金の帯が右）。</p>
  <h3>SHIRATAKI 基板まわり</h3>
  {steps("na", [("SHIRATAKI-CDI のプリント基板（r2）", "余っている物。電源と ESP32 の所だけ使う"), ("ネジ端子台 2 極（J1）", "+12V と GND"), ("P6KE18A（D5）", "電圧の跳ね返りを止める"), ("電解コンデンサ 470µF 25V（C4）", ""), ("MP1584（降圧モジュール）", "12V → 5V"), ("メスヘッダ 1×15", "2 本。ESP32 を差す"), ("ESP32 DevKit 30 ピン（ESP32-WROOM-32）", "今使っているのと同じ型")])}
  <h3>サブ基板</h3>
  {steps("nb", [("穴あき基板 5×7cm（24×18 穴）", ""), ("LM393", "1 個。8 ピンの IC ソケットがあると楽"), ("2SC1815・2SA1015", "各 1 個"), ("1N4148・BAT85", "各 1 本"), ("抵抗 10kΩ（茶 黒 橙）", "4 本"), ("抵抗 1kΩ（茶 黒 赤）", "4 本"), ("抵抗 100kΩ（茶 黒 黄）・4.7kΩ（黄 紫 赤）・100Ω（茶 黒 茶）", "各 2 本"), ("抵抗 1MΩ（茶 黒 緑）・2.2kΩ（赤 赤 赤）・22kΩ（赤 赤 橙）", "各 1 本"), ("セラミックコンデンサ 0.1µF（印字 104）", "3 個"), ("細いビニール線・裸線", "裸線は抵抗の切った足でいい。被ふく線は 3V3 のジャンパ 1 本と、ESP32 への 8 本")])}
  <h3>車まわり</h3>
  {steps("nc", [("IGBT ISL9V3040（TO-220）", "1 個"), ("放熱板・絶縁シート・絶縁ブッシュ", "IGBT の背中はコレクタ（数百 V）なので、放熱板から浮かせる"), ("3 極 ON-ON のトグルスイッチ", "純正に戻す用"), ("ヒューズ 2A とホルダー", "IG → J1"), ("負圧センサー", "スズキ型・トヨタ型・MPX4250AP のどれか。ホースとまとめる口"), ("線", "細い線（0.3〜0.5sq）と、コイルと IGBT とアースの太い線（1.25sq）"), ("箱", "")])}
  <h3>書き込み</h3>
  {steps("nd", [("スマホの書き込む君と OTG アダプタ", ""), ("MolletXi_Shirataki4S.merged.bin（1.3.0）", '<a href="https://noixi749.github.io/Mollet-Xi/flash/#shirataki4s">書き込みページ</a>の「SHIRATAKI 4スト」'), ("アプリ Shirataki4S.apk（1.3.0）", '<a href="https://noixi749.github.io/Mollet-Xi/apk/Shirataki4S.apk">ここから</a>。前のを入れているなら、アンインストールしてから入れる')])}
</div></section>

<section class="band alt" id="pcb"><div class="in">
  <h2>2　SHIRATAKI 基板に付ける（5 か所だけ）</h2>
  <p class="lead">点火の部品は何も付けない。電源の入口（J1・D5・C4）、MP1584 の線（J6）、ESP32 のソケットだけ。メーター用シラタキと同じ。</p>
  {fig(F.shirataki(), "SHIRATAKI 基板（部品面）。黄色の所だけ付ける")}
  {steps("pc", [("J1（ネジ端子台）", "線を差す口を基板の外へ。上が GND、下が +12V"), ("D5（P6KE18A）", "帯を +12V の側（白い帯の印・四角いパッド）へ"), ("C4（470µF）", "長い足（＋）を四角いパッドへ"), ("ESP32 のメスヘッダ 2 本", "ESP32 を差した形のまま基板に差してはんだ付けすると、まっすぐ付く"), ("テスターで ESP32 の足を確かめる", "何も差さずに、ヘッダの D25・D27・D32・D34・D35 が、GND・3V3・VIN・おたがいのどれともつながっていない（ブザーが鳴らない）こと。鳴ったら、その足は基板のどこかとつながっている")])}
</div></section>

<section class="band" id="v5"><div class="in">
  <h2>3　MP1584 を 5.0V にする</h2>
  <p class="lead">ESP32 を差す前に必ずやる。5V より高いと ESP32 が壊れる。</p>
  {fig(F.mp1584(), "MP1584 と J6 のつなぎ方（OUT− は使わない）")}
  {steps("v5", [("MP1584 と J6 を 3 本の線でつなぐ", "IN+ → J6 の IN+、IN− → J6 の GND、OUT+ → J6 の OUT+"), ("ESP32 は差さずに、J1 に 12V を入れる", "マキタの 12V でいい。2A のヒューズを挟む"), ("J6 の OUT+ と GND の間を測って、ネジを回して 5.0V に", "回しても変わらない時は、少し多めに回す（20 回くらい回る物がある）"), ("12V を外して、MP1584 を両面テープで貼る", "")])}
</div></section>

<section class="band alt" id="front"><div class="in">
  <h2>4　サブ基板に部品を付ける</h2>
  <p class="lead">基板は長い方を横にして使う。穴は上から a〜r、左から 1〜24 と呼ぶ（例：{hole("j5")} は j 行の 5 列目）。左がピックアップの入口（LM393）、真ん中がコイルを切る所（トランジスタ 2 つ）、右が電池・負圧・水温。丸い番号は外への線をはんだ付けする穴で、今は何も差さない。</p>
  {fig(FRONT, "サブ基板の部品面（上から見た所）", True)}
  <p class="note">背の低い物から付ける：抵抗 → ダイオード → コンデンサ → LM393（ソケット）→ トランジスタ。足は差したら裏で軽く広げて落ちないようにし、はんだ付けしたら切らずに残しておく（5 の裏の配線に使える）。</p>
  {PARTS_TABLE}
  {steps("fr", [("抵抗 17 本", "表の穴の 2 か所に差す。向きは無い。色を 1 本ずつ確かめる"), ("D1（1N4148）と D2（BAT85）", "帯の向きが逆なので注意。D1 は帯が下、D2 は帯が上"), ("C1・C2・C3（0.1µF）", "向きは無い"), ("LM393", "くぼみを左に。● の足（1 番）が左下 j5。ソケットを使う時は IC は最後に差す"), ("2SC1815（Q1）と 2SA1015（Q2）", "取りちがえない。どちらも平らな面を下（手前）に向けて、左から E・C・B")])}
</div></section>

<section class="band" id="back"><div class="in">
  <h2>5　裏の配線</h2>
  <p class="lead">基板を裏返した所の図。<b>左右が逆になる</b>ので、上の列の番号も 24 → 1 と並ぶ。線の色は役目の目印（実物はどれも裸線）：赤が 5V、黒が GND、青が 3V3、茶がそのほか。線が通る穴は全部はんだでつなぐ。</p>
  {fig(BACK, "サブ基板の裏（はんだ面・裏返した所）", True)}
  {BARE_TABLE}
  {steps("bk", [("5V の線（a 行）と GND の線（r 行）を先に張る", "裸線をまっすぐ伸ばして、通る穴ごとにはんだを乗せる"), ("GND の縦線（9 列）", "c8〜c10 の曲げも"), ("表の上から順に、残りの裸線", "部品の足を曲げて隣の穴へ寝かせれば、それが線になる"), ("3V3 のジャンパ（被ふく線）c3 → d24", "裏を斜めに渡す。両端だけはんだ付け"), ("隣どうしで違う線の所を見る", f"{hole('f8')} と {hole('f9')}、{hole('j13')} と {hole('j14')}、{hole('f13')} と {hole('f14')}、IC とトランジスタの足どうし。はんだがくっついていないか、ルーペで見る")])}
</div></section>

<section class="band alt" id="out"><div class="in">
  <h2>6　外への線</h2>
  <p class="lead">番号の穴に線をはんだ付けする。①〜⑧ は SHIRATAKI 基板の ESP32 の足へ（ヘッダの足の裏にはんだ付け）、⑨ は J1 の +12V へ、⑩〜⑯ は箱の外（車）へ。</p>
  <div class="two">
    {OUT_TABLE}
    {fig(F.esp32(), "ESP32 の足と線の番号。足の名前は ESP32 の白い文字でも確かめる")}
  </div>
  <p class="note">裏からはんだ付けする時は ESP32 の左右が逆になる。足の名前で探す。⑩ と ⑪（ピックアップ）は 2 本をよって、プラグコードやコイルから離して通す。</p>
</div></section>

<section class="band" id="test"><div class="in">
  <h2>7　テスターで確かめる（電源を入れる前）</h2>
  <p class="lead">ESP32 は抜いて、J1 に何もつながない状態で、サブ基板の番号の穴どうしを測る。12V と 5V がつながっていたら、ESP32 が壊れるので絶対に先に直す。</p>
  {CHECK_TABLE}
  {steps("ts", [("表の全部が OK", "ちがう所は、5 の裏の配線の表で、その線の穴を見直す"), ("J1 に 12V（ESP32 はまだ抜いたまま）", "① と ③ の間が 5.0V。⑨ と ③ の間が 12V くらい"), ("12V を外して ESP32 を差す", "USB を差す向きは SHIRATAKI 基板の印に合わせる")])}
</div></section>

<section class="band alt" id="write"><div class="in">
  <h2>8　書き込み</h2>
  {steps("wr", [("書き込みページで MolletXi_Shirataki4S.merged.bin を落とす", '<a href="https://noixi749.github.io/Mollet-Xi/flash/#shirataki4s">書き込みページの「SHIRATAKI 4スト」</a>（1.3.0）'), ("ESP32 をスマホに OTG でつないで、書き込む君で書く", "J1 の 12V は外しておく"), ("書き込む君のモニタで st", "「1.3.0」と出れば OK")])}
</div></section>

<section class="band" id="bench"><div class="in">
  <h2>9　机で試す</h2>
  {steps("bn", [("J1 にマキタの 12V（2A のヒューズを挟む）", "ESP32 の青い LED がゆっくり点滅（回転が来ていない）"), ("アプリ「SHIRATAKI 4スト」で「つなぐ」→「さがす」→ SHIRATAKI-4S", "最初に「付近のデバイス」の許可。回転 0、電池が 12V くらいに出れば OK"), ("負圧センサーを 3 本つないで（⑬ 5V・⑭ 出力・⑮ GND）、「設定」→「負圧センサー」で種類を選ぶ", "スズキ型・トヨタ型・MPX4250AP。「箱に入れる」"), ("「今を この kPa にする」（100 のまま）", "負圧が 100kPa くらいになる。センサーの口を吸うと下がれば OK"), ("水温：何もつながない時は「水温センサーなし」", "⑯ と ③ の間に 100Ω くらいの抵抗をつなぐと数字が出る（校正は車で）"), ("モニタで test 3000", "LED が点きっぱなしになって、⑫ と ③ の間の電圧が 0V から数 V に上がれば、コイルを切る所が動いている。test 0 で止める")])}
</div></section>

<section class="band alt" id="car"><div class="in">
  <h2>10　車に付ける</h2>
  <p class="lead">先に車の方で：デスビの遠心進角（中のおもり）を止める、負圧進角のホースを外して両方ふさぐ。純正にいつでも戻せるように、切りかえスイッチを入れる。</p>
  {fig(F.car(), "切りかえスイッチ（1 極ずつ）。「箱」に倒すと箱で点火、「純正」に倒すと元のイグナイター")}
  {fig(F.igbt(), "IGBT・箱の電源・アース・センサー")}
  {steps("cr", [("IGBT を放熱板に付けて、箱の壁に止める", "あいだに絶縁シート、ネジに絶縁ブッシュ。付けたら、テスターで IGBT の背中と放熱板がつながっていないこと"), ("アースを 1 か所にまとめる", "J1 の GND と IGBT の E を、エンジンの同じボルトへ太い線で。水温センサーもエンジンでアースしているので、ここがずれると水温もずれる"), ("切りかえスイッチを配線", "1・2 極目がピックアップ A・B、3 極目がコイルの −。真ん中の端子が車から来る線"), ("IG の 12V をヒューズ 2A を通して J1 へ", ""), ("負圧センサーのホース", "インマニの 3 本のランナーに細い口を付けてまとめてからセンサーへ（1 本だけだとばたつく）。デスビの負圧のホースではない"), ("水温センサーの線を ⑯ へ", "古いメーターにつながっていた線は外して、箱だけにつなぐ")])}
</div></section>

<section class="band" id="set"><div class="in">
  <h2>11　合わせる</h2>
  <h3>位置合わせ（最初に必ず）</h3>
  {steps("st", [("スイッチを「箱」にしてエンジンをかける", "最初は「固定 10°」で動く（右上の札が「固定 10°」）"), ("「設定」→「位置合わせ」", "タイミングライトで見えた角度を入れて「合わせる」。10° に見えるまでくり返す"), ("合ったら「マップにする」", "マップの数字は純正に近い所から少しずつ。カリカリ（ノッキング）の音がしたらすぐ下げる")])}
  <h3>負圧</h3>
  {steps("mp", [("キー ON・エンジン停止で「今を この kPa にする」", "種類を変えた時もやり直す"), ("アイドリングで 30〜45kPa くらいになるか見る", "90 以上ならホースの取り場所")])}
  <h3>水温の校正（最初に 1 回）</h3>
  {steps("wt", [("センサーを外してなべのお湯に入れ、温度計を横に並べる", "センサーのネジの所から箱の GND に線をつなぐ（ワニ口でいい）"), ("「設定」→「水温」で Ω の数字が落ち着いたら、温度計の温度を入れて「今をこの温度にする」", "お湯の温度を変えて 2〜3 回（40℃・70℃・沸騰で 100℃ など）"), ("警告の温度を決める（初めは 100℃）", "超えるとマップの上に赤い帯が点滅して、音と振動で知らせる")])}
</div></section>

<section class="band alt" id="trouble"><div class="in">
  <h2>12　困った時</h2>
  {TROUBLE_TABLE}
  <p class="note">ESP32 の青い LED：点きっぱなし＝回っている、ゆっくり点滅＝待ち、速い点滅＝リミッター。おかしい時は、モニタの st の画面とアプリの画面を送ってくれれば見る。</p>
</div></section>

<script>
{{
  const K = 's4s-make:';
  document.querySelectorAll('.steps input').forEach(c => {{
    try {{ c.checked = localStorage.getItem(K + c.id) === '1'; }} catch (e) {{}}
    c.addEventListener('change', () => {{ try {{ localStorage.setItem(K + c.id, c.checked ? '1' : '0'); }} catch (e) {{}} }});
  }});
  document.querySelectorAll('.zb').forEach(b => b.addEventListener('click', () => {{
    const f = b.closest('.fig'); const on = !f.classList.contains('zoom');
    f.classList.toggle('zoom', on); b.setAttribute('aria-pressed', on); b.textContent = on ? '小さくする' : '大きくする';
  }}));
}}
</script>
</body>
</html>
'''

if __name__ == "__main__":
    open("guide.html", "w", encoding="utf-8").write(PAGE)
    print(len(PAGE))
