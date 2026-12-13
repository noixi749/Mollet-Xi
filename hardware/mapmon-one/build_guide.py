# マップ見る君 の作り方（ページを作る）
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
ORDER = ["R", "D", "C", "U", "E", "H"]
DIR = {"D1": "白い帯を右（q24）＝コイルの − の側", "D5": "帯を右（o9）＝12V の側", "U1": "丸い印の足（1 番）を左下 p19",
       "C4": "− の帯を上（o11）。長い足（＋）が下の q11",
       "ESP": "下は k10〜k24。上は a 行か b 行（2 で数えた方）"}
VAL = {"ESP": "メスヘッダ 1×15 を 2 本"}
rows = []
for k in ORDER:
    for p in L.PARTS:
        if p["kind"] != k:
            continue
        if k == "H":
            pins = f'{hole("k10")}〜{hole("k24")}、{hole("a10")}〜{hole("a24")} か {hole("b10")}〜{hole("b24")}'
        elif k in "RDC":
            pins = " ".join(hole(v) for v in p["pins"].values())
        else:
            pins = " ".join(f'{pn}{hole(v)}' for pn, v in p["pins"].items())
        col = R.RTXT.get(p["val"], "")
        rows.append(f'<tr><td><b>{p["id"]}</b></td><td>{VAL.get(p["id"], p["val"])}</td><td>{col}</td><td class="hs">{pins}</td><td>{DIR.get(p["id"], "向きは無い" if k == "R" else "")}</td></tr>')
PARTS_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>記号</th><th>部品</th><th>色・印字</th><th>穴</th><th>向き</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>"

# ---- 裏の配線 ----
BW = [
    ("GND の線", "n1〜n23（n 行を横に）", "⑩（アース）・D5・C4 の −・PC817 の 3 番・R4・C1・②・⑥・ESP32 の GND"),
    ("12V の線", "q1〜q14（q 行を横に）", "⑨（IG 12V）・C4 の ＋・①・D5・R1"),
    ("GND へ下ろす線", "n1〜o1、n4〜o4、n11〜o11、m9〜n9、m20〜n20、j3〜n3、k23〜n23", "⑩、D5、C4 の −、R4、PC817 の 3 番（IC の下を通る）、⑥、ESP32 の GND"),
    ("12V へ下ろす線", "o9〜q9、p14〜q14", "D5 の帯の側、R1 の左の足"),
    ("3V3", "a24〜b24、b24〜d24、d8〜d24", "ESP32 の 3V3（a 行でも b 行でも届く）→ R2・R5"),
    ("D27（回転の出口）", "h19〜m19", "R2 の下の足 → ESP32 の D27 → PC817 の 4 番"),
    ("D34（負圧の入口）", "i8〜i13、i13〜k13", "R3 の右の足・R4 の上の足 → ESP32 の D34"),
    ("負圧センサーの出力", "i3〜i4", "⑤ → R3 の左の足"),
    ("水温", "d4〜f4、e2〜e4", "⑧（水温センサーの線）→ R5・R6"),
    ("D32（水温の入口）", "f8〜f15、f15〜l15", "R6 → ESP32 の D32 → C1"),
    ("5V", "g2〜g3、g3〜h3、j24〜k24", "③（MP1584）→ ④（センサー）、ESP32 の VIN"),
    ("PC817 の 1・2 番", "p18〜p19、p20〜q20", "R1 → 1 番、2 番 → 1N4007"),
    ("コイルの −", "q24〜r24", "1N4007 の帯の側 → ⑦"),
]
BARE_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>線</th><th>穴（〜は間を全部）</th><th>つなぐ物</th></tr></thead><tbody>' + "".join(
    f"<tr><td><b>{a}</b></td><td class=hs>{b}</td><td>{c}</td></tr>" for a, b, c in BW) + "</tbody></table></div>"

import re as _re
_rng = [(_m.group(1), _m.group(2)) for _, b, _ in BW for _m in _re.finditer(r"([a-r]\d+)〜([a-r]\d+)", b)]
_cov = [set(L.line_holes(a, b)) for a, b in _rng]
_missing = [f"{a}〜{b}" for a, b in L.BARE if not any(set(L.line_holes(a, b)) <= c for c in _cov)]
assert not _missing, _missing
_allh = set().union(*[set(L.line_holes(a, b)) for a, b in L.BARE])
_bad = [f"{a}〜{b}" for a, b in _rng if not set(L.line_holes(a, b)) <= _allh]
assert not _bad, _bad

