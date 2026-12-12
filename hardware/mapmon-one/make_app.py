# 作り方（PDF 用の manual.html）から、スマホのアプリ用の画面（app.html）を作る
#  ・印刷用の決まり（@page・改ページ）を外して、スマホの幅に合わせる
#  ・□ を押せるチェックにして、押した所はスマホに残す
#  ・上に「もくじ」
import re

src = open("manual.html", encoding="utf-8").read()

# ---- 章に番号の印（もくじから飛ぶ） ----
toc = []
n = [0]


def sec(m):
    n[0] += 1
    return f'<section class="chap" id="s{n[0]}">'


src = re.sub(r'<section class="chap">', sec, src)
for m in re.finditer(r'<section class="chap" id="(s\d+)">\s*<h2><span class="no">([^<]*)</span>([^<]*)</h2>', src):
    toc.append((m.group(1), m.group(2), m.group(3)))

# ---- □ を押せるチェックに ----
k = [0]


def cb(_m):
    k[0] += 1
    return f'<input type="checkbox" class="cb" id="c{k[0]}">'


src = re.sub(r'<span class="box"></span>', cb, src)
src = re.sub(r'<span class="cbox"></span>', cb, src)
# チェックの行は、行ごと押せるように label に
src = src.replace('<li><input type="checkbox"', '<li><label class="row"><input type="checkbox"')
src = re.sub(r'(<li><label class="row"><input type="checkbox" class="cb" id="c\d+">)<div>(.*?)</div></li>', r'\1<div>\2</div></label></li>', src, flags=re.S)

# ---- 見た目（スマホ用） ----
css = '''
@page { size: auto; margin: 0; }
html { -webkit-text-size-adjust: 100%; }
body { font-size: 15.5px; line-height: 1.65; padding: 0 14px 40px; max-width: 820px; margin: 0 auto; background: #fff; }
.pb { display: none; }
section.chap { break-before: auto; margin-top: 30px; padding-top: 18px; border-top: 3px solid #16181b; scroll-margin-top: 64px; }
.cover { min-height: 0; padding-top: 12px; }
h1 { font-size: 28px; } h2 { font-size: 21px; } h3 { font-size: 17px; }
.srow { grid-template-columns: 1fr; }
figure.stepfig svg, figure.mini svg, figure.tiny svg, figure.small svg, .cover figure svg { width: 100%; }
.flow { grid-template-columns: 1fr 1fr; }
.two { grid-template-columns: 1fr; }
.ck li { padding: 0; }
.ck label.row { display: flex; gap: 10px; padding: 9px 0; cursor: pointer; width: 100%; }
input.cb { flex: none; width: 22px; height: 22px; margin: 2px 0 0; accent-color: #d3361b; }
.ck label.row:has(input:checked) b { text-decoration: line-through; text-decoration-color: #d3361b; }
table { font-size: 13.5px; }
td, th { padding: 6px 5px; }
.hole { font-size: 13.5px; }
.zoomable { cursor: zoom-in; }
#bar { position: sticky; top: 0; z-index: 5; background: #fff; margin: 0 -14px; padding: 8px 14px; border-bottom: 1.5px solid #16181b; display: flex; gap: 8px; align-items: center; }
#bar b { flex: 1; font-size: 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
#bar select { font-size: 15px; padding: 6px; border: 1.5px solid #16181b; border-radius: 8px; background: #fff; max-width: 55%; }
#prog { font-size: 12.5px; color: #59616a; white-space: nowrap; }
#zv { position: fixed; inset: 0; background: rgba(255,255,255,.98); z-index: 9; display: none; overflow: auto; -webkit-overflow-scrolling: touch; }
#zv .in { width: 1300px; padding: 56px 12px 20px; }
#zv svg { width: 100%; height: auto; }
#zv button { position: fixed; top: 10px; right: 10px; font-size: 16px; padding: 8px 14px; border: 1.5px solid #16181b; border-radius: 999px; background: #fff; z-index: 10; }
#zv .tip { position: fixed; top: 16px; left: 14px; font-size: 13px; color: #59616a; }
'''
src = src.replace("</style></head>", css + "</style></head>")

opts = "".join(f'<option value="{i}">{no}　{t}</option>' for i, no, t in toc)
bar = f'''<div id="bar"><b>マップ見る君 の作り方</b><span id="prog"></span><select id="toc"><option value="">もくじ</option>{opts}</select></div>
<div id="zv"><span class="tip">指で広げて大きくできる</span><button id="zx">閉じる</button><div class="in" id="zin"></div></div>
'''
src = src.replace("<body>\n", "<body>\n" + bar, 1)

js = '''<script>
(function(){
 var K='mapmiru-manual11:';
 var cbs=document.querySelectorAll('input.cb');
 function prog(){var d=0;for(var i=0;i<cbs.length;i++)if(cbs[i].checked)d++;document.getElementById('prog').textContent=d+' / '+cbs.length;}
 for(var i=0;i<cbs.length;i++){(function(c){try{c.checked=localStorage.getItem(K+c.id)==='1';}catch(e){}
  c.addEventListener('change',function(){try{localStorage.setItem(K+c.id,c.checked?'1':'0');}catch(e){}prog();});})(cbs[i]);}
 prog();
 var t=document.getElementById('toc');
 t.addEventListener('change',function(){var s=document.getElementById(t.value);if(s)s.scrollIntoView();t.value='';});
 // 図を押すと大きく（横に広い図を、指で広げて見られる）
 var zv=document.getElementById('zv'),zin=document.getElementById('zin');
 var figs=document.querySelectorAll('figure');
 for(var j=0;j<figs.length;j++){(function(f){var s=f.querySelector('svg');if(!s)return;f.classList.add('zoomable');
  f.addEventListener('click',function(){zin.innerHTML='';zin.appendChild(s.cloneNode(true));zv.style.display='block';zv.scrollTop=0;zv.scrollLeft=0;});})(figs[j]);}
 document.getElementById('zx').addEventListener('click',function(){zv.style.display='none';zin.innerHTML='';});
 window.__back=function(){if(zv.style.display==='block'){zv.style.display='none';zin.innerHTML='';return true;}return false;};
})();
</script>
'''
src = src.replace("</body></html>", js + "</body></html>")
src = src.replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">', 1)
open("app.html", "w", encoding="utf-8").write(src)
print(len(src), "チェック", k[0], "章", len(toc))
