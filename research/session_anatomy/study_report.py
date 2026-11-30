"""HTML report for aggregate.py (dark, Plotly via CDN)."""
import json

HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trend-Day Study</title><script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
:root{--bg:#0b0f14;--panel:#121821;--line:#1f2a36;--tx:#e6edf3;--mut:#8b98a8;--up:#3ddc97;--dn:#ff5d6c;--acc:#5cc8ff}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.5 -apple-system,Segoe UI,Inter,sans-serif}
header{padding:20px 22px 6px}h1{font-size:24px;margin:0 0 4px}h2{font-size:15px;margin:0 0 10px;color:var(--acc)}
.mut{color:var(--mut)}.wrap{padding:12px 22px 30px;display:grid;gap:16px}.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}.kpi{background:#0f151d;border:1px solid var(--line);border-radius:8px;padding:10px}
.kpi b{display:block;font-size:22px}.grid2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}@media(max-width:900px){.grid2{grid-template-columns:1fr}}
table{border-collapse:collapse;width:100%;font-size:12px}th,td{padding:5px 7px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#16202b;color:var(--mut);position:sticky;top:0}td:first-child,th:first-child{text-align:left}.tbl{max-height:460px;overflow:auto}
.pos{color:var(--up)}.neg{color:var(--dn)}button{background:#0f151d;color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:6px 12px;cursor:pointer;min-height:34px}
select{background:#0f151d;color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:4px 8px;font-size:12px}button.on{border-color:var(--acc);color:var(--acc)}td.wrap{white-space:normal;text-align:left}
</style></head><body>
<header><h1 id="title"></h1><div class="mut" id="sub"></div></header>
<div class="wrap">
<div class="kpis" id="kpis"></div>
<div class="card"><h2>Checkpoint <button data-k="30" class="on">10:00 ET</button> <button data-k="60">10:30 ET</button></h2>
 <div class="grid2"><div><div class="mut">Which early traits separate trend days (AUC: 0.5 = useless, 1 = perfect, &lt;0.5 = inverse)</div><div id="auc" style="height:520px"></div></div>
 <div><div class="mut">On trend days, how often did the final direction match…</div><div id="dir" style="height:260px"></div>
 <div class="mut" style="margin-top:10px">Scanner, out-of-sample (each day scored with rules learned on the other days): top-5 picks</div><div id="hit" style="height:240px"></div></div></div></div>
<div class="card"><h2>Scanner picks per day (out-of-sample)</h2><div class="tbl" id="bt"></div></div>
<div class="grid2"><div class="card"><h2>Does the edge hold month by month? (AUC of the top traits, 0.5 = no edge)</h2><div id="stab" style="height:380px"></div></div>
<div class="card"><h2>Scanner by month (top-5 picks vs random)</h2><div id="mon" style="height:380px"></div></div></div>
<div class="grid2"><div class="card"><h2>Trend-day rate by bucket <select id="lsel"></select></h2><div id="lift" style="height:340px"></div></div>
<div class="card"><h2>RVOL first 30m × range/ATR first 30m → % trend days</h2><div id="grid" style="height:340px"></div></div></div>
<div class="grid2"><div class="card"><h2>Whole-day anatomy: trend up vs trend down vs the rest (medians)</h2><div class="tbl" id="whole"></div></div>
<div class="card"><h2>Days</h2><div class="tbl" id="days"></div></div></div>
<div class="grid2"><div class="card"><h2>Every trend day and what it looked like at 10:00</h2><div class="tbl" id="tl"></div></div>
<div class="card"><h2>Who trends most often (% of sessions)</h2><div id="prop" style="height:420px"></div></div></div>
</div>
<script>{
const D=__DATA__;const C={up:'#3ddc97',dn:'#ff5d6c',acc:'#5cc8ff',grid:'#1f2a36',tx:'#e6edf3',mut:'#8b98a8'};
const L=o=>Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{color:C.tx,size:11},margin:{l:40,r:10,t:6,b:30},xaxis:{gridcolor:C.grid},yaxis:{gridcolor:C.grid},showlegend:false},o);
const esc=v=>String(v??'–').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f=(v,d=2)=>v==null||v!==v?'–':(+v).toFixed(d);const sg=v=>v==null?'':v>0?'pos':v<0?'neg':'';
document.getElementById('title').textContent=`Trend-day study — ${D.n_days} sessions, ${D.n_stock_days} stock-days`;
document.getElementById('sub').textContent=`${D.dates[0]} → ${D.dates[D.dates.length-1]} · trend day = |Trend Day Score| ≥ ${D.thresh} · top-50 S&P 500 + ANT + SPCX · CVD from every trade matched to the NBBO`;
const B=D.cvd_bias;
const K=[[D.n_trend,'trend days found',`${f(D.n_trend/D.n_stock_days*100,1)}% of stock-days`],
 [f(D.scanner_30.mean_hit_rate,0)+'%','scanner hit rate @10:00',`vs ${f(D.scanner_30.mean_base_rate,0)}% picking at random`],
 [f(D.scanner_60.mean_hit_rate,0)+'%','scanner hit rate @10:30',`vs ${f(D.scanner_60.mean_base_rate,0)}% at random`],
 [f(D.scanner_30.mean_pick_ret_with_move)+'%','picks: rest of day, with the 10:00 move',`all stocks: ${f(D.scanner_30.mean_all_ret_with_move)}%`],
 [f(B.quote_median_pct,1)+'%','median CVD (quote rule)',`tick rule was ${f(B.tick_median_pct,1)}% · ${f(B.tick_share_negative,0)}% negative`]];
document.getElementById('kpis').innerHTML=K.map(k=>`<div class="kpi"><b>${esc(k[0])}</b>${esc(k[1])}<div class="mut">${esc(k[2])}</div></div>`).join('');
function draw(k){const E=D.early[k].slice(0,16).reverse();
 Plotly.react('auc',[{type:'bar',orientation:'h',y:E.map(e=>e.feature),x:E.map(e=>e.auc-0.5),base:0.5,marker:{color:E.map(e=>e.auc>=0.5?C.up:C.dn)},
  customdata:E.map(e=>[e.trend_median,e.other_median]),hovertemplate:'AUC %{x:.2f}<br>trend median %{customdata[0]:.2f} vs others %{customdata[1]:.2f}<extra></extra>'}],
  L({margin:{l:230,r:10,t:6,b:30},xaxis:{range:[0.3,0.9],gridcolor:C.grid}}),{responsive:true,displaylogo:false});
 const R=D['direction_'+k];Plotly.react('dir',[{type:'bar',orientation:'h',y:Object.keys(R),x:Object.values(R),marker:{color:C.acc},text:Object.values(R).map(v=>v.toFixed(0)+'%'),textposition:'auto'}],
  L({margin:{l:170,r:10,t:6,b:30},xaxis:{range:[0,100],gridcolor:C.grid}}),{responsive:true,displaylogo:false});
 const S=D['scanner_'+k].by_day;Plotly.react('hit',[{type:'bar',x:S.map(s=>s.date.slice(5)),y:S.map(s=>s.hit_rate),name:'picks',marker:{color:C.up}},{type:'scatter',mode:'lines+markers',x:S.map(s=>s.date.slice(5)),y:S.map(s=>s.base_rate),name:'random',line:{color:C.mut}}],
  L({showlegend:true,legend:{orientation:'h',y:1.15},yaxis:{title:{text:'% trend days'},gridcolor:C.grid}}),{responsive:true,displaylogo:false});
 document.getElementById('bt').innerHTML='<table><tr><th>Date</th><th>Picks (top-5 score)</th><th>Hit %</th><th>Random %</th><th>Picks rest-of-day %</th><th>All %</th><th>Actual trend days</th></tr>'+
  S.map(s=>`<tr><td>${esc(s.date)}</td><td class="wrap">${esc(s.picks)}</td><td>${f(s.hit_rate,0)}</td><td>${f(s.base_rate,0)}</td><td class="${sg(s.pick_ret_with_move)}">${f(s.pick_ret_with_move)}</td><td class="${sg(s.all_ret_with_move)}">${f(s.all_ret_with_move)}</td><td class="wrap">${esc(s.trend_days)}</td></tr>`).join('')+'</table>';}
document.querySelectorAll('button[data-k]').forEach(b=>b.onclick=()=>{document.querySelectorAll('button[data-k]').forEach(x=>x.classList.toggle('on',x===b));draw(b.dataset.k)});draw('30');
const ST=D.stability||{};function drawStab(k){const t=ST[k]||{};Plotly.react('stab',Object.entries(t).map(([n,m])=>({x:Object.keys(m),y:Object.values(m),name:n,mode:'lines+markers'})),
 L({showlegend:true,legend:{orientation:'h',y:-0.25,font:{size:10}},margin:{l:40,r:10,t:6,b:90},yaxis:{range:[0.3,0.9],gridcolor:C.grid},shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:.5,y1:.5,line:{color:C.mut,dash:'dot'}}]}),{responsive:true,displaylogo:false});
 const M=(D['scanner_'+k]||{}).by_month||[];Plotly.react('mon',[{type:'bar',x:M.map(m=>m.month),y:M.map(m=>m.hit_rate),name:'picks',marker:{color:C.up}},{type:'scatter',mode:'lines+markers',x:M.map(m=>m.month),y:M.map(m=>m.base_rate),name:'random',line:{color:C.mut}}],
 L({showlegend:true,legend:{orientation:'h',y:1.12},yaxis:{title:{text:'% trend days'},gridcolor:C.grid}}),{responsive:true,displaylogo:false});}