# ---- 外への線 ----
WIRE = {1: "細い線（MP1584 の IN+）", 2: "細い線（MP1584 の IN−）", 3: "細い線（MP1584 の OUT+）", 4: "センサーへ", 5: "センサーへ", 6: "センサーへ", 7: "細い線（コイルの − へ）",
        8: "細い線（水温センサーへ）", 9: "0.5sq くらい・赤（ヒューズ 2A を通して IG へ）", 10: "0.5sq くらい・黒（エンジンのアースへ）"}
OUT_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>番号</th><th>穴</th><th>行き先</th><th>線</th></tr></thead><tbody>' + "".join(
    f"<tr><td>{wn(n, k)}</td><td>{hole(h)}</td><td>{E(d)}</td><td>{WIRE[n]}</td></tr>" for n, h, d, k, _ in L.ATTACH) + "</tbody></table></div>"

def HP(name):
    return f'<span class="pin">ヘッダの {name}</span>'

CHECKS = [
    (f"{W(9)} と {W(10)}", "0Ω ではない", "12V と GND のショート"),
    (f"{W(3)} と {W(2)}", "0Ω ではない", "5V と GND のショート"),
    (f"{W(9)} と {W(3)}", "0Ω ではない", "12V と 5V のショート（ESP32 が壊れる）"),
    (f"{HP('VIN')} と {W(4)}", "0Ω", "5V の被ふく線"),
    (f"{HP('3V3')} と {HP('D27')}", "4.7kΩ", "R2"),
    (f"{W(5)} と {HP('D34')}", "2.2kΩ", "R3"),
    (f"{HP('D34')} と {W(6)}", "4.7kΩ", "R4"),
    (f"{W(7)} と {HP('D27')}", "つながっていない", "コイルの − と D27。PC817 の左右が分かれているか"),
    (f"{W(8)} と {HP('3V3')}", "100Ω", "R5"),
    (f"{W(8)} と {HP('D32')}", "10kΩ", "R6"),
    (f"{HP('GND')} と {W(10)}", "0Ω", "GND の線"),
]
CHECK_TABLE = '<div class="tw"><table class="stack test"><thead><tr><th>テスターの棒</th><th>こうなれば OK</th><th>見ている所</th></tr></thead><tbody>' + "".join(
    f"<tr><td>{a}</td><td><b>{c}</b></td><td>{d}</td></tr>" for a, c, d in CHECKS) + "</tbody></table></div>"

TROUBLE = [
    ("Wi-Fi「MapMiru-L500V」が出てこない", "ESP32 の青い LED が点くか。ESP32 の向き（USB が右）と、上のヘッダの行（a か b）。書き込み直して、モニタの st で「マップ見る君 1.1.1」と出るか"),
    ("アプリで「接続」してもつながらない", "A5L（Android 9）などは、先に設定の Wi-Fi で MapMiru-L500V（パスワード molletxi）につないでからアプリを開く。ブラウザで http://192.168.4.1 も試す"),
    ("エンジンがかかっても回転 0", "⑦ の線と分けた所。PC817 の向き（丸い印が左下）。1N4007 の向き（帯がコイルの − 側）。⑨ に 12V が来ているか"),
    ("回転がふらつく・倍に出る", "⑦ の線を、プラグコードとコイルの太い線から離して通す"),
    ("負圧の数字がおかしい", "アプリの「設定」→ 負圧センサーの種類が「スズキ 18590-82C00」か。止まっている時に「大気で合わせる」。ホースの抜けと、取り場所（インマニ）"),
    ("水温が「センサーなし」", "⑧ の線が切れている。R5・R6 が付いていない。センサーのアースと ⑩ が同じエンジンにつながっているか"),
    ("水温の数字が合わない", "アプリの「設定」→「水温を合わせる」で、朝イチ（その日の気温）か、サーモが開いた時（上のホースが急に熱くなった時、だいたい 84℃）に押す。メーターにつながっていた線は外して、箱だけにつなぐ"),
    ("エンジンの調子が変わった", "見るだけなので点火は変わらないはず。⑦ の分けた所が、ほかの線や車体にさわっていないか。⑦ を外せば元どおり"),
]
TROUBLE_TABLE = '<div class="tw"><table class="stack"><thead><tr><th>こうなった</th><th>見る所</th></tr></thead><tbody>' + "".join(
    f"<tr><td><b>{a}</b></td><td>{b}</td></tr>" for a, b in TROUBLE) + "</tbody></table></div>"

