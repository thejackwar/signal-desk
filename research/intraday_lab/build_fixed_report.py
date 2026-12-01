#!/usr/bin/env python3
"""results_fixed/report.html — the +$50 / -$100 test."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "results_fixed", "report_data.json")))
HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>+$50 / −$100 Test</title><script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
/* VOICE: trading desk note, blunt. IDEA: scoreboard vs the coin-flip line. PICTURE: win-rate bars vs the 66.7% break-even line.
   COLOUR: deep ink, light-blue accent, green/red only for money. TYPE: Inter. LAYOUT: finding, scoreboard chart, spread curve, table */
:root{--bg:#0b0f14;--panel:#121821;--line:#1f2a36;--tx:#e6edf3;--mut:#8b98a8;--up:#3ddc97;--dn:#ff5d6c;--acc:#5cc8ff}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.55 Inter,-apple-system,Segoe UI,sans-serif;overflow-x:clip}
.band{padding:clamp(20px,3vw,40px) max(4vw,16px)}h1{font-size:clamp(26px,3.4vw,40px);line-height:1.1;margin:0 0 10px;text-wrap:balance}h2{font-size:17px;margin:0 0 8px}
.mut{color:var(--mut)}.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;margin-top:16px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:18px}.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px}.kpi b{display:block;font-size:26px}
.grid2{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:16px}@media(max-width:900px){.grid2{grid-template-columns:1fr}}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#16202b;color:var(--mut);position:sticky;top:0}td:first-child,th:first-child{text-align:left}.scroll{overflow-x:auto;max-height:640px}
.pos{color:var(--up)}.neg{color:var(--dn)}ul{margin:6px 0;padding-left:20px}li{margin:4px 0}
</style></head><body><div class="band">
<h1>With +$50 wins and −$100 losses, the spread at the open is what decides the result</h1>
<div class="mut">$2,000 account × 5 leverage = $10,000 per trade · win = +$50 reached first, loss = −$100 reached first · 249 sessions of S&amp;P 500 Stocks in Play (Dec 2025 – Nov 2026) · NBBO spread paid on entry and exit</div>
<div class="kpis" id="kpis"></div>
<div class="grid2">
<div class="card"><h2>Win rate vs the line you need to beat</h2><div class="mut">Dashed line: 66.7% — with +$50/−$100 that's break-even, and it's also what pure chance gives. Grey bars: same trades if the spread were zero.</div><div id="bars" style="height:620px"></div></div>
<div class="card"><h2>Median spread when you enter (basis points)</h2><div class="mut">20 bps on $10,000 = you start every trade $20 down — 40% of the way to your +$50 already gone.</div><div id="sp" style="height:300px"></div>
<h2 style="margin-top:14px">Your "hold if promising" rule</h2><div id="hold" class="mut"></div></div>
</div>
<div class="card"><h2>Every strategy</h2><div class="mut">Account $ = one position at a time over the year, signals taken in time order (others skipped). "Held" = $ result when promising winners are held to the next level.</div><div class="scroll" id="tbl"></div></div>
<div class="card"><h2>How to read this</h2><ul>
<li>A 2-to-1 stop vs target always gives a high win rate: on random prices these exact rules win ~66% of the time and make $0. So a 60%+ win rate here is not a sign of skill — only beating 66.7% after costs is.</li>
<li>Without any spread, every entry lands at 63–67%: the entries pick direction no better than chance. The 5-minute ORB on the top-10 stocks in play is the closest to an edge (+$3/trade, +$8 with the hold rule) — but only before the spread.</li>
<li>With the real spread, wins fall to 48–55%, because in the first 15 minutes a quarter to a third of your +$50 is paid away on entry.</li>
<li>Path inside each 1-minute bar is unknown: if +$50 and −$100 are in the same minute it's counted as a loss; for breakout entries the entry minute is judged by its close.</li>
</ul></div></div>
<script>{
const D=__DATA__;const C={up:'#3ddc97',dn:'#ff5d6c',acc:'#5cc8ff',grid:'#1f2a36',tx:'#e6edf3',mut:'#8b98a8'};
const L=o=>Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{color:C.tx,size:12},margin:{l:50,r:10,t:10,b:40},xaxis:{gridcolor:C.grid},yaxis:{gridcolor:C.grid},showlegend:true,legend:{orientation:'h',y:1.06}},o);
const esc=v=>String(v??'–').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f=(v,d=1)=>v==null?'–':(+v).toFixed(d);const sg=v=>v>0?'pos':v<0?'neg':'';const money=v=>(v<0?'−$':'+$')+Math.abs(Math.round(v)).toLocaleString();
const R=D.rows;const best=[...R].sort((a,b)=>b.win-a.win)[0];const bestAcct=[...R].sort((a,b)=>b.accth-a.accth)[0];const b0=[...R].sort((a,b)=>b.usdh0-a.usdh0)[0];
const K=[[f(best.win)+'%','best win rate with real spreads',best.v.trim()+' — need 66.7%'],
 [money(bestAcct.accth),'best year, one trade at a time',bestAcct.v.trim()+' (with hold rule)'],
 [f(Math.min(...R.map(r=>r.win0)))+'–'+f(Math.max(...R.map(r=>r.win0)))+'%','win rate if the spread were zero','chance alone gives ~66%'],
 [(b0.usdh0>=0?'+':'')+'$'+f(b0.usdh0,2),'best $ per trade with zero spread',b0.v.trim()+' + hold rule']];
document.getElementById('kpis').innerHTML=K.map(k=>`<div class="kpi"><b>${esc(k[0])}</b>${esc(k[1])}<div class="mut">${esc(k[2])}</div></div>`).join('');
const rv=[...R].reverse();
Plotly.newPlot('bars',[{type:'bar',orientation:'h',y:rv.map(r=>r.v.trim()),x:rv.map(r=>r.win0),name:'no spread',marker:{color:'#3a4756'}},
 {type:'bar',orientation:'h',y:rv.map(r=>r.v.trim()),x:rv.map(r=>r.win),name:'real spread',marker:{color:rv.map(r=>r.win>=66.7?C.up:C.acc)}}],
 L({barmode:'group',margin:{l:250,r:10,t:10,b:40},xaxis:{range:[40,72],title:{text:'% of trades reaching +$50 first'},gridcolor:C.grid},
 shapes:[{type:'line',x0:66.7,x1:66.7,yref:'paper',y0:0,y1:1,line:{color:C.dn,dash:'dash',width:2}}]}),{responsive:true,displaylogo:false});
const S=D.spread_by_time;Plotly.newPlot('sp',[{type:'bar',x:Object.keys(S),y:Object.values(S),marker:{color:C.acc},text:Object.values(S).map(v=>v+' bps'),textposition:'outside'}],
 L({showlegend:false,yaxis:{title:{text:'bps'},gridcolor:C.grid}}),{responsive:true,displaylogo:false});
const gain=R.map(r=>r.usdh-r.usd);const avg=gain.reduce((a,b)=>a+b,0)/gain.length;const held=R.map(r=>r.held).reduce((a,b)=>a+b,0)/R.length;const ha=R.map(r=>r.heldavg).reduce((a,b)=>a+b,0)/R.length;
document.getElementById('hold').textContent=`It looked "promising" on about ${f(held,0)}% of winners. Holding those to the next level averaged $${f(ha,0)} instead of $50, adding about $${f(avg,2)} per trade across every strategy. It helps every time, but it is too small to turn a losing entry into a winning one.`;
const cols=[['v','Strategy'],['n','Trades'],['pd','/day'],['win','Win %'],['loss','Loss %'],['eod','Undecided %'],['win0','Win % no spread'],['sp','Spread bps'],['usd','$ / trade'],['usdh','$ / trade held'],['usdh0','held, no spread'],['acct','Account $/yr'],['accth','held'],['mo','Months +']];
document.getElementById('tbl').innerHTML='<table><tr>'+cols.map(c=>`<th>${c[1]}</th>`).join('')+'</tr>'+R.map(r=>'<tr>'+cols.map(([k])=>{const v=r[k];
 if(k==='v'||k==='mo')return `<td>${esc(v)}</td>`;if(['acct','accth'].includes(k))return `<td class="${sg(v)}">${money(v)}</td>`;
 if(['usd','usdh','usdh0'].includes(k))return `<td class="${sg(v)}">${f(v,2)}</td>`;if(k==='win')return `<td class="${v>=66.7?'pos':''}">${f(v)}</td>`;return `<td>${typeof v==='number'?f(v,k==='n'?0:1):esc(v)}</td>`}).join('')+'</tr>').join('')+'</table>';
}</script></body></html>"""
open(os.path.join(HERE, "results_fixed", "report.html"), "w").write(HTML.replace("__DATA__", json.dumps(D).replace("</", "<\\/")))
print("ok")