drawStab('30');document.querySelectorAll('button[data-k]').forEach(b=>b.addEventListener('click',()=>drawStab(b.dataset.k)));
const LF=D.lift||{};const ls=document.getElementById('lsel');ls.innerHTML=Object.keys(LF).map(k=>`<option>${esc(k)}</option>`).join('');
function drawLift(){const r=LF[ls.value]||[];Plotly.react('lift',[{type:'bar',x:r.map(b=>b.bucket),y:r.map(b=>b.trend_rate),marker:{color:C.acc},customdata:r.map(b=>[b.n,b.avg_abs_rest_of_day]),
 hovertemplate:'%{x}<br>%{y:.1f}% trend days<br>n=%{customdata[0]} · avg |rest-of-day| %{customdata[1]:.2f}%<extra></extra>'}],
 L({yaxis:{title:{text:'% trend days'},gridcolor:C.grid},xaxis:{tickangle:-30,gridcolor:C.grid},margin:{l:45,r:10,t:6,b:70},shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:(D.grid_rvol30_x_range30||{}).base,y1:(D.grid_rvol30_x_range30||{}).base,line:{color:C.mut,dash:'dot'}}]}),{responsive:true,displaylogo:false});}
ls.onchange=drawLift;drawLift();
const G=D.grid_rvol30_x_range30;if(G)Plotly.newPlot('grid',[{type:'heatmap',z:G.rate,x:G.cols.map(c=>'range '+c),y:G.rows.map(r=>'RVOL '+r),colorscale:[[0,'#0b0f14'],[1,'#3ddc97']],
 text:G.rate.map((row,i)=>row.map((v,j)=>`${v}%<br>n=${G.n[i][j]}`)),texttemplate:'%{text}',hoverinfo:'skip',showscale:false}],L({margin:{l:80,r:10,t:6,b:40}}),{responsive:true,displaylogo:false});