PAGE = f'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>マップ見る君 の作り方</title>
<meta name="claude:search" content="ESP32 と 5×7cm の穴あき基板 1 枚で作る、車の回転と負圧を読んで点火マップの上の今の位置をスマホに出す箱（点火はさわらない見るだけ）の製作手順書。穴の番地つきの部品配置図と裏の配線図、外への線の表、テスターでの確かめ方、書き込み、車への配線を作業順に並べた。チェックした所は残る。">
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
.k-car{{background:#e07b00}}.k-pwr{{background:#c62828}}.k-esp{{background:#2563c9}}.k-mp{{background:#2563c9}}
.pin{{display:inline-block;font-weight:700;border-bottom:2px solid #2563c9;white-space:nowrap}}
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
  <h1>マップ見る君 の作り方</h1>
  <p class="lead">L500V の回転（コイルの −）と負圧と水温を読んで、点火マップの上で今どこを走っているかを、スマホや A5L に出す箱。点火にはさわらない（見るだけ）。ESP32・電源・回転を拾う所・負圧・水温を、5×7cm の穴あき基板 1 枚にまとめる。上から順にやれば完成する。チェックを付けた所は、このページを開き直しても残る。</p>
  <p class="meta">ファーム マップ見る君 1.1.1 ／ アプリ MapMiru 1.2.0 ／ 製作者 Naohisa Akiyama</p>
  <div class="flow">
    <div class="fc"><span class="tag" style="background:#e07b00">入力</span><h3>エンジンの線</h3><p>コイルの −・負圧センサー・IG の 12V</p></div>
    <div class="fc"><span class="tag" style="background:#16181b">基板の下半分</span><h3>拾って下げる</h3><p>PC817 でコイルの − の火花を拾う。負圧の電圧を ESP32 が読める大きさに</p></div>
    <div class="fc"><span class="tag" style="background:#2563c9">基板の上半分</span><h3>ESP32 が計る</h3><p>回転と負圧から、マップのどのマスにいるかを決める</p></div>
    <div class="fc"><span class="tag" style="background:#d3361b">出力</span><h3>スマホ・A5L</h3><p>Wi-Fi「MapMiru-L500V」でアプリにマップと今の位置を出す</p></div>
  </div>
  <div class="legend"><span>{wn(3, "mp")} MP1584 へ</span><span>{wn(7, "car")} 車へ</span><span>番号は、線をはんだ付けする穴の印（図と表で同じ）</span></div>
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
<nav class="scroll" aria-label="もくじ"><a href="#need">要る物</a><a href="#count">ESP32 の幅</a><a href="#front">部品</a><a href="#back">裏の配線</a><a href="#out">外への線</a><a href="#test">確かめる</a><a href="#v5">5V</a><a href="#write">書き込み</a><a href="#bench">机で試す</a><a href="#car">車</a><a href="#see">見る</a><a href="#trouble">困った時</a></nav>

<section class="band" id="need"><div class="in">
  <h2>1　要る物</h2>
  <p class="lead">そろったらチェック。抵抗はみんな 1/4W の 5 本線。色は左から読む（少し離れた茶の帯＝誤差を右に）。</p>
  <h3>基板</h3>
  {steps("nb", [("穴あき基板 5×7cm（24×18 穴）", "メーター用シラタキと同じ物"), ("ESP32 DevKit 30 ピン（ESP32-WROOM-32）", "今使っているのと同じ型"), ("メスヘッダ 1×15", "2 本。ESP32 を差す"), ("P6KE18A（D5）", "電圧の跳ね返りを止める"), ("電解コンデンサ 470µF 25V（C4）", "足の間隔 5mm の物"), ("PC817", "1 個。4 ピンの IC ソケットがあると楽"), ("1N4007", "1 本。黒い体に白い帯"), ("抵抗 2.2kΩ（赤 赤 黒 茶 茶）", "2 本"), ("抵抗 4.7kΩ（黄 紫 黒 茶 茶）", "2 本"), ("抵抗 100Ω（茶 黒 黒 黒 茶）・10kΩ（茶 黒 黒 赤 茶）", "各 1 本。水温用"), ("セラミックコンデンサ 0.1µF（印字 104）", "1 個。水温用"), ("MP1584（降圧モジュール）", "12V → 5V。基板には載せず、箱に両面テープで貼る"), ("細いビニール線・裸線", "裸線は抵抗の切った足でいい。被ふく線は 5V のジャンパ 1 本と、外への 10 本")])}
  <h3>車まわり</h3>
  {steps("nc", [("ヒューズ 2A とホルダー", "IG → ⑨"), ("負圧センサー スズキ 18590-82C00（3 ピン）", "ジムニー JA11 用。ホースと、インマニから取る口"), ("水温センサー", "エンジンに付いている純正の物をそのまま使う"), ("コイルの − から分ける物", "エレタップか、はんだ付けと熱収縮チューブ"), ("線", "細い線（0.3〜0.5sq）"), ("箱", "車内に付ける")])}
  <h3>書き込み</h3>
  {steps("nd", [("スマホの書き込む君と OTG アダプタ", ""), ("MolletXi_MapMon.merged.bin（1.1.1）", '<a href="https://noixi749.github.io/Mollet-Xi/flash/#mapmon">書き込みページ</a>の「マップ見る君」'), ("アプリ MapMiru.apk（1.2.0）", '<a href="https://noixi749.github.io/Mollet-Xi/apk/MapMiru.apk">ここから</a>')])}
</div></section>

<section class="band alt" id="count"><div class="in">
  <h2>2　ESP32 の幅を数える（最初に 1 回）</h2>
  <p class="lead">ESP32 DevKit は、物によって左右の足の間隔がちがう。上のヘッダを付ける行がこれで決まる。</p>
  {steps("ct", [("メスヘッダ 2 本を ESP32 の足に差す", "ヘッダを付けたまま、穴あき基板の上に乗せる"), ("下の足を k 行に合わせて、上の足がどの行に来るか見る", "足の間が穴 10 個分（25.4mm）なら上は a 行。9 個分（22.9mm）なら上は b 行"), ("向きを決める", "アンテナ（金属の四角の先の、模様だけの所）を左、USB を右。USB が基板の右の端に来る")])}
  <p class="note">どちらの幅でも回路は同じように動くように、3V3 の所だけ a24 と b24 の両方につないである。ほかの穴はそのまま。</p>
</div></section>

<section class="band" id="front"><div class="in">
  <h2>3　部品を付ける</h2>
  <p class="lead">基板は長い方を横にして使う。穴は上から a〜r、左から 1〜24 と呼ぶ（例：{hole("p19")} は p 行の 19 列目）。上半分が ESP32（青い点線の所に差す）、下半分が電源と回転を拾う所。PC817 が境目で、コイルの − の高い電圧を ESP32 に通さない。丸い番号は外への線をはんだ付けする穴で、今は何も差さない。</p>
  {fig(FRONT, "部品面（上から見た所）。上のヘッダは a 行か b 行の片方だけ", True)}
  <p class="note">背の低い物から付ける：抵抗 → ダイオード・C1 → PC817（ソケット）→ C4 → メスヘッダ。R2〜R6 は ESP32 の下に入るので、ヘッダより先に付ける（ESP32 を差しても当たらない高さ）。足は差したら裏で軽く広げて落ちないようにし、はんだ付けしたら切らずに残しておく（4 の裏の配線に使える）。</p>
  {PARTS_TABLE}
  {steps("fr", [("抵抗 6 本", "R1・R3 が 2.2kΩ（赤 赤 黒 茶 茶）、R2・R4 が 4.7kΩ（黄 紫 黒 茶 茶）、R5 が 100Ω（茶 黒 黒 黒 茶）、R6 が 10kΩ（茶 黒 黒 赤 茶）。取りちがえない"), ("C1（0.1µF・104）", "l15 と n15。向きは無い"), ("D5（P6KE18A）と D1（1N4007）", "どちらも帯を右。D5 は o4〜o9、D1 は q20〜q24"), ("PC817", "丸い印の足（1 番）を左下 p19 に。ソケットを使う時は PC817 は最後に差す"), ("C4（470µF）", "− の帯を上（o11）、長い足（＋）を下（q11）。逆に付けると壊れる"), ("メスヘッダ 2 本", "下は k10〜k24。上は 2 で数えた行（a か b）の 10〜24。ESP32 を差した形のまま基板に乗せてはんだ付けすると、まっすぐ付く")])}
</div></section>

<section class="band alt" id="back"><div class="in">
  <h2>4　裏の配線</h2>
  <p class="lead">基板を裏返した所の図。<b>左右が逆になる</b>ので、上の列の番号も 24 → 1 と並ぶ。線の色は役目の目印（実物はどれも裸線）：赤が 5V、黒が GND、青が 3V3、紫が 12V、橙がコイルの −、茶がそのほか。線が通る穴は全部はんだでつなぐ。</p>
  {fig(BACK, "裏（はんだ面・裏返した所）。点線の丸は、上のヘッダが b 行の時の足", True)}
  {BARE_TABLE}
  {steps("bk", [("GND の線（n 行）と 12V の線（q 行）を先に張る", "裸線をまっすぐ伸ばして、通る穴ごとにはんだを乗せる。GND の線は PC817 の下も通る"), ("表の上から順に、残りの裸線", "部品の足を曲げて隣の穴へ寝かせれば、それが線になる"), ("5V の被ふく線 g3 → j24", "g 行と h 行の間を通して渡す。両端だけはんだ付け"), ("ヘッダの足に、つなぐ所以外の線がさわっていないか見る", f"ヘッダでつなぐのは D34（{hole('k13')}）・D32（{hole('k15')}）・D27（{hole('k19')}）・GND（{hole('k23')}）・VIN（{hole('k24')}）・3V3（{hole('a24')} か {hole('b24')}）だけ"), ("隣どうしで違う線の所を見る", f"{hole('m19')} と {hole('m20')}、{hole('p19')} と {hole('p20')}（PC817 の足どうし）、{hole('h3')}・{hole('i3')}・{hole('j3')}。はんだがくっついていないか、ルーペで見る"), ("コイルの − の所（q24〜r24）", "はんだをはみ出させない。ほかの線から離れているか見る")])}
</div></section>

<section class="band" id="out"><div class="in">
  <h2>5　外への線</h2>
  <p class="lead">番号の穴に線をはんだ付けする。①〜③ は MP1584 へ、④〜⑥ は負圧センサーへ、⑦ はコイルの − へ、⑧ は水温センサーへ、⑨ ⑩ は車の 12V とアースへ。</p>
  <div class="two">
    {OUT_TABLE}
    {fig(F.mp1584(), "MP1584 の 3 本（OUT− は使わない）")}
  </div>
  <p class="note">⑦ の線は、プラグコードやコイルの太い線から離して通す。MP1584 は箱の中に両面テープで貼る。</p>
</div></section>

<section class="band alt" id="test"><div class="in">
  <h2>6　テスターで確かめる（電源を入れる前）</h2>
  <p class="lead">ESP32 は差さないで、⑨ ⑩ に何もつながない状態で測る。「ヘッダの ○○」は、メスヘッダのその足の穴にテスターの棒を差す。12V と 5V がつながっていたら、ESP32 が壊れるので絶対に先に直す。</p>
  {CHECK_TABLE}
</div></section>

<section class="band" id="v5"><div class="in">
  <h2>7　MP1584 を 5.0V にする</h2>
  <p class="lead">ESP32 を差す前に必ずやる。5V より高いと ESP32 が壊れる。</p>
  {steps("v5", [("ESP32 は差さずに、⑨ に 12V、⑩ に − をつなぐ", "マキタの 12V でいい。2A のヒューズを挟む"), ("③ と ② の間を測って、MP1584 のネジを回して 5.0V に", "回しても変わらない時は、少し多めに回す（20 回くらい回る物がある）"), ("ヘッダの VIN と GND の間も 5.0V か見る", "被ふく線が届いているか"), ("12V を外して ESP32 を差す", "アンテナを左、USB を右。上のヘッダは 2 で決めた行")])}
</div></section>

<section class="band alt" id="write"><div class="in">
  <h2>8　書き込み</h2>
  {steps("wr", [("書き込みページで MolletXi_MapMon.merged.bin を落とす", '<a href="https://noixi749.github.io/Mollet-Xi/flash/#mapmon">書き込みページの「マップ見る君」</a>（1.1.1）'), ("ESP32 をスマホに OTG でつないで、書き込む君で書く", "⑨ の 12V は外しておく。基板に差したままでいい"), ("書き込む君のモニタで st", "「マップ見る君 1.1.1」と出れば OK")])}
</div></section>

<section class="band" id="bench"><div class="in">
  <h2>9　机で試す</h2>
  {steps("bn", [("⑨ にマキタの 12V（2A のヒューズを挟む）、⑩ に −", "ESP32 の青い LED がゆっくり点滅（回転が来ていない）"), ("⑦ の線の先を ⑩ に、ちょんちょんと何回かさわらせる", "モニタの st で「パルス」の数が増えれば、回転の入口は OK（離した時に 1 回数える）"), ("負圧センサーを 3 本つなぐ（④ 5V・⑤ 出力・⑥ GND）", "どのピンがどれかは、本体の刻印か商品ページで確かめる"), ("st で負圧が 95〜105kPa くらい（大気のまま）", "D34 は 1770mV くらい。センサーの口を吸うと下がれば OK"), ("⑧ と ⑩ の間に 100Ω の抵抗をつなぐ", "st の水温が 70℃くらいに出れば、水温の入口は OK"), ("スマホの Wi-Fi に「MapMiru-L500V」が出るか", "アプリ MapMiru を開いて「接続」。回転 0 で画面が出れば OK")])}
  <p class="note">負圧センサーの種類は、初めから「スズキ 18590-82C00」（大気で約 2.6V、0.0025V/mmHg）。ずれる時は、エンジンを止めてキー ON の時にアプリの「設定」→「大気で合わせる」。</p>
</div></section>

<section class="band alt" id="car"><div class="in">
  <h2>10　車に付ける</h2>
  <p class="lead">点火は純正のまま。コイルの − から細い線を 1 本分けて取るだけで、純正の線は切らない。</p>
  {fig(F.car_mm(), "コイルの − から ⑦ を分けて取る。電源と負圧センサー")}
  {steps("cr", [("箱を車内に付ける", "線は箱の外へまとめて出す"), ("IG の 12V をヒューズ 2A を通して ⑨ へ。エンジンのアースを ⑩ へ", "キー ON で 12V が来る線から取る"), ("コイルの − から細い線を分けて ⑦ へ", "コイルの細い端子のうち、イグナイターへ行く方。分けた所はテープか熱収縮チューブで巻く。エンジンがかかっている間はさわらない"), ("負圧センサーのホースを、インマニの負圧から取る", "デスビの負圧進角のホースではない。センサーはエンジンの熱から離して止める"), ("純正の水温センサーの線を ⑧ へ", "メーターにつながっていた線は外して、箱だけにつなぐ"), ("エンジンをかけて、回転が出るか見る", "アイドルの回転くらいの数字が出て、吹かすと上がれば OK")])}
</div></section>

<section class="band" id="see"><div class="in">
  <h2>11　見る</h2>
  {steps("se", [("MapMiru.apk を入れる", '<a href="https://noixi749.github.io/Mollet-Xi/apk/MapMiru.apk">ここから</a>'), ("箱の電源を入れて、アプリを開く", "「MapMiru-L500V につなぎますか」と出たら「接続」"), ("A5L で見る時", "Android 9 なので、先に A5L の設定 → Wi-Fi で MapMiru-L500V（パスワード molletxi）につないでから、アプリを開く"), ("「全画面」で横向き", "右に正方形の点火マップ、左にタコと数字（負圧・水温・進角・最大回転）。「進角」を押すと「滞在」に変わる"), ("「デモ」を押すと、箱が無くても動く", "走っているつもりで回転・負圧・水温が動く。もう一度押すと止まる")])}
  <h3>専用スマホにする（エンジンをかけたら勝手に開く）</h3>
  {steps("au", [("アプリの「設定」→「自動で開く：入」", "専用のスマホ（Xperia など）にする時"), ("その下の「許可する」を全部押す", "他のアプリの上に重ねて表示・通知・全画面の通知、と「電池の最適化から外す」"), ("スマホの Wi-Fi 設定で、一度 MapMiru-L500V（パスワード molletxi）につないで保存", "次からは自動でつながる。「インターネットに接続していません」と出たら「このまま接続」"), ("画面ロックは「なし」にする", ""), ("スマホは車の USB（キー ON で電気が来る所）で充電する", "エンジンをかける（充電が始まる）と画面が勝手に出て、全画面・横向き。エンジンを切って 20 秒で閉じる")])}
  <p class="note">マップの進角の数字は、SHIRATAKI 4スト の仮のマップの値。点火は純正のままなので、実際の点火時期ではない。わかるのは「今どのマスにいるか」と「どのマスに長くいたか」。</p>
</div></section>

<section class="band alt" id="trouble"><div class="in">
  <h2>12　困った時</h2>
  {TROUBLE_TABLE}
  <p class="note">ESP32 の青い LED：点きっぱなし＝回転が来ている、ゆっくり点滅＝回転が来ていない。おかしい時は、モニタの st の画面とアプリの画面を送ってくれれば見る。</p>
</div></section>

<script>
{{
  const K = 'mapmiru11-make:';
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
