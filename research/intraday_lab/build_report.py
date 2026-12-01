#!/usr/bin/env python3
"""Builds results/report.html from results/report_data.json."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "results", "report_data.json")))

HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Opening-Move Strategies Test</title><script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
/* VOICE: trading desk research note — blunt, numbers first
   IDEA: a strategy tear sheet; PICTURE: gross vs net equity curves
   COLOUR: deep ink ground, light-blue accent, green/red only for P&L; TYPE: Inter; LAYOUT: finding, curves, table, diagnostics */
:root{--bg:#0b0f14;--panel:#121821;--line:#1f2a36;--tx:#e6edf3;--mut:#8b98a8;--up:#3ddc97;--dn:#ff5d6c;--acc:#5cc8ff}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.55 Inter,-apple-system,Segoe UI,sans-serif;overflow-x:clip}
.band{padding:clamp(20px,3vw,40px) max(4vw,16px)}h1{font-size:clamp(26px,3.4vw,40px);line-height:1.1;margin:0 0 10px;text-wrap:balance}
h2{font-size:17px;margin:0 0 8px}.mut{color:var(--mut)}.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;margin-top:16px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-top:18px}.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px}
.kpi b{display:block;font-size:26px}.grid2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}@media(max-width:900px){.grid2{grid-template-columns:1fr}}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#16202b;color:var(--mut);position:sticky;top:0}td:first-child,th:first-child{text-align:left}.scroll{overflow-x:auto;max-height:620px}
.pos{color:var(--up)}.neg{color:var(--dn)}select{background:#0f151d;color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:8px;font-size:15px;min-height:40px;max-width:100%}
ul{margin:6px 0;padding-left:20px}li{margin:4px 0}.fig{min-height:380px}
</style></head><body>
<div class="band">
<h1>Following the opening move doesn't pay on S&amp;P 500 stocks in play — not even before costs</h1>
<div class="mut" id="meta"></div>
<div class="kpis" id="kpis"></div>
<div class="card"><h2>Cumulative R — gross (dashed) vs net of spread + 2 bps</h2>
 <select id="pick"></select><div id="eq" class="fig"></div></div>
<div class="grid2">
 <div class="card"><h2>Where the money goes (average per trade, in R)</h2><div id="cost" class="fig"></div></div>
 <div class="card"><h2>More "in play" = worse for momentum (gross R by opening RVOL quartile)</h2><div id="diag" class="fig"></div></div>
</div>
<div class="card"><h2>Every variant</h2><div class="mut">R = result ÷ risk (entry to stop). Net = after half the NBBO spread each side + 2 bps. "0 bps" / "5 bps" = same trades with a different extra cost per side. Sorted by net R.</div>
<div class="scroll" id="tbl"></div></div>
<div class="card"><h2>How it was tested</h2><ul>
<li>Universe: each morning, the 30 S&amp;P 500 stocks with the highest opening-5-minute relative volume (vs their last 14 sessions), price &gt; $5, ATR &gt; $0.50, RVOL ≥ 1 — the "Stocks in Play" definition from Zarattini, Barbon &amp; Aziz (2024).</li>
<li>Data: Alpaca SIP 1-minute bars and every trade matched to the NBBO quote (buy above mid, sell below, auctions excluded, midpoint prints neutral) → CVD per minute; WVAD from bars.</li>
<li>No look-ahead: signals on completed bars, fills on the next bar; stop checked before target inside a bar. The engine returned ≈0 gross on a pure random-walk test.</li>
<li>Entry-bar ambiguity: with a 10%-ATR stop, 46% of ORB trades have the stop inside the entry minute. "Strict" counts a touch as stopped; "lenient" only if the bar closes beyond the stop. The truth sits between the two rows.</li>
<li>Caveats: one year (Dec 2025–Nov 2026); today's S&amp;P 500 members used for the whole year; Trading 212 CFD spreads may be wider than the exchange spread used here, which would make results worse, not better.</li>
</ul></div>
</div>
<script>{
const D=__DATA__;const C={up:'#3ddc97',dn:'#ff5d6c',acc:'#5cc8ff',grid:'#1f2a36',tx:'#e6edf3',mut:'#8b98a8'};
const L=o=>Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{color:C.tx,size:12},margin:{l:50,r:10,t:10,b:40},xaxis:{gridcolor:C.grid},yaxis:{gridcolor:C.grid,zerolinecolor:'#3a4756'},showlegend:true,legend:{orientation:'h',y:1.1}},o);
const esc=v=>String(v??'–').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f=(v,d=2)=>v==null?'–':(+v).toFixed(d);const sg=v=>v>0?'pos':v<0?'neg':'';
const S=D.summary;const M=D.meta;
document.getElementById('meta').textContent=`${M.sessions} sessions (${M.start} → ${M.end}) · ${M.stock_days.toLocaleString()} stock-days of S&P 500 Stocks in Play · 1-minute bars + NBBO-matched order flow`;
const best=[...S].sort((a,b)=>b.avg_R-a.avg_R)[0];const bestG=[...S].sort((a,b)=>b.avg_R_gross-a.avg_R_gross)[0];
const by=n=>S.find(s=>s.variant.startsWith(n))||{};
const K=[[`${S.filter(s=>s.avg_R>0).length} / ${S.length}`,'variants profitable after costs','every one lost money in every month'],
 [f(bestG.avg_R_gross)+'R','best edge before costs',bestG.variant.trim()],
 [f(by('B  drive+pullback').avg_R_gross)+'R','your pullback ride, before costs',`${f(by('B  drive+pullback').avg_cost_R)}R of costs per trade on top`],
 [f(by('C  scalps: TP 1R + CVD turning').avg_R_gross,3)+'R','scalping every pullback, before costs',`~${f(by('C  scalps: TP 1R + CVD turning').per_day,0)} trades a day, costs ${f(by('C  scalps: TP 1R + CVD turning').avg_cost_R)}R each`]];
document.getElementById('kpis').innerHTML=K.map(k=>`<div class="kpi"><b>${esc(k[0])}</b>${esc(k[1])}<div class="mut">${esc(k[2])}</div></div>`).join('');
const pick=document.getElementById('pick');pick.innerHTML=Object.keys(D.eq).map(k=>`<option>${esc(k)}</option>`).join('');
function eq(){const e=D.eq[pick.value];Plotly.react('eq',[{x:e.d,y:e.gross,name:'gross',line:{color:C.acc,dash:'dash'}},{x:e.d,y:e.net,name:'net',line:{color:C.dn}}],
 L({yaxis:{title:{text:'cumulative R'},gridcolor:C.grid,zerolinecolor:'#3a4756'}}),{responsive:true,displaylogo:false});}
pick.onchange=eq;pick.value=Object.keys(D.eq)[4];eq();
const cv=Object.keys(D.eq).map(k=>S.find(s=>s.variant===k)).filter(Boolean);
Plotly.newPlot('cost',[{type:'bar',orientation:'h',y:cv.map(s=>s.variant.slice(0,34)),x:cv.map(s=>s.avg_R_gross),name:'gross edge',marker:{color:C.acc}},
 {type:'bar',orientation:'h',y:cv.map(s=>s.variant.slice(0,34)),x:cv.map(s=>-s.avg_cost_R),name:'costs',marker:{color:C.dn}}],
 L({barmode:'relative',margin:{l:230,r:10,t:10,b:40},xaxis:{title:{text:'R per trade'},gridcolor:C.grid,zerolinecolor:'#e6edf3'}}),{responsive:true,displaylogo:false});
const dg=D.diag;Plotly.newPlot('diag',Object.entries(dg).map(([k,v],i)=>({type:'bar',name:k.slice(0,30),x:Object.keys(v),y:Object.values(v),marker:{color:[C.acc,'#ffd166','#a78bfa'][i]}})),
 L({barmode:'group',yaxis:{title:{text:'gross R per trade'},gridcolor:C.grid,zerolinecolor:'#e6edf3'}}),{responsive:true,displaylogo:false});
const cols=[['variant','Variant'],['trades','Trades'],['per_day','/day'],['win%','Win %'],['avg_R_gross','Gross R'],['avg_cost_R','Cost R'],['avg_R','Net R'],['avg_R_extra0bps','Net @0bps'],['avg_R_extra5bps','Net @5bps'],['total_R','Total R'],['PF','PF'],['months_positive','Months +'],['t_stat','t']];
document.getElementById('tbl').innerHTML='<table><tr>'+cols.map(c=>`<th>${c[1]}</th>`).join('')+'</tr>'+[...S].sort((a,b)=>b.avg_R-a.avg_R).map(r=>'<tr>'+cols.map(([k])=>{const v=r[k];
 if(k==='variant'||k==='months_positive')return `<td>${esc(v)}</td>`;const d=/R|t$/.test(k)&&k!=='trades'?3:k==='PF'||k==='per_day'?2:1;
 return `<td class="${/R/.test(k)?sg(v):''}">${k==='trades'?esc(v):f(v,d)}</td>`}).join('')+'</tr>').join('')+'</table>';
}</script></body></html>"""

js = json.dumps(D).replace("</", "<\\/")
open(os.path.join(HERE, "results", "report.html"), "w").write(HTML.replace("__DATA__", js))
print("ok")
