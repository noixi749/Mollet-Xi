// マップ見る君の画面。page.html から作る（page.html を直したら、ここも同じに直す）
#pragma once
static const char PAGE[] = R"PAGE(<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#0b0d10">
<title>マップ見る君</title>
<style>
html,body{margin:0;height:100%;background:#0b0d10;color:#e8eaed;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;overflow:hidden;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent}
#app{display:flex;height:100%;box-sizing:border-box;padding:6px;gap:8px}
#left{flex:1;display:flex;flex-direction:column;min-width:0;min-height:0;gap:6px}
#head{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
#st{font-size:12px;color:#8b939c;white-space:nowrap;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis}
#dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#c0392b;margin-right:5px;vertical-align:middle}
button{background:#1d232b;color:#e8eaed;border:1px solid #303844;border-radius:8px;font-size:14px;padding:7px 10px;font-family:inherit}
button.on{background:#2b4a7a;border-color:#4b78bd}
button.demo{background:#5a3d0a;border-color:#c98a1b}
#tachoW{flex:1;position:relative;min-height:0}
#tacho{position:absolute;left:0;top:0;width:100%;height:100%}
#tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
.tile{background:#141a21;border:1px solid #232b35;border-radius:10px;padding:5px 8px 6px;min-width:0}
.lb{font-size:11.5px;color:#8b939c;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.v{font-size:clamp(18px,min(5.8vh,3.3vw),38px);font-weight:700;line-height:1.05;font-variant-numeric:tabular-nums;white-space:nowrap}
.u{font-size:.45em;font-weight:500;color:#8b939c;margin-left:2px}
#mapW{position:relative;flex:none}
#cv{position:absolute;left:0;top:0;width:100%;height:100%}
#ov{position:fixed;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:5}
#ov .card{background:#151a20;border:1px solid #303844;border-radius:12px;padding:14px 16px;max-width:520px;width:92%;max-height:92%;overflow:auto;font-size:14px;line-height:1.55}
#ov h3{margin:0 0 8px;font-size:17px}
#ov .row{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0;align-items:center}
#ov input{width:70px;font-size:16px;background:#0b0d10;color:#e8eaed;border:1px solid #303844;border-radius:6px;padding:5px}
#ov .hint{color:#8b939c;font-size:12.5px}
#ov table{border-collapse:collapse;width:100%;margin:4px 0}
#ov td{padding:2px 4px;border-bottom:1px solid #222a33}
#ov td:last-child{text-align:right;font-variant-numeric:tabular-nums}
#ov b.sec{display:block;margin-top:12px}
#ov .sub{margin-top:8px;font-size:13.5px;color:#c9ced4}
#ov .now{font-variant-numeric:tabular-nums;color:#e8eaed}
#msg{color:#f3c84b;min-height:1.2em}
a{color:#8cc4ff}
@media (orientation:portrait){#app{flex-direction:column}#left{flex:none}#tachoW{flex:none;height:30vh}}
</style></head><body>
<div id="app">
 <div id="left">
  <div id="head">
   <div id="st"><span id="dot"></span><span id="stt">つないでいます</span></div>
   <button id="bDemo">デモ</button><button id="bMode">進角</button><button id="bFs">全画面</button><button id="bSet">設定</button>
  </div>
  <div id="tachoW"><canvas id="tacho"></canvas></div>
  <div id="tiles">
   <div class="tile"><div class="lb" id="lk">負圧</div><div class="v" id="vk">--<span class="u">kPa</span></div></div>
   <div class="tile"><div class="lb" id="lw">水温</div><div class="v" id="vw">--<span class="u">℃</span></div></div>
   <div class="tile"><div class="lb">進角（仮）</div><div class="v" id="va">--<span class="u">°</span></div></div>
   <div class="tile"><div class="lb">最大回転 rpm</div><div class="v" id="vm">--</div></div>
  </div>
 </div>
 <div id="mapW"><canvas id="cv"></canvas></div>
</div>
<div id="ov"><div class="card">
 <h3>設定・情報</h3>
 <table>
  <tr><td>アプリ</td><td id="iA">-</td></tr>
  <tr><td>ファーム</td><td id="iV">-</td></tr>
  <tr><td>最大回転（滞在を消すまで）</td><td id="iM">-</td></tr>
  <tr><td>負圧センサー</td><td id="iS">-</td></tr>
  <tr><td>D34 の電圧</td><td id="iMv">-</td></tr>
  <tr><td>大気で合わせた分</td><td id="iO">-</td></tr>
  <tr><td>水温センサーの抵抗</td><td id="iWr">-</td></tr>
  <tr><td>水温の校正</td><td id="iWn">-</td></tr>
  <tr><td>数えた火花</td><td id="iN">-</td></tr>
  <tr><td>滞在の合計</td><td id="iT">-</td></tr>
 </table>
 <b class="sec">負圧センサーの種類</b>
 <div class="hint">変えると「大気で合わせた分」は消える。変えたら、下で合わせ直す。</div>
 <div class="row"><button id="m0">MPX4250AP</button><button id="m1">トヨタ型</button><button id="m2">スズキ 18590-82C00</button></div>
 <b class="sec">大気で合わせる</b>
 <div class="hint">エンジンを止めて、キー ON の時に押す。桐生あたりなら 100 のままでいい。</div>
 <div class="row"><input id="cK" type="number" value="100" step="0.5"><button id="bCal">今を この kPa にする</button><button id="bCalR">合わせた分を消す</button></div>
 <b class="sec">水温の所に出す物</b>
 <div class="hint">水温センサーが分からない間は「電圧」にして、バッテリーの電圧を出せる（ファーム 1.2 から）。</div>
 <div class="row"><button id="wm0">水温</button><button id="wm1">電圧（バッテリー）</button></div>
 <div class="hint">電圧にする時の基板：<b>R5（100Ω）は付けない</b>（付けたまま 12V をつなぐと ESP32 が壊れる）。R6（10kΩ）はそのまま。2.2kΩ を C1 の 2 本の足に、裏で重ねてはんだ付けする（D32 と GND の間）。⑧ の線は IG 12V（⑨ と同じ所）へ。</div>
 <div class="hint">テスターで測った電圧に合わせる：今 <span class="now" id="vNow">--</span></div>
 <div class="row"><input id="vV" type="number" value="12.6" step="0.01">V<button id="bVc">今を この電圧にする</button><button id="bVr">合わせた分を消す</button></div>
 <b class="sec">水温を合わせる</b>
 <div class="hint">しなくても目安の数字は出る。合わせるなら、下のどれかの時に押す。1 回押すと 1 点。朝イチとサーモの 2 点がそろうと、よく合う。</div>
 <div class="hint">今：<span class="now" id="wNow">--</span>（センサー <span class="now" id="wRo">--</span>）・校正 <span class="now" id="wNn">-</span></div>
 <div class="sub">① 朝イチ（一晩置いて、エンジンをかける前にキー ON）</div>
 <div class="row">その日の気温<input id="wA" type="number" value="10" step="1">℃<button id="bWa">今を 気温にする</button></div>
 <div class="sub">② サーモが開いた時（暖まっていく途中で、ラジエーターの上のホースが急に熱くなった時。ダイハツの軽はだいたい 84℃）</div>
 <div class="row"><input id="wT" type="number" value="84" step="1">℃<button id="bWt">今を この温度にする</button></div>
 <div class="sub">③ 温度計で測った時（非接触温度計でサーモスタットの所の金属・お湯に入れた時）</div>
 <div class="row"><input id="cW" type="number" value="80" step="1">℃<button id="bWcal">今を この温度にする</button></div>
 <div class="row"><button id="bWclr">校正を消す（目安に戻す）</button></div>
 <b class="sec">水温の色</b>
 <div class="hint">この温度から数字の色が変わる。アイドリングでファンが回る前に黄色になるなら、少し上げる。</div>
 <div class="row">黄<input id="wY" type="number" value="95" step="1">℃ 赤<input id="wRd" type="number" value="100" step="1">℃<button id="bWs">決める</button></div>
 <b class="sec">滞在を消す</b>
 <div class="hint">どのマスに何秒いたかと、最大回転を 0 にする。2 回押すと消える。</div>
 <div class="row"><button id="bHr">滞在を消す</button></div>
 <div id="autoSec" style="display:none">
  <b class="sec">専用スマホ（エンジンをかけたら勝手に開く）</b>
  <div class="hint">車の USB（キー ON で電気が来る所）で充電しておくと、エンジンをかけた時にこの画面が勝手に出て、全画面・横向きになる。エンジンを切って 20 秒で閉じる。</div>
  <div class="row"><button id="aOn">自動で開く：切</button></div>
  <table id="aTab"></table>
  <div class="hint">Wi-Fi は、スマホの設定で一度「MapMiru-L500V」（パスワード molletxi）につないで保存しておく（自動でつながるようになる）。「インターネットに接続していません」と出たら「このまま接続」。画面ロックは「なし」にしておくと確実。</div>
 </div>
 <div id="msg"></div>
 <div class="row"><button id="bFw">ファームを更新</button><button id="bConn">Wi-Fi をつなぎ直す</button><button id="bClose">閉じる</button></div>
 <div class="hint" id="fwHint">先にネットのつながる所で、書き込みページから <b>MolletXi_MapMon.bin</b>（merged じゃないほう）をスマホに落としておく。押すとファイルを選ぶ画面になる。</div>
 <div class="hint">マップの数字は SHIRATAKI 4スト版の最初のマップ（仮の値）。今の点火は純正のままで、この箱は見ているだけ。「デモ」を押すと、箱が無くても走っているつもりで動く。</div>
</div></div>
<script>
(function(){
'use strict';
var YEL=6000, RED=6900, TMAX=8000, WYEL=95, WRED=100;
try{var _y=parseFloat(localStorage.getItem('mm-wy')),_r=parseFloat(localStorage.getItem('mm-wr'));if(_y>0&&_r>_y){WYEL=_y;WRED=_r;}}catch(e){}
var RA=[600,800,1000,1500,2000,2500,3000,3500,4000,5000,6000,7500];
var KA=[25,35,45,55,65,75,85,100];
var M=null, H=null, HT=0, mode=0; // 0=進角 1=滞在
var cur={r:0,k:100,s:0,w:null,ok:false}, disp={x:-1,y:-1}, trail=[], lastOk=0, dirty=true, info={};
var demo=false, dm=null, realM=null;
var $=function(i){return document.getElementById(i)};
var cv=$('cv'), ctx=cv.getContext('2d'), tc=$('tacho'), tx=tc.getContext('2d');

// 箱から読めない時のマップ（ファームの最初のマップと同じ式）
function defMap(){var wot=[10,10,10,14,18,21,24,26,27,28,28,28],vac=[15,15,15,12,8,4,0,0],m=[];
 for(var r=0;r<12;r++){var f=RA[r]<=1000?0:(RA[r]<2000?0.5:1);m.push([]);for(var l=0;l<8;l++){var d=Math.min(42,wot[r]+vac[l]*f);m[r].push(Math.round(d*2)/2);}}return m;}

// 軸の上の位置（マスの番号、小数）。はしは半マスまで
function fidx(ax,v){var n=ax.length;
 if(v<=ax[0])return Math.max(-0.5,(v-ax[0])/(ax[1]-ax[0]));
 if(v>=ax[n-1])return Math.min(n-0.5,n-1+(v-ax[n-1])/(ax[n-1]-ax[n-2]));
 for(var i=0;i<n-1;i++)if(v<=ax[i+1])return i+(v-ax[i])/(ax[i+1]-ax[i]);return n-1;}
function seg(ax,v){var n=ax.length;if(v<=ax[0])return[0,0];if(v>=ax[n-1])return[n-2,1];var i=0;while(i<n-2&&v>ax[i+1])i++;return[i,(v-ax[i])/(ax[i+1]-ax[i])];}
function adv(r,k){if(!M)return null;var a=seg(RA,r),b=seg(KA,k),i=a[0],fr=a[1],j=b[0],fl=b[1];
 var t=M[i][j]*(1-fl)+M[i][j+1]*fl,u=M[i+1][j]*(1-fl)+M[i+1][j+1]*fl;return t*(1-fr)+u*fr;}
function near(ax,v){var b=0,bd=1e9;for(var i=0;i<ax.length;i++){var d=Math.abs(ax[i]-v);if(d<bd){bd=d;b=i;}}return b;}
function rl(r){return r>=1000?(r%1000?(r/1000).toFixed(1):(r/1000))+'k':String(r);}

// ---- 大きさ：右のマップは正方形 ----
var S=0;
function size(){var W=window.innerWidth,Hh=window.innerHeight,mw=$('mapW');
 if(W>=Hh){S=Math.floor(Math.min(Hh-12,W*0.62));}else{S=Math.floor(Math.min(W-12,Hh*0.56));}
 mw.style.width=S+'px';mw.style.height=S+'px';fit(cv);fit(tc);trail=[];disp.x=-1;dirty=true;drawTacho();}
function fit(c){var w=c.clientWidth,h=c.clientHeight,d=window.devicePixelRatio||1;
 if(c.width!==Math.round(w*d)||c.height!==Math.round(h*d)){c.width=Math.round(w*d);c.height=Math.round(h*d);}
 c.getContext('2d').setTransform(d,0,0,d,0,0);}

// ---- タコ ----
var A0=Math.PI*0.75, A1=Math.PI*2.25; // 左下から右下まで 270°
function ang(r){return A0+(A1-A0)*Math.max(0,Math.min(1,r/TMAX));}
function drawTacho(){
 var w=tc.clientWidth,h=tc.clientHeight;tx.clearRect(0,0,w,h);if(w<20||h<20)return;
 // 270° の弧：横は 2R、縦は R×1.71。線の太さぶんも入るように
 var R=Math.min((w-10)/2.14,(h-10)/1.85),lw=Math.max(8,R*0.13);
 if(R<20)return;
 var cx0=w/2,cy0=5+lw/2+R+Math.max(0,(h-10-R*1.71-lw)/2);
 tx.lineCap='butt';
 // 地
 tx.lineWidth=lw;tx.strokeStyle='#232a33';tx.beginPath();tx.arc(cx0,cy0,R,A0,A1);tx.stroke();
 tx.strokeStyle='rgba(240,200,40,.35)';tx.beginPath();tx.arc(cx0,cy0,R,ang(YEL),ang(RED));tx.stroke();
 tx.strokeStyle='rgba(230,50,42,.45)';tx.beginPath();tx.arc(cx0,cy0,R,ang(RED),A1);tx.stroke();
 // 今
 var r=cur.ok?Math.min(cur.r,TMAX):0;
 if(r>0){tx.strokeStyle=r>=RED?'#e6322a':r>=YEL?'#f0c828':'#3cbe5a';tx.beginPath();tx.arc(cx0,cy0,R,A0,ang(r));tx.stroke();}
 // 目盛り
 tx.fillStyle='#8b939c';tx.textAlign='center';tx.textBaseline='middle';
 var fs=Math.max(10,Math.round(R*0.12));tx.font='600 '+fs+'px sans-serif';
 for(var k=0;k<=TMAX;k+=500){var a=ang(k),big=k%1000===0,r1=R-lw/2-2,r2=r1-(big?R*0.1:R*0.05);
  tx.strokeStyle=k>=RED?'#e6322a':k>=YEL?'#f0c828':'#59626b';tx.lineWidth=big?2.5:1.5;
  tx.beginPath();tx.moveTo(cx0+Math.cos(a)*r1,cy0+Math.sin(a)*r1);tx.lineTo(cx0+Math.cos(a)*r2,cy0+Math.sin(a)*r2);tx.stroke();
  if(big){var r3=r2-fs*0.85;tx.fillText(String(k/1000),cx0+Math.cos(a)*r3,cy0+Math.sin(a)*r3);}}
 // 数字
 var big=Math.round(R*0.46);tx.fillStyle=r>=RED?'#ff6a5e':'#e8eaed';tx.font='700 '+big+'px sans-serif';
 tx.fillText(cur.ok?String(cur.r>0?Math.round(cur.r/10)*10:0):'----',cx0,cy0+R*0.02);
 tx.fillStyle='#8b939c';tx.font=Math.max(10,Math.round(R*0.12))+'px sans-serif';tx.fillText('rpm  ×1000',cx0,cy0+R*0.4);
}

// ---- マップ ----
var L={};
function layout(){var w=cv.clientWidth,h=cv.clientHeight;var ml=Math.max(36,w*0.08),mb=Math.max(16,h*0.045),mt=2,mr=2;
 L={w:w,h:h,ml:ml,mt:mt,mb:mb,cw:(w-ml-mr)/12,ch:(h-mt-mb)/8};}
function cx(fi){return L.ml+(fi+0.5)*L.cw}
function cy(fl){return L.mt+(7-fl+0.5)*L.ch} // 上が 100kPa（全開）
function hsl(t){var h=220-220*t;return 'hsl('+h+',62%,'+(30+8*t)+'%)';}
function draw(){
 layout();var w=L.w,h=L.h,cw=L.cw,ch=L.ch;
 ctx.clearRect(0,0,w,h);
 if(!M){ctx.fillStyle='#8b939c';ctx.font='16px sans-serif';ctx.textAlign='left';ctx.fillText('マップを読んでいます…',14,30);return;}
 var mn=99,mx=-99,i,j;for(i=0;i<12;i++)for(j=0;j<8;j++){mn=Math.min(mn,M[i][j]);mx=Math.max(mx,M[i][j]);}
 var hm=0;if(H)for(i=0;i<12;i++)for(j=0;j<8;j++)hm=Math.max(hm,H[i][j]);
 var fs=Math.max(9,Math.min(cw*0.42,ch*0.36,20));
 ctx.textAlign='center';ctx.textBaseline='middle';
 for(i=0;i<12;i++)for(j=0;j<8;j++){
  var x=L.ml+i*cw,y=L.mt+(7-j)*ch,txt='';
  if(mode===0){ctx.fillStyle=hsl(mx>mn?(M[i][j]-mn)/(mx-mn):0.5);txt=(M[i][j]%1?M[i][j].toFixed(1):String(M[i][j]));}
  else{var v=H?H[i][j]:0;var a=hm>0?Math.sqrt(v/hm):0;ctx.fillStyle=v>0?'rgba(255,'+Math.round(150-60*a)+',30,'+(0.12+0.78*a)+')':'#14181e';
   if(v>0&&HT>0){var p=v/HT*100;txt=p>=10?p.toFixed(0):p>=0.1?p.toFixed(1):'·';}}
  ctx.fillRect(x+0.5,y+0.5,cw-1,ch-1);
  if(txt!==''){ctx.fillStyle='rgba(255,255,255,.92)';ctx.font='600 '+fs+'px sans-serif';ctx.fillText(txt,x+cw/2,y+ch/2+1);}
 }
 // 軸
 ctx.fillStyle='#8b939c';var af=Math.max(9,Math.min(12,cw*0.34));ctx.font=af+'px sans-serif';
 for(i=0;i<12;i++)ctx.fillText(rl(RA[i]),L.ml+i*cw+cw/2,h-L.mb/2);
 ctx.textAlign='right';for(j=0;j<8;j++)ctx.fillText(String(KA[j]),L.ml-3,L.mt+(7-j)*ch+ch/2);
 ctx.save();ctx.translate(7,L.mt+4*ch);ctx.rotate(-Math.PI/2);ctx.textAlign='center';ctx.font='10px sans-serif';ctx.fillText('負圧 kPa（上＝全開）',0,0);ctx.restore();
 // 今の場所
 if(cur.ok&&cur.r>0){
  var ni=near(RA,cur.r),nj=near(KA,cur.k);
  ctx.strokeStyle='#ffd23a';ctx.lineWidth=3;ctx.strokeRect(L.ml+ni*cw+1.5,L.mt+(7-nj)*ch+1.5,cw-3,ch-3);
  if(trail.length>1){ctx.lineCap='round';ctx.lineJoin='round';
   for(var t=1;t<trail.length;t++){ctx.strokeStyle='rgba(255,255,255,'+(t/trail.length*0.55)+')';ctx.lineWidth=1+3*t/trail.length;
    ctx.beginPath();ctx.moveTo(trail[t-1][0],trail[t-1][1]);ctx.lineTo(trail[t][0],trail[t][1]);ctx.stroke();}}
  ctx.beginPath();ctx.arc(disp.x,disp.y,Math.max(6,Math.min(cw,ch)*0.24),0,7);ctx.fillStyle='#fff';ctx.fill();ctx.lineWidth=2.5;ctx.strokeStyle='#000';ctx.stroke();
 }
}
function frame(){
 if(demo)demoStep();
 if(M&&cur.ok&&cur.r>0){layout();var tx0=cx(fidx(RA,cur.r)),ty0=cy(fidx(KA,cur.k));
  if(disp.x<0){disp.x=tx0;disp.y=ty0;}
  var dx=tx0-disp.x,dy=ty0-disp.y;if(Math.abs(dx)>0.3||Math.abs(dy)>0.3){disp.x+=dx*0.35;disp.y+=dy*0.35;dirty=true;}}
 if(dirty){dirty=false;draw();}
 requestAnimationFrame(frame);
}

// ---- 数字 ----
function show(){
 var ok=cur.ok;
 if(ok&&cur.s){$('vk').innerHTML=Math.round(cur.k)+'<span class="u">kPa</span>';$('lk').textContent='負圧';}
 else{$('vk').innerHTML='--<span class="u">kPa</span>';$('lk').textContent=ok?'負圧センサーなし':'負圧';}
 var w=$('vw');
 if(ok&&info.wm===1&&cur.bv!=null){var bv=cur.bv;w.innerHTML=bv.toFixed(1)+'<span class="u">V</span>';
  w.style.color=bv>=15.2||bv<11.5?'#ff5a4e':bv<12.0?'#f0c828':'';$('lw').textContent=bv<6?'電圧（来ていない）':'電圧';}
 else if(ok&&info.wm===1){w.innerHTML='--<span class="u">V</span>';w.style.color='';$('lw').textContent='電圧';}
 else if(ok&&cur.w!=null){w.innerHTML=Math.round(cur.w)+'<span class="u">℃</span>';w.style.color=cur.w>=WRED?'#ff5a4e':cur.w>=WYEL?'#f0c828':cur.w<60?'#7fb8ff':'';
  $('lw').textContent=cur.w<60?'水温（冷）':'水温';}
 else{w.innerHTML='--<span class="u">℃</span>';w.style.color='';$('lw').textContent=ok?(info.wo===undefined?'水温（ファーム 1.1 から）':'水温センサーなし'):'水温';}
 var a=ok&&cur.r>0?adv(cur.r,cur.s?cur.k:100):null;
 $('va').innerHTML=(a===null?'--':a.toFixed(1))+'<span class="u">°</span>';
 $('vm').textContent=(info.mr!=null?String(info.mr):'--');
 drawTacho();
}
var STX={none:'つないでいます',sys:'Wi-Fi「MapMiru-L500V」を待っています',ask:'Wi-Fi の「接続」を押してください',ok:'箱の返事を待っています',lost:'Wi-Fi が切れました（押すとつなぎ直す）',
 ng:'つなげませんでした（押すとやり直す）',manual:'設定で Wi-Fi「MapMiru-L500V」につないでください',wifi:'箱の返事を待っています'};
function status(){
 if(demo){$('dot').style.background='#f0a020';$('stt').textContent='デモ中';return;}
 var fresh=Date.now()-lastOk<1500;$('dot').style.background=fresh?'#3cbe5a':'#c0392b';
 var nt='つながっていません';if(MM&&!fresh){try{nt=STX[MM.state()]||nt;}catch(e){}}
 $('stt').textContent=fresh?(cur.r>0?'走行中':'止まっています'):nt;
 if(!fresh&&cur.ok){cur.ok=false;show();dirty=true;}}
setInterval(status,500);

var MM=window.MM||null,cbs={},seq=0;
window.__mmResp=function(id,code,body){var c=cbs[id];if(c){delete cbs[id];c(code,body);}};
function nreq(m,u,to){to=to||1500;return new Promise(function(res,rej){var id=++seq,done=false;
 var t=setTimeout(function(){if(done)return;done=true;delete cbs[id];rej('to');},to+700);
 cbs[id]=function(code,body){if(done)return;done=true;clearTimeout(t);
  if(code>=200&&code<300){try{res(JSON.parse(body));}catch(e){rej(e);}}else rej(code);};
 MM.req(id,m,u,to);});}
function get(u,to){if(MM)return nreq('GET',u,to);var c=window.AbortController?new AbortController():null;var tm=setTimeout(function(){if(c)c.abort();},to||1500);
 return fetch(u,{cache:'no-store',signal:c?c.signal:undefined}).then(function(r){clearTimeout(tm);if(!r.ok)throw 0;return r.json();},function(e){clearTimeout(tm);throw e;});}
function post(u){if(MM)return nreq('POST',u,3000);return fetch(u,{method:'POST',cache:'no-store'}).then(function(r){return r.json();});}

function poll(){var t0=Date.now();
 get('/d').then(function(d){lastOk=Date.now();if(demo)return;
  cur.r=d.r;cur.k=d.k;cur.s=d.s;cur.w=(d.wo?d.w/10:null);cur.bv=(d.bv!=null?d.bv/100:null);cur.ok=true;for(var q in d)info[q]=d[q];
  if(cur.r>0&&M){layout();trail.push([cx(fidx(RA,cur.r)),cy(fidx(KA,cur.s?cur.k:100))]);if(trail.length>30)trail.shift();}else trail=[];
  if(!cur.s)cur.k=100;show();dirty=true;status();
  if(!realM)loadMap();
 }).catch(function(){}).then(function(){setTimeout(poll,Math.max(10,100-(Date.now()-t0)));});}
function loadMap(){get('/m',3000).then(function(m){realM=m.m;RA=m.ra;KA=m.ka;if(!demo)M=m.m;info.v=m.v;info.ofs=m.ofs;dirty=true;}).catch(function(){});}
function loadHist(){if(demo)return;get('/h',3000).then(function(h){if(demo)return;H=h.h;HT=h.t;if(mode===1)dirty=true;}).catch(function(){});}
setInterval(loadHist,2000);

// ---- デモ：箱が無くても走っているつもりで動く ----
// 止まる → アイドル → 全開で 1・2・3 速 → アクセルを戻す → 巡航 → 減速、をくり返す。水温は暖まっていく
function demoStart(){
 dm={t:0,last:Date.now(),r:0,k:100,w:42,ph:0,pt:0,gear:1,mr:0,H:[],HT:0};
 for(var i=0;i<12;i++){dm.H.push([0,0,0,0,0,0,0,0]);}
 if(!M)M=realM||defMap();
 H=dm.H;HT=0;trail=[];disp.x=-1;
}
var PH=[ // [秒, 名前]
 [2,'stop'],[3,'idle'],[9,'wot'],[3,'lift'],[7,'cruise'],[4,'decel'],[3,'idle'],[5,'part']];
function wob(t,a,b){return Math.sin(t*a)*0.6+Math.sin(t*b)*0.4;}
function demoStep(){
 var now=Date.now(),dt=Math.min(0.1,(now-dm.last)/1000);dm.last=now;dm.t+=dt;dm.pt+=dt;
 var p=PH[dm.ph];if(dm.pt>=p[0]){dm.pt=0;dm.ph=(dm.ph+1)%PH.length;p=PH[dm.ph];if(p[1]==='wot')dm.gear=1;}
 var tr=dm.r,tk=dm.k,n=p[1],t=dm.t;
 if(n==='stop'){tr=0;tk=100;}
 else if(n==='idle'){tr=820+40*wob(t,3.1,7.3);tk=33+2*wob(t,2.3,5.1);}
 else if(n==='wot'){tk=97+2*wob(t,4,9);
  var up=[0,1150,780,520][dm.gear];tr=Math.min(7400,dm.r+up*dt*(dm.r<2500?0.7:1));
  if(dm.gear<3&&dm.r>(dm.gear===1?5600:6300)){dm.gear++;tr=dm.r*(dm.gear===2?0.58:0.68);}}
 else if(n==='lift'){tr=Math.max(2200,dm.r-1600*dt);tk=24+2*wob(t,3,8);}
 else if(n==='cruise'){tr=2800+120*wob(t,0.7,1.9);tk=58+6*wob(t,0.9,2.7);}
 else if(n==='decel'){tr=Math.max(900,dm.r-700*dt);tk=26+2*wob(t,2,6);}
 else if(n==='part'){tr=Math.min(4200,dm.r+600*dt);tk=72+5*wob(t,1.3,3.1);}
 if(n==='wot'||n==='lift'||n==='decel'||n==='part')dm.r=tr;else dm.r+=(tr-dm.r)*Math.min(1,dt*3);
 dm.k+=(tk-dm.k)*Math.min(1,dt*6);
 // 水温：エンジンが回っていれば暖まる。88℃あたりでサーモスタットが開いて止まる
 var tw=dm.r>0?89+1.5*wob(t,0.2,0.53):dm.w;dm.w+=(tw-dm.w)*dt*(dm.r>0?0.03:0.002)*(dm.r>3500?1.6:1);
 if(dm.r>dm.mr)dm.mr=Math.round(dm.r);
 cur.r=dm.r<50?0:dm.r;cur.k=dm.k;cur.s=1;cur.w=dm.w;cur.ok=true;info.mr=dm.mr;
 if(cur.r>0){var ri=near(RA,cur.r),ki=near(KA,cur.k);dm.H[ri][ki]+=dt;dm.HT+=dt;HT=dm.HT;
  if(Math.floor(dm.t*10)!==Math.floor((dm.t-dt)*10)){layout();trail.push([cx(fidx(RA,cur.r)),cy(fidx(KA,cur.k))]);if(trail.length>30)trail.shift();}}
 else trail=[];
 if(mode===1)dirty=true;
 if(Math.floor(dm.t*10)!==Math.floor((dm.t-dt)*10)){show();dirty=true;}
}
function setDemo(on){demo=on;var b=$('bDemo');b.className=on?'demo':'';b.textContent=on?'デモ中':'デモ';
 if(on){demoStart();}else{dm=null;cur.ok=false;M=realM;H=null;HT=0;trail=[];disp.x=-1;info.mr=undefined;loadHist();if(!realM)loadMap();}
 show();status();dirty=true;}

// ---- ボタン ----
$('bDemo').onclick=function(){setDemo(!demo);};
$('bMode').onclick=function(){mode=1-mode;this.textContent=mode?'滞在':'進角';this.className=mode?'on':'';if(mode)loadHist();dirty=true;};
$('bFs').onclick=function(){if(MM){MM.fullscreen();return;}var e=document.documentElement;
 if(!document.fullscreenElement&&!document.webkitFullscreenElement){var p=e.requestFullscreen?e.requestFullscreen():(e.webkitRequestFullscreen?e.webkitRequestFullscreen():null);
  if(p&&p.then)p.then(function(){if(screen.orientation&&screen.orientation.lock)screen.orientation.lock('landscape').catch(function(){});}).catch(function(){});}
 else{if(document.exitFullscreen)document.exitFullscreen();else if(document.webkitExitFullscreen)document.webkitExitFullscreen();}};
var MSTN=['MPX4250AP','トヨタ型','スズキ 18590-82C00'];
function fillInfo(){$('iA').textContent=MM?MM.version():'ブラウザ';$('iV').textContent=demo?'デモ中':(info.v||'-');$('iM').textContent=(info.mr!=null?info.mr+' rpm':'-');
 $('iS').textContent=(cur.s?'つながっている':'なし（D34 が 0V 近く）')+(info.mst!=null?'・'+MSTN[info.mst]:'');$('iMv').textContent=(info.mv!=null?info.mv+' mV':'-');
 $('iO').textContent=(info.ofs!=null?(info.ofs>0?'+':'')+info.ofs+' kPa':'-');$('iN').textContent=(info.n!=null?info.n:'-');
 $('iWr').textContent=info.wo?(info.wr+' Ω'):(info.wo===0?'なし（線が切れている）':'-');
 $('iWn').textContent=info.wn!=null?(info.wn?info.wn+' 点':'まだ（目安の曲線）'):'-';
 $('wNow').textContent=cur.ok&&cur.w!=null?(cur.w.toFixed(1)+' ℃'):'--';$('wRo').textContent=$('iWr').textContent;$('wNn').textContent=$('iWn').textContent;
 $('iT').textContent=Math.round(HT/60)+' 分';
 $('wm0').className=info.wm===0?'on':'';$('wm1').className=info.wm===1?'on':'';
 $('vNow').textContent=cur.ok&&info.wm===1&&cur.bv!=null?(cur.bv.toFixed(2)+' V'+(info.vk&&info.vk!==1000?'（合わせた分 ×'+(info.vk/1000).toFixed(3)+'）':'')):'--';
 for(var i=0;i<3;i++)$('m'+i).className=(info.mst===i)?'on':'';
 autoFill();}
// ---- 専用スマホ（アプリの時だけ） ----
var AI=null,aHtml='';
function autoFill(){if(!MM||!MM.autoInfo)return;$('autoSec').style.display='block';
 try{AI=JSON.parse(MM.autoInfo());}catch(e){AI={};}
 var b=$('aOn');b.textContent='自動で開く：'+(AI.auto?'入':'切');b.className=AI.auto?'on':'';
 var rows=[['overlay','他のアプリの上に重ねて表示',AI.overlay,'許可する'],['notif','通知',AI.notif,'許可する']];
 if(AI.fsiNeed)rows.push(['fsi','全画面の通知',AI.fsi,'許可する']);
 rows.push(['battery','電池の最適化から外す',AI.battery,'外す']);rows.push(['wifi','スマホの Wi-Fi 設定',null,'開く']);
 var h=rows.map(function(r){return '<tr><td>'+r[1]+'</td><td>'+(r[2]===true?'<span style="color:#3cbe5a">OK</span>':'<button data-a="'+r[0]+'">'+r[3]+'</button>')+'</td></tr>';}).join('');
 if(h!==aHtml){aHtml=h;$('aTab').innerHTML=h;}}
$('aTab').onclick=function(e){var a=e.target&&e.target.getAttribute?e.target.getAttribute('data-a'):null;if(a&&MM&&MM.openAutoSetting)MM.openAutoSetting(a);};
$('aOn').onclick=function(){if(!MM||!MM.setAuto)return;var on=!(AI&&AI.auto);MM.setAuto(on);
 $('msg').textContent=on?'自動で開くを入れました。下の「許可する」も全部押しておいてください':'自動で開くを切りました';setTimeout(autoFill,400);};
var ovT=null;
$('bSet').onclick=function(){$('ov').style.display='flex';$('msg').textContent='';fillInfo();ovT=setInterval(fillInfo,1000);};
$('bClose').onclick=function(){$('ov').style.display='none';clearInterval(ovT);};
window.__mmBack=function(){if($('ov').style.display==='flex'){$('bClose').onclick();return true;}return false;};
$('st').onclick=function(){if(!MM||demo)return;var s=MM.state();if(Date.now()-lastOk>=1500&&s!=='ask')MM.connect();};
$('bConn').onclick=function(){if(MM){MM.connect();$('msg').textContent='つなぎ直しています';}else location.reload();};
var fwBusy=false;
$('bFw').onclick=function(){if(!MM){location.href='/update';return;}if(fwBusy)return;$('msg').textContent='MolletXi_MapMon.bin を選んでください';MM.pickFirmware();};
window.__mmFw=function(stage,pct,m){$('msg').textContent=m;fwBusy=(stage==='send');};
function ng(){$('msg').textContent=demo?'デモ中は使えません（デモを止めてから）':'つながっていません';}
function need11(){if(info.wo===undefined&&info.v){$('msg').textContent='ファームを 1.1 にすると使えます';return true;}return false;}
[0,1,2].forEach(function(i){$('m'+i).onclick=function(){if(demo)return ng();if(need11())return;
 post('/mst?t='+i).then(function(j){if(j.ok){info.mst=j.mst;info.ofs=0;$('msg').textContent=MSTN[i]+' にしました。大気で合わせ直してください';fillInfo();}else $('msg').textContent=j.e;}).catch(ng);};});
$('bCal').onclick=function(){if(demo)return ng();post('/cal?k='+encodeURIComponent($('cK').value)).then(function(j){
 $('msg').textContent=j.ok?('合わせました（'+(j.ofs>0?'+':'')+j.ofs+' kPa）'):j.e;if(j.ok)info.ofs=j.ofs;}).catch(ng);};
$('bCalR').onclick=function(){if(demo)return ng();post('/calr').then(function(){info.ofs=0;$('msg').textContent='合わせた分を消しました';}).catch(ng);};
function wcal(id){if(demo)return ng();if(need11())return;var v=parseFloat($(id).value);
 if(!(v>-20&&v<130)){$('msg').textContent='温度は −20〜130℃ で入れてください';return;}
 post('/wcal?t='+encodeURIComponent(v)).then(function(j){
 $('msg').textContent=j.ok?('今を '+v+'℃ として覚えました（校正 '+j.wn+' 点）'):j.e;if(j.ok)info.wn=j.wn;}).catch(ng);}
function need12(){if(info.wm===undefined&&info.v){$('msg').textContent='ファームを 1.2 にすると使えます';return true;}return false;}
[0,1].forEach(function(i){$('wm'+i).onclick=function(){if(demo)return ng();if(need12())return;
 post('/wm?m='+i).then(function(j){if(j.ok){info.wm=j.wm;fillInfo();show();$('msg').textContent=i?'水温の所に電圧を出します':'水温の所に水温を出します';}else $('msg').textContent=j.e;}).catch(ng);};});
$('bVc').onclick=function(){if(demo)return ng();if(need12())return;var v=parseFloat($('vV').value);
 if(!(v>=6&&v<=18)){$('msg').textContent='電圧は 6〜18V で入れてください';return;}
 post('/vcal?v='+encodeURIComponent(v)).then(function(j){$('msg').textContent=j.ok?('今を '+v+'V に合わせました'):j.e;if(j.ok)info.vk=j.vk;}).catch(ng);};
$('bVr').onclick=function(){if(demo)return ng();if(need12())return;post('/vcal?v=0').then(function(){info.vk=1000;$('msg').textContent='電圧の合わせた分を消しました';}).catch(ng);};
$('bWa').onclick=function(){wcal('wA');};
$('bWt').onclick=function(){wcal('wT');};
$('bWcal').onclick=function(){wcal('cW');};
$('wY').value=WYEL;$('wRd').value=WRED;
$('bWs').onclick=function(){var y=parseFloat($('wY').value),r=parseFloat($('wRd').value);
 if(!(y>40&&y<130&&r>y&&r<=135)){$('msg').textContent='黄は 40〜130℃、赤は黄より上にしてください';return;}
 WYEL=y;WRED=r;try{localStorage.setItem('mm-wy',y);localStorage.setItem('mm-wr',r);}catch(e){}show();$('msg').textContent='水温の色を 黄 '+y+'℃・赤 '+r+'℃ にしました';};
$('bWclr').onclick=function(){if(demo)return ng();if(need11())return;post('/wclr').then(function(){info.wn=0;$('msg').textContent='水温の校正を消しました（目安の曲線に戻る）';}).catch(ng);};
var hrArm=0;
$('bHr').onclick=function(){if(demo){dm.H.forEach(function(r){for(var i=0;i<8;i++)r[i]=0;});dm.HT=0;HT=0;dm.mr=0;$('msg').textContent='デモの滞在を消しました';dirty=true;return;}
 if(Date.now()-hrArm>3000){hrArm=Date.now();$('msg').textContent='もう一度押すと消えます';return;}
 hrArm=0;post('/hr').then(function(){H=null;HT=0;loadHist();$('msg').textContent='滞在を消しました';dirty=true;}).catch(ng);};

window.addEventListener('resize',size);
size();show();loadMap();poll();loadHist();requestAnimationFrame(frame);
})();
</script></body></html>
)PAGE";