document.getElementById('whole').innerHTML='<table><tr><th>Metric</th><th>Trend up</th><th>Trend down</th><th>Other days</th></tr>'+D.whole_day.map(r=>`<tr><td>${esc(r.metric)}</td><td>${f(r.trend_up_median)}</td><td>${f(r.trend_down_median)}</td><td>${f(r.other_median)}</td></tr>`).join('')+'</table>';
document.getElementById('days').innerHTML='<table><tr><th>Date</th><th>SPY o→c %</th><th>SPY trend</th><th>SPY shape</th><th>↑</th><th>↓</th><th>Trend names</th></tr>'+D.days.map(r=>`<tr><td>${esc(r.date)}</td><td class="${sg(r.spy_o2c)}">${f(r.spy_o2c)}</td><td>${f(r.spy_tds,0)}</td><td>${esc(r.spy_shape)}</td><td>${r.n_trend_up}</td><td>${r.n_trend_down}</td><td class="wrap">${esc(r.trend_names)}</td></tr>`).join('')+'</table>';
const tc=[['date','Date'],['ticker','Ticker'],['trend_day_score','Trend'],['open_to_close_pct','O→C %'],['gap_pct','Gap %'],['pm_change_pct','PM %'],['pm_rvol','PM RVOL'],['rvol30','RVOL 30m'],['r30','30m %'],['vwapx30','VWAP x'],['above30','%>VWAP'],['dvwap30','VWAP dist ATR'],['cvd30','CVD 30m %'],['rs30','RS 30m'],['after30','After 10:00 %'],['shape','Shape']];
document.getElementById('tl').innerHTML='<table><tr>'+tc.map(c=>`<th>${c[1]}</th>`).join('')+'</tr>'+D.trend_list.map(r=>'<tr>'+tc.map(([k])=>typeof r[k]==='number'?`<td class="${/pct|score|r30|after|cvd|rs|dvwap/.test(k)?sg(r[k]):''}">${f(r[k])}</td>`:`<td>${esc(r[k])}</td>`).join('')+'</tr>').join('')+'</table>';
const P=D.ticker_propensity;Plotly.newPlot('prop',[{type:'bar',x:Object.keys(P),y:Object.values(P),marker:{color:C.acc}}],L({yaxis:{title:{text:'% of sessions'},gridcolor:C.grid}}),{responsive:true,displaylogo:false});
}</script></body></html>"""


def build(data, path):
    js = json.dumps(data, default=str).replace("</", "<\\/").replace("NaN", "null")
    with open(path, "w") as fh:
        fh.write(HTML.replace("__DATA__", js))
