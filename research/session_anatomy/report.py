"""Builds the self-contained dark dashboard for analyze_session.py output."""
import json

HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Session Anatomy — __DATE__</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
:root{--bg:#0b0f14;--panel:#121821;--line:#1f2a36;--tx:#e6edf3;--mut:#8b98a8;--up:#3ddc97;--dn:#ff5d6c;--acc:#5cc8ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 -apple-system,Segoe UI,Inter,sans-serif}
header{padding:18px 22px;border-bottom:1px solid var(--line);display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
h1{font-size:20px;margin:0}h2{font-size:15px;margin:0 0 10px;color:var(--acc);font-weight:600}
.mut{color:var(--mut)}.wrap{padding:16px 22px;display:grid;gap:16px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media(max-width:900px){.grid2{grid-template-columns:1fr}}
ul.f{margin:0;padding-left:18px}ul.f li{margin:3px 0}
table{border-collapse:collapse;width:100%;font-size:12px}th,td{padding:5px 7px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{position:sticky;top:0;background:#16202b;cursor:pointer;color:var(--mut);font-weight:600}td:first-child,th:first-child{text-align:left}
tr:hover td{background:#17212c}.tbl{max-height:520px;overflow:auto}
.pos{color:var(--up)}.neg{color:var(--dn)}
.small{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.sm{background:#0f151d;border:1px solid var(--line);border-radius:8px;padding:6px;cursor:pointer}
.sm b{font-size:12px}.sm span{font-size:11px}
select{background:#0f151d;color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:6px 8px}
.badge{display:inline-block;padding:1px 7px;border-radius:9px;background:#1b2836;color:var(--acc);font-size:11px;margin-left:6px}
</style></head><body>
<header><h1>Session Anatomy</h1><span class="mut">__DATE__ · top-50 S&P 500 + ANT + SPCX · Alpaca SIP</span><span id="syn"></span></header>
<div class="wrap">
<div class="card"><h2>Findings & confluence</h2><ul class="f" id="find"></ul></div>
<div class="card"><h2>Ticker deep-dive <select id="pick"></select><span id="tinfo" class="mut" style="font-size:12px;margin-left:8px"></span></h2><div id="chart" style="height:640px"></div></div>
<div class="grid2">
 <div class="card"><h2>Market breadth & confluence (per minute)</h2><div id="breadth" style="height:360px"></div></div>
 <div class="card"><h2>Trend Day Score vs RVOL</h2><div id="scatter" style="height:360px"></div></div>
</div>
<div class="card"><h2>Shape of the day — small multiples, grouped by shape cluster</h2><div id="shapes"></div></div>
<div class="grid2">
 <div class="card"><h2>5-min return correlation (clustered)</h2><div id="corr" style="height:560px"></div></div>
 <div class="card"><h2>Biggest prints</h2><div class="tbl" id="bigs" style="max-height:560px"></div></div>
</div>
<div class="card"><h2>Every metric <span class="mut" style="font-size:12px">(click headers to sort, click a row to chart it)</span></h2><div class="tbl" id="tbl"></div></div>
</div>
<script>
const D=__DATA__;
const C={up:'#3ddc97',dn:'#ff5d6c',acc:'#5cc8ff',mut:'#8b98a8',grid:'#1f2a36',tx:'#e6edf3'};
const L=(o)=>Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{color:C.tx,size:11},margin:{l:50,r:20,t:10,b:30},
 xaxis:{gridcolor:C.grid},yaxis:{gridcolor:C.grid},legend:{orientation:'h',y:1.08},hovermode:'x unified'},o);
if(D.synthetic)document.getElementById('syn').innerHTML='<span class="badge" style="color:#ffb347">SYNTHETIC TEST DATA</span>';
document.getElementById('find').innerHTML=D.findings.map(f=>`<li>${f.replace(/</g,'&lt;')}</li>`).join('');
const M=D.metrics, S=D.series;
const syms=D.symbols;
const pick=document.getElementById('pick');pick.innerHTML=syms.map(s=>`<option>${s}</option>`).join('');
function chart(s){
 pick.value=s;const d=S[s],m=M[s];
 const up=d.vwap.map((v,i)=>v+d.sd[i]),dn=d.vwap.map((v,i)=>v-d.sd[i]),up2=d.vwap.map((v,i)=>v+2*d.sd[i]),dn2=d.vwap.map((v,i)=>v-2*d.sd[i]);
 const tr=[{type:'candlestick',x:d.t,open:d.o,high:d.h,low:d.l,close:d.c,name:s,increasing:{line:{color:C.up}},decreasing:{line:{color:C.dn}},yaxis:'y'},
 {x:d.t,y:d.vwap,name:'VWAP',line:{color:'#ffd166',width:1.5},yaxis:'y'},
 {x:d.t,y:up,name:'±1σ',line:{color:'#5cc8ff',width:.8,dash:'dot'},yaxis:'y'},{x:d.t,y:dn,showlegend:false,line:{color:'#5cc8ff',width:.8,dash:'dot'},yaxis:'y'},
 {x:d.t,y:up2,name:'±2σ',line:{color:'#a78bfa',width:.8,dash:'dot'},yaxis:'y'},{x:d.t,y:dn2,showlegend:false,line:{color:'#a78bfa',width:.8,dash:'dot'},yaxis:'y'},
 {type:'bar',x:d.t,y:d.v,name:'Volume',marker:{color:d.c.map((c,i)=>c>=d.o[i]?'rgba(61,220,151,.55)':'rgba(255,93,108,.55)')},yaxis:'y2'},
 {x:d.t,y:d.cvd,name:'CVD',line:{color:C.acc,width:1.6},fill:'tozeroy',fillcolor:'rgba(92,200,255,.08)',yaxis:'y3'},
 {x:d.t,y:d.wvad,name:'WVAD',line:{color:'#f78c6b',width:1.2},yaxis:'y4'}];
 const shapes=[];const lv=d.levels;
 [['prev_close','#8b98a8'],['prev_high','#3ddc97'],['prev_low','#ff5d6c'],['pm_high','#c3e88d'],['pm_low','#f07178']].forEach(([k,col])=>{
  if(lv[k]!=null&&isFinite(lv[k]))shapes.push({type:'line',xref:'paper',x0:0,x1:1,y0:lv[k],y1:lv[k],yref:'y',line:{color:col,width:1,dash:'dash'}});});
 Plotly.react('chart',tr,L({shapes,xaxis:{rangeslider:{visible:false},gridcolor:C.grid,type:'category',nticks:14},
  yaxis:{domain:[.42,1],gridcolor:C.grid},yaxis2:{domain:[.30,.40],gridcolor:C.grid},yaxis3:{domain:[.14,.28],gridcolor:C.grid,title:{text:'CVD'}},
  yaxis4:{domain:[0,.12],gridcolor:C.grid,title:{text:'WVAD'}}}),{responsive:true,displaylogo:false});
 const f=(x,d=2)=>x==null?'–':(+x).toFixed(d);
 document.getElementById('tinfo').innerHTML=`${m.shape} · o→c ${f(m.open_to_close_pct)}% · gap ${f(m.gap_pct)}% · RVOL ${f(m.rvol)} · Trend ${f(m.trend_day_score,0)} · confluence ${m.confluence_votes}/${m.confluence_of} · CVD ${f(m.cvd_pct_of_volume,1)}% vol (${m.cvd_source}) · HOD ${m.hod_time} LOD ${m.lod_time} · similar: ${(m.similar||[]).map(x=>x[0]).join(', ')}`;
}
pick.onchange=()=>chart(pick.value);
const B=D.breadth;
Plotly.newPlot('breadth',[{x:B.t,y:B.pct_above_vwap,name:'% above VWAP',line:{color:'#ffd166'}},{x:B.t,y:B.pct_cvd_rising,name:'% CVD rising (5m)',line:{color:C.acc}},
 {x:B.t,y:B.confluence_long,name:'Long confluence',line:{color:C.up},fill:'tozeroy',fillcolor:'rgba(61,220,151,.1)'},{x:B.t,y:B.confluence_short,name:'Short confluence',line:{color:C.dn},fill:'tozeroy',fillcolor:'rgba(255,93,108,.1)'},
 {x:B.t,y:B.eq_weight_index,name:'Eq-wt basket %',yaxis:'y2',line:{color:'#e6edf3',width:1}}],
 L({xaxis:{type:'category',nticks:10,gridcolor:C.grid},yaxis:{range:[0,100],gridcolor:C.grid},yaxis2:{overlaying:'y',side:'right',showgrid:false}}),{responsive:true,displaylogo:false});
const st=syms.filter(s=>!D.benchmarks.includes(s));
Plotly.newPlot('scatter',[{x:st.map(s=>M[s].rvol),y:st.map(s=>M[s].trend_day_score),text:st,mode:'markers+text',textposition:'top center',
 marker:{size:st.map(s=>8+Math.min(20,Math.abs(M[s].cvd_pct_of_volume||0))),color:st.map(s=>M[s].cvd_pct_of_volume),colorscale:[[0,C.dn],[.5,'#444'],[1,C.up]],cmid:0,showscale:true,colorbar:{title:{text:'CVD%'}}},type:'scatter'}],
 L({hovermode:'closest',xaxis:{title:{text:'RVOL'},gridcolor:C.grid},yaxis:{title:{text:'Trend Day Score'},gridcolor:C.grid}}),{responsive:true,displaylogo:false});
// shapes
const sh=document.getElementById('shapes');const cl={};st.forEach(s=>{(cl[M[s].shape_cluster]=cl[M[s].shape_cluster]||[]).push(s)});
Object.keys(cl).sort().forEach(k=>{const box=document.createElement('div');box.style.margin='8px 0 14px';
 const lbl=cl[k].map(s=>M[s].shape);const mode=lbl.sort((a,b)=>lbl.filter(v=>v===a).length-lbl.filter(v=>v===b).length).pop();
 box.innerHTML=`<div class="mut" style="margin-bottom:6px">Cluster ${k} · mostly “${mode}” · ${cl[k].length} names</div><div class="small"></div>`;sh.appendChild(box);
 cl[k].forEach(s=>{const e=document.createElement('div');e.className='sm';e.onclick=()=>{chart(s);window.scrollTo({top:document.getElementById('chart').offsetTop-80,behavior:'smooth'})};
  const v=M[s].open_to_close_pct;e.innerHTML=`<b>${s}</b> <span class="${v>=0?'pos':'neg'}">${v>=0?'+':''}${(+v).toFixed(2)}%</span><div style="height:60px"></div>`;
  box.querySelector('.small').appendChild(e);
  Plotly.newPlot(e.lastChild,[{y:S[s].shape,line:{color:v>=0?C.up:C.dn,width:1.5},hoverinfo:'skip'}],{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',margin:{l:0,r:0,t:0,b:0},xaxis:{visible:false},yaxis:{visible:false,range:[-.05,1.05]},showlegend:false},{staticPlot:true});});});
Plotly.newPlot('corr',[{z:D.corr.m,x:D.corr.order,y:D.corr.order,type:'heatmap',colorscale:[[0,'#2b1a4a'],[.5,'#0b0f14'],[1,'#5cc8ff']],zmin:-1,zmax:1}],
 L({hovermode:'closest',margin:{l:50,r:10,t:10,b:50},xaxis:{tickfont:{size:8}},yaxis:{tickfont:{size:8},autorange:'reversed'}}),{responsive:true,displaylogo:false});
const all=[];Object.entries(D.big_prints||{}).forEach(([s,a])=>a.forEach(b=>all.push({tk:s,...b})));all.sort((a,b)=>b.usd-a.usd);
document.getElementById('bigs').innerHTML=all.length?`<table><tr><th>Ticker</th><th>Time (UTC)</th><th>Price</th><th>Shares</th><th>$</th><th>Side</th></tr>`+
 all.slice(0,150).map(b=>`<tr><td>${b.tk}</td><td>${b.t.slice(11)}</td><td>${b.p}</td><td>${(+b.sz).toLocaleString()}</td><td>${(b.usd/1e6).toFixed(2)}M</td><td class="${b.side=='buy'?'pos':'neg'}">${b.side}</td></tr>`).join('')+'</table>':'<span class="mut">No tick data in this run.</span>';
// metrics table
const cols=[['ticker','Ticker'],['shape','Shape'],['trend_day_score','Trend'],['confluence_votes','Conf'],['open_to_close_pct','O→C %'],['day_ret_pct','Day %'],['gap_pct','Gap %'],['pm_change_pct','PM %'],
 ['pm_vol_pct_of_adv','PM vol %ADV'],['rvol','RVOL'],['range_vs_atr','Range/ATR'],['close_location','CLV'],['efficiency','Eff'],['trend_r2','R²'],['first30_ret_pct','1st30 %'],['after30_ret_pct','After30 %'],
 ['pct_time_above_vwap','%>VWAP'],['vwap_crosses','VWAP x'],['close_vs_vwap_atr','C-VWAP/ATR'],['cvd_pct_of_volume','CVD %vol'],['cvd_price_corr','CVD~Px'],['cvd_bull_div','Bull div'],['cvd_bear_div','Bear div'],
 ['wvad_pct_of_volume','WVAD %'],['big_prints_net_usd_m','Big net $M'],['beta_spy','β'],['corr_spy','ρ SPY'],['lead_lag_vs_spy_5m','Lag'],['rel_strength_vs_spy_pct','RS vs SPY'],
 ['hod_time','HOD'],['lod_time','LOD'],['orb15_first_break','ORB15'],['orb15_held','held'],['gap_filled','Gap fill'],['dollar_volume_m','$Vol M'],['realized_vol_ann_pct','RV %'],['ah_change_pct','AH %']];
let sortK='trend_day_score',dir=-1;
function table(){const rows=syms.map(s=>M[s]).sort((a,b)=>{const x=a[sortK],y=b[sortK];return (x>y?1:x<y?-1:0)*dir});
 const fmt=(k,v)=>{if(v==null)return'–';if(typeof v==='number'){const t=Math.abs(v)>=1000?v.toFixed(0):Math.abs(v)>=100?v.toFixed(1):v.toFixed(2);
  const signed=/pct|score|ret|div|corr|vwap_atr|net|rel|gap/.test(k)&&!/time|crosses/.test(k);return `<span class="${signed?(v>0?'pos':v<0?'neg':''):''}">${t}</span>`}return v};
 document.getElementById('tbl').innerHTML='<table><tr>'+cols.map(([k,l])=>`<th data-k="${k}">${l}${k==sortK?(dir>0?' ▲':' ▼'):''}</th>`).join('')+'</tr>'+
 rows.map(r=>'<tr data-s="'+r.ticker+'">'+cols.map(([k])=>`<td>${fmt(k,r[k])}</td>`).join('')+'</tr>').join('')+'</table>';
 document.querySelectorAll('#tbl th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;dir=k==sortK?-dir:-1;sortK=k;table()});
 document.querySelectorAll('#tbl tr[data-s]').forEach(tr=>tr.onclick=()=>{chart(tr.dataset.s);window.scrollTo({top:document.getElementById('chart').offsetTop-80,behavior:'smooth'})});}
table();chart(syms.includes('ANT')?'ANT':syms[0]);
</script></body></html>"""


def build_report(data, path):
    js = json.dumps(data, default=str).replace("</", "<\\/").replace("NaN", "null")
    with open(path, "w") as fh:
        fh.write(HTML.replace("__DATA__", js).replace("__DATE__", data["date"]))
