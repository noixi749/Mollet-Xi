// マップ見る君の画面。page.html から作る（page.html を直したら、ここも同じに直す）
#pragma once
static const char PAGE[] = R"PAGE(<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<meta name="theme-color" content="#0b0d10">
<title>マップ見る君</title>
<style>
html,body{margin:0;height:100%;background:#0b0d10;color:#e8eaed;font-family:system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;overflow:hidden;-webkit-user-select:none;user-select:none;-webkit-tap-highlight-color:transparent}
#app{display:flex;flex-direction:column;height:100%}
#top{display:flex;align-items:flex-end;gap:16px;padding:6px 10px 4px;flex-wrap:nowrap}
.blk{display:flex;flex-direction:column;min-width:0}
.lb{font-size:12px;color:#8b939c;white-space:nowrap}
.big{font-size:clamp(34px,min(12vh,17vw),84px);font-weight:700;line-height:.95;font-variant-numeric:tabular-nums;letter-spacing:-1px}
.mid{font-size:clamp(22px,min(7vh,9vw),46px);font-weight:700;line-height:1;font-variant-numeric:tabular-nums}
.u{font-size:.4em;font-weight:500;color:#8b939c;margin-left:3px}
#sp{flex:1}
#st{font-size:12px;color:#8b939c;text-align:right;white-space:nowrap}
#dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#c0392b;margin-right:5px;vertical-align:middle}
.btns{display:flex;gap:6px;margin-top:5px;justify-content:flex-end}
button{background:#1d232b;color:#e8eaed;border:1px solid #303844;border-radius:8px;font-size:14px;padding:7px 10px;font-family:inherit}
button.on{background:#2b4a7a;border-color:#4b78bd}
#bar{position:relative;height:12px;margin:2px 10px 4px;background:#262b32;border-radius:3px;overflow:hidden}
#barf{position:absolute;left:0;top:0;bottom:0;width:0;background:#3cbe5a}
.tick{position:absolute;top:0;bottom:0;width:1px;background:#0b0d10;opacity:.7}
#wrap{flex:1;position:relative;min-height:0;margin:0 4px 4px}
canvas{position:absolute;left:0;top:0;width:100%;height:100%}
#ov{position:fixed;inset:0;background:rgba(0,0,0,.72);display:none;align-items:center;justify-content:center;z-index:5}
#ov .card{background:#151a20;border:1px solid #303844;border-radius:12px;padding:14px 16px;max-width:460px;width:92%;max-height:92%;overflow:auto;font-size:14px;line-height:1.55}
#ov h3{margin:0 0 8px;font-size:17px}
#ov .row{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0}
#ov input{width:70px;font-size:16px;background:#0b0d10;color:#e8eaed;border:1px solid #303844;border-radius:6px;padding:5px}
#ov .hint{color:#8b939c;font-size:12.5px}
#ov table{border-collapse:collapse;width:100%;margin:4px 0}
#ov td{padding:2px 4px;border-bottom:1px solid #222a33}
#ov td:last-child{text-align:right;font-variant-numeric:tabular-nums}
#msg{color:#f3c84b;min-height:1.2em}
a{color:#8cc4ff}
@media (orientation:portrait){#top{flex-wrap:wrap;row-gap:4px}#sp{display:none}#top>.blk:last-child{flex-basis:100%;flex-direction:row;justify-content:space-between;align-items:center}#top>.blk:last-child .btns{margin-top:0}}
</style></head><body>
<div id="app">
 <div id="top">
  <div class="blk"><span class="lb">回転</span><span class="big" id="vr">----</span></div>
  <div class="blk"><span class="lb" id="lk">負圧</span><span class="mid" id="vk">--<span class="u">kPa</span></span></div>
  <div class="blk"><span class="lb">マップの進角（仮）</span><span class="mid" id="va">--<span class="u">°</span></span></div>
  <div id="sp"></div>
  <div class="blk"><div id="st"><span id="dot"></span><span id="stt">つないでいます</span></div>
   <div class="btns"><button id="bMode">進角</button><button id="bFs">全画面</button><button id="bSet">設定</button></div></div>
 </div>
 <div id="bar"><div id="barf"></div></div>
 <div id="wrap"><canvas id="cv"></canvas></div>
</div>
<div id="ov"><div class="card">
 <h3>設定・情報</h3>
 <table>
  <tr><td>ファーム</td><td id="iV">-</td></tr>
  <tr><td>最大回転（滞在を消すまで）</td><td id="iM">-</td></tr>
  <tr><td>負圧センサー</td><td id="iS">-</td></tr>
  <tr><td>D34 の電圧</td><td id="iMv">-</td></tr>
  <tr><td>大気で合わせた分</td><td id="iO">-</td></tr>
  <tr><td>数えた火花</td><td id="iN">-</td></tr>
  <tr><td>滞在の合計</td><td id="iT">-</td></tr>
 </table>
 <b>大気で合わせる</b>
 <div class="hint">エンジンを止めて、キー ON の時に押す。桐生あたりなら 100 のままでいい。</div>
 <div class="row"><input id="cK" type="number" value="100" step="0.5"><button id="bCal">今を この kPa にする</button><button id="bCalR">合わせた分を消す</button></div>
 <b>滞在を消す</b>
 <div class="hint">どのマスに何秒いたかと、最大回転を 0 にする。2 回押すと消える。</div>
 <div class="row"><button id="bHr">滞在を消す</button></div>
 <div id="msg"></div>
 <div class="row"><a href="/update"><button>ファームを更新</button></a><button id="bClose">閉じる</button></div>
 <div class="hint">マップの数字は SHIRATAKI 4スト版の最初のマップ（仮の値）。今の点火は純正のままで、この箱は見ているだけ。</div>
</div></div>
<script>
(function(){
'use strict';
var YEL=6000, RED=6900, BMAX=8000;
var RA=[600,800,1000,1500,2000,2500,3000,3500,4000,5000,6000,7500];
var KA=[25,35,45,55,65,75,85,100];
var M=null, H=null, HT=0, mode=0; // 0=進角 1=滞在
var cur={r:0,k:100,s:0,ok:false}, disp={x:-1,y:-1}, trail=[], lastOk=0, dirty=true, info={};
var $=function(i){return document.getElementById(i)};
var cv=$('cv'), ctx=cv.getContext('2d');

// ---- 目盛り ----
(function(){var b=$('bar');for(var r=1000;r<BMAX;r+=1000){var t=document.createElement('div');t.className='tick';t.style.left=(r/BMAX*100)+'%';b.appendChild(t);}
 [[YEL,'#f0c828'],[RED,'#e6322a']].forEach(function(a){var t=document.createElement('div');t.className='tick';t.style.left=(a[0]/BMAX*100)+'%';t.style.width='2px';t.style.background=a[1];t.style.opacity=1;b.appendChild(t);});})();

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

// ---- 描く ----
var L={};
function layout(){var w=cv.clientWidth,h=cv.clientHeight,dpr=window.devicePixelRatio||1;
 if(cv.width!==Math.round(w*dpr)||cv.height!==Math.round(h*dpr)){cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr);}
 ctx.setTransform(dpr,0,0,dpr,0,0);
 var ml=34,mb=18,mt=2,mr=2;L={w:w,h:h,ml:ml,mt:mt,cw:(w-ml-mr)/12,ch:(h-mt-mb)/8};}
function cx(fi){return L.ml+(fi+0.5)*L.cw}
function cy(fl){return L.mt+(7-fl+0.5)*L.ch} // 上が 100kPa（全開）
function hsl(t){var h=220-220*t;return 'hsl('+h+',62%,'+(30+8*t)+'%)';}
function draw(){
 layout();var w=L.w,h=L.h,cw=L.cw,ch=L.ch;
 ctx.clearRect(0,0,w,h);
 if(!M){ctx.fillStyle='#8b939c';ctx.font='16px sans-serif';ctx.fillText('マップを読んでいます…',20,30);return;}
 var mn=99,mx=-99,i,j;for(i=0;i<12;i++)for(j=0;j<8;j++){mn=Math.min(mn,M[i][j]);mx=Math.max(mx,M[i][j]);}
 var hm=0;if(H)for(i=0;i<12;i++)for(j=0;j<8;j++)hm=Math.max(hm,H[i][j]);
 var fs=Math.max(9,Math.min(cw*0.36,ch*0.5,22));
 ctx.textAlign='center';ctx.textBaseline='middle';
 for(i=0;i<12;i++)for(j=0;j<8;j++){
  var x=L.ml+i*cw,y=L.mt+(7-j)*ch,txt='';
  if(mode===0){ctx.fillStyle=hsl(mx>mn?(M[i][j]-mn)/(mx-mn):0.5);txt=(M[i][j]%1?M[i][j].toFixed(1):M[i][j]);}
  else{var v=H?H[i][j]:0;var a=hm>0?Math.sqrt(v/hm):0;ctx.fillStyle=v>0?'rgba(255,'+Math.round(150-60*a)+',30,'+(0.12+0.78*a)+')':'#14181e';
   if(v>0&&HT>0){var p=v/HT*100;txt=p>=10?p.toFixed(0):p>=0.1?p.toFixed(1):'·';}}
  ctx.fillRect(x+0.5,y+0.5,cw-1,ch-1);
  if(txt!==''){ctx.fillStyle='rgba(255,255,255,.92)';ctx.font='600 '+fs+'px sans-serif';ctx.fillText(txt,x+cw/2,y+ch/2+1);}
 }
 // 軸
 ctx.fillStyle='#8b939c';ctx.font=Math.max(10,Math.min(13,cw*0.3))+'px sans-serif';
 for(i=0;i<12;i++)ctx.fillText(rl(RA[i]),L.ml+i*cw+cw/2,h-8);
 ctx.textAlign='right';for(j=0;j<8;j++)ctx.fillText(KA[j],L.ml-5,L.mt+(7-j)*ch+ch/2);
 ctx.save();ctx.translate(9,L.mt+4*ch);ctx.rotate(-Math.PI/2);ctx.textAlign='center';ctx.font='10px sans-serif';ctx.fillText('負圧 kPa（上＝全開）',0,0);ctx.restore();
 // 今の場所
 if(cur.ok&&cur.r>0){
  var ni=near(RA,cur.r),nj=near(KA,cur.k);
  ctx.strokeStyle='#ffd23a';ctx.lineWidth=3;ctx.strokeRect(L.ml+ni*cw+1.5,L.mt+(7-nj)*ch+1.5,cw-3,ch-3);
  if(trail.length>1){ctx.lineCap='round';ctx.lineJoin='round';
   for(var t=1;t<trail.length;t++){ctx.strokeStyle='rgba(255,255,255,'+(t/trail.length*0.55)+')';ctx.lineWidth=1+3*t/trail.length;
    ctx.beginPath();ctx.moveTo(trail[t-1][0],trail[t-1][1]);ctx.lineTo(trail[t][0],trail[t][1]);ctx.stroke();}}
  ctx.beginPath();ctx.arc(disp.x,disp.y,Math.max(6,Math.min(cw,ch)*0.2),0,7);ctx.fillStyle='#fff';ctx.fill();ctx.lineWidth=2.5;ctx.strokeStyle='#000';ctx.stroke();
 }
}
function frame(){
 if(M&&cur.ok&&cur.r>0){layout();var tx=cx(fidx(RA,cur.r)),ty=cy(fidx(KA,cur.k));
  if(disp.x<0){disp.x=tx;disp.y=ty;}
  var dx=tx-disp.x,dy=ty-disp.y;if(Math.abs(dx)>0.3||Math.abs(dy)>0.3){disp.x+=dx*0.35;disp.y+=dy*0.35;dirty=true;}}
 if(dirty){dirty=false;draw();}
 requestAnimationFrame(frame);
}

// ---- 数字 ----
function show(){
 var ok=cur.ok;
 $('vr').textContent=ok?(cur.r>0?String(Math.round(cur.r/10)*10):'0'):'----';
 if(ok&&cur.s){$('vk').innerHTML=Math.round(cur.k)+'<span class="u">kPa</span>';$('lk').textContent='負圧';}
 else{$('vk').innerHTML='--<span class="u">kPa</span>';$('lk').textContent=ok?'負圧センサーなし':'負圧';}
 var a=ok&&cur.r>0?adv(cur.r,cur.s?cur.k:100):null;
 $('va').innerHTML=(a===null?'--':a.toFixed(1))+'<span class="u">°</span>';
 var r=ok?Math.min(cur.r,BMAX):0,f=$('barf');f.style.width=(r/BMAX*100)+'%';
 f.style.background=r>=RED?'#e6322a':r>=YEL?'#f0c828':'#3cbe5a';
}
function status(){var fresh=Date.now()-lastOk<1500;$('dot').style.background=fresh?'#3cbe5a':'#c0392b';
 $('stt').textContent=fresh?(cur.r>0?'走行中':'止まっています'):'つながっていません';
 if(!fresh&&cur.ok){cur.ok=false;show();dirty=true;}}
setInterval(status,500);

function get(u,to){var c=window.AbortController?new AbortController():null;var tm=setTimeout(function(){if(c)c.abort();},to||1500);
 return fetch(u,{cache:'no-store',signal:c?c.signal:undefined}).then(function(r){clearTimeout(tm);if(!r.ok)throw 0;return r.json();},function(e){clearTimeout(tm);throw e;});}
function post(u){return fetch(u,{method:'POST',cache:'no-store'}).then(function(r){return r.json();});}

function poll(){var t0=Date.now();
 get('/d').then(function(d){cur.r=d.r;cur.k=d.k;cur.s=d.s;cur.ok=true;lastOk=Date.now();for(var q in d)info[q]=d[q];
  if(cur.r>0&&M){layout();trail.push([cx(fidx(RA,cur.r)),cy(fidx(KA,cur.s?cur.k:100))]);if(trail.length>30)trail.shift();}else trail=[];
  if(!cur.s)cur.k=100;show();dirty=true;status();
  if(!M)loadMap();
 }).catch(function(){}).then(function(){setTimeout(poll,Math.max(10,100-(Date.now()-t0)));});}
function loadMap(){get('/m',3000).then(function(m){RA=m.ra;KA=m.ka;M=m.m;info.v=m.v;info.ofs=m.ofs;dirty=true;}).catch(function(){});}
function loadHist(){get('/h',3000).then(function(h){H=h.h;HT=h.t;if(mode===1)dirty=true;}).catch(function(){});}
setInterval(loadHist,2000);

// ---- ボタン ----
$('bMode').onclick=function(){mode=1-mode;this.textContent=mode?'滞在':'進角';this.className=mode?'on':'';if(mode)loadHist();dirty=true;};
$('bFs').onclick=function(){var e=document.documentElement;
 if(!document.fullscreenElement&&!document.webkitFullscreenElement){var p=e.requestFullscreen?e.requestFullscreen():(e.webkitRequestFullscreen?e.webkitRequestFullscreen():null);
  if(p&&p.then)p.then(function(){if(screen.orientation&&screen.orientation.lock)screen.orientation.lock('landscape').catch(function(){});}).catch(function(){});}
 else{if(document.exitFullscreen)document.exitFullscreen();else if(document.webkitExitFullscreen)document.webkitExitFullscreen();}};
function fillInfo(){$('iV').textContent=info.v||'-';$('iM').textContent=(info.mr!=null?info.mr+' rpm':'-');
 $('iS').textContent=cur.s?'つながっている':'なし（D34 が 0V 近く）';$('iMv').textContent=(info.mv!=null?info.mv+' mV':'-');
 $('iO').textContent=(info.ofs!=null?(info.ofs>0?'+':'')+info.ofs+' kPa':'-');$('iN').textContent=(info.n!=null?info.n:'-');
 $('iT').textContent=Math.round(HT/60)+' 分';}
var ovT=null;
$('bSet').onclick=function(){$('ov').style.display='flex';$('msg').textContent='';fillInfo();ovT=setInterval(fillInfo,1000);};
$('bClose').onclick=function(){$('ov').style.display='none';clearInterval(ovT);};
$('bCal').onclick=function(){post('/cal?k='+encodeURIComponent($('cK').value)).then(function(j){
 $('msg').textContent=j.ok?('合わせました（'+(j.ofs>0?'+':'')+j.ofs+' kPa）'):j.e;if(j.ok)info.ofs=j.ofs;}).catch(function(){$('msg').textContent='つながっていません';});};
$('bCalR').onclick=function(){post('/calr').then(function(){info.ofs=0;$('msg').textContent='合わせた分を消しました';}).catch(function(){$('msg').textContent='つながっていません';});};
var hrArm=0;
$('bHr').onclick=function(){if(Date.now()-hrArm>3000){hrArm=Date.now();$('msg').textContent='もう一度押すと消えます';return;}
 hrArm=0;post('/hr').then(function(){H=null;HT=0;loadHist();$('msg').textContent='滞在を消しました';dirty=true;}).catch(function(){$('msg').textContent='つながっていません';});};

window.addEventListener('resize',function(){trail=[];disp.x=-1;dirty=true;});
loadMap();poll();loadHist();requestAnimationFrame(frame);
})();
</script></body></html>
)PAGE";
