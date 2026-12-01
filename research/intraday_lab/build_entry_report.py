#!/usr/bin/env python3
"""results_entry/report.html — first-2-hours entry lab."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "results_entry", "report_data.json")))
NAMES = {"f_bar_range_pct": "How big the last 1-min candles are (%)", "f_spread_bps": "Spread at entry (bps)", "f_minute": "Minutes after the open",
 "f_atr_pct": "Daily ATR as % of price", "f_target_in_atr": "+$50 target as share of ATR", "f_vol_accel": "Volume now vs day so far",
 "f_mom3": "Last 3 candles in my direction", "f_gap_pct": "Gap in my direction (%)", "f_ret5_pct": "Last 5-min move in my direction (%)",
 "f_rank": "Stocks-in-play rank", "f_room_ahead_pct": "Room to next level ahead (%)", "f_rs_open": "Strength vs SPY since open",
 "f_cvd5": "CVD last 5 min in my direction", "f_cvd15": "CVD last 15 min in my direction", "f_cvd_day": "CVD since open in my direction",
 "f_wvad5": "WVAD last 5 min in my direction", "f_vwap_dist_atr": "Distance from VWAP in my direction (ATR)", "f_ret_open_pct": "Move since open in my direction (%)",
 "f_range_loc": "Where in the day's range (1 = at the extreme in my direction)", "f_range_used_atr": "Day's range used so far (ATR)",
 "f_room_behind_pct": "Distance to level behind (%)", "f_spy_ret5": "SPY last 5 min in my direction", "f_spy_open": "SPY since open in my direction"}
for f in D["features"]: f["name"] = NAMES.get(f["feature"], f["feature"])
HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Entry Lab — First 2 Hours</title><script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
/* VOICE: blunt desk note. IDEA: a lab notebook of entries. PICTURE: AUC bars — direction signals sit on the 0.5 line.
   COLOUR: deep ink, light-blue accent, green/red only for money. TYPE: Inter. LAYOUT: finding, signals chart, buckets, strategies, filter test */
:root{--bg:#0b0f14;--panel:#121821;--line:#1f2a36;--tx:#e6edf3;--mut:#8b98a8;--up:#3ddc97;--dn:#ff5d6c;--acc:#5cc8ff}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.55 Inter,-apple-system,Segoe UI,sans-serif;overflow-x:clip}
.band{padding:clamp(20px,3vw,40px) max(4vw,16px)}h1{font-size:clamp(26px,3.4vw,40px);line-height:1.1;margin:0 0 10px;text-wrap:balance}h2{font-size:17px;margin:0 0 8px}
.mut{color:var(--mut)}.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;margin-top:16px}
.grid2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}@media(max-width:900px){.grid2{grid-template-columns:1fr}}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{background:#16202b;color:var(--mut);position:sticky;top:0}td:first-child,th:first-child{text-align:left}.scroll{overflow-x:auto;max-height:620px}
.pos{color:var(--up)}.neg{color:var(--dn)}select{background:#0f151d;color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:8px;font-size:15px;min-height:40px;max-width:100%}
ul{margin:6px 0;padding-left:20px}li{margin:4px 0}
</style></head><body><div class="band">
<h1>In the first 2 hours, nothing we measure at entry predicts the direction — only the cost and the volatility</h1>
<div class="mut">09:30–11:30 ET only, flat at 11:30 · +$50 win / −$100 loss on $10,000 (your $2,000 × 5) · 249 sessions of S&amp;P 500 Stocks in Play · spread paid unless "LIMIT"</div>
<div class="grid2">
<div class="card"><h2>Which entry conditions separate winners from losers?</h2><div class="mut">AUC: 0.5 = no information, further from 0.5 = more useful. Every direction signal (CVD, WVAD, candles, VWAP, SPY) sits within 0.03 of 0.5.</div><div id="auc" style="height:620px"></div></div>
<div class="card"><h2>Win rate by bucket <select id="fsel"></select></h2><div id="bk" style="height:300px"></div>
<h2 style="margin-top:12px">A filter trained only on past months</h2><div class="mut">Gradient-boosted model on all the entry conditions, retrained each month on earlier months only, tested on the next one.</div><div id="wf"></div></div>
</div>
<div class="card"><h2>Every entry in the 2-hour window</h2><div class="scroll" id="tbl"></div></div>
<div class="card"><h2>What this tells us</h2><ul>
<li>Limiting to the first 2 hours didn't change anything: still 0 of 24 variants profitable, every month negative.</li>
<li>Limit orders (joining the bid/ask instead of paying the spread) are the single biggest improvement: about +$8–10 per trade, from ~−$18 to ~−$9.</li>
<li>The things that matter are mechanical: tight spread (≤7 bps: 49% wins vs 33% when the spread is &gt;34 bps) and enough movement (tiny candles hit neither side and get closed at 11:30).</li>
<li>Even the best past-trained filter reaches ~63% wins — still under the 66.7% you need — and lost money in 7 of 9 months.</li>
<li>Small subsets (e.g. 15-min ORB only when the spread is ≤5 bps: +$4.7 per trade, 9/12 months) look positive but were found after looking at this data; they need a test on another year before they count.</li>
</ul></div></div>
<script>{
const D=__DATA__;const C={up:'#3ddc97',dn:'#ff5d6c',acc:'#5cc8ff',grid:'#1f2a36',tx:'#e6edf3',mut:'#8b98a8'};
const L=o=>Object.assign({paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{color:C.tx,size:12},margin:{l:50,r:10,t:10,b:40},xaxis:{gridcolor:C.grid},yaxis:{gridcolor:C.grid},showlegend:false},o);
const esc=v=>String(v??'–').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f=(v,d=1)=>v==null?'–':(+v).toFixed(d);const sg=v=>v>0?'pos':v<0?'neg':'';
const F=[...D.features].reverse();
Plotly.newPlot('auc',[{type:'bar',orientation:'h',y:F.map(x=>x.name),x:F.map(x=>x.auc-0.5),base:0.5,marker:{color:F.map(x=>Math.abs(x.auc-0.5)>=0.04?C.acc:'#3a4756')},hovertemplate:'AUC %{x:.3f}<extra></extra>'}],
 L({margin:{l:330,r:10,t:10,b:40},xaxis:{range:[0.38,0.62],gridcolor:C.grid}}),{responsive:true,displaylogo:false});
const sel=document.getElementById('fsel');sel.innerHTML=D.features.map((x,i)=>`<option value="${i}">${esc(x.name)}</option>`).join('');
function bk(){const x=D.features[+sel.value||0];Plotly.react('bk',[{type:'bar',x:x.buckets.map(b=>b.b),y:x.buckets.map(b=>b.win),marker:{color:C.acc},text:x.buckets.map(b=>b.win+'%'),textposition:'outside',
 customdata:x.buckets.map(b=>[b.n,b.usd]),hovertemplate:'%{x}<br>%{y}% wins<br>n=%{customdata[0]} · $%{customdata[1]}/trade<extra></extra>'}],
 L({yaxis:{range:[0,75],title:{text:'% reaching +$50'},gridcolor:C.grid},shapes:[{type:'line',xref:'paper',x0:0,x1:1,y0:66.7,y1:66.7,line:{color:C.dn,dash:'dash'}}]}),{responsive:true,displaylogo:false});}
sel.onchange=bk;bk();
const order=['all','top 50%','top 20%','top 10%','top 5%'];const W=order.map(k=>D.wf.find(r=>r.top===k)).filter(Boolean);
document.getElementById('wf').innerHTML='<table><tr><th>Entries taken</th><th>Trades</th><th>Win %</th><th>$ / trade</th><th>held</th><th>Months +</th></tr>'+W.map(r=>`<tr><td>${esc(r.top)}</td><td>${f(r.n,0)}</td><td>${f(r.win)}</td><td class="${sg(r.usd)}">${f(r.usd,2)}</td><td class="${sg(r.usd_hold)}">${f(r.usd_hold,2)}</td><td>${f(r.months_pos,0)}/${f(r.months,0)}</td></tr>`).join('')+'</table>';
const cols=[['variant','Entry'],['trades','Trades'],['per_day','/day'],['win%','Win %'],['loss%','Loss %'],['eod%','Open at 11:30 %'],['avg_entry_spread_bps','Spread bps'],['avg_usd','$ / trade'],['avg_usd_hold','held'],['acct_total_usd_hold','Account $/yr'],['months_positive','Months +']];
const S=[...D.summary].sort((a,b)=>b.avg_usd_hold-a.avg_usd_hold);
document.getElementById('tbl').innerHTML='<table><tr>'+cols.map(c=>`<th>${c[1]}</th>`).join('')+'</tr>'+S.map(r=>'<tr>'+cols.map(([k])=>{const v=r[k];
 if(k==='variant'||k==='months_positive')return `<td>${esc(String(v).trim())}</td>`;if(k==='acct_total_usd_hold')return `<td class="${sg(v)}">${v<0?'−$':'+$'}${Math.abs(Math.round(v)).toLocaleString()}</td>`;
 return `<td class="${/usd/.test(k)?sg(v):''}">${f(v,/usd/.test(k)?2:k==='trades'?0:1)}</td>`}).join('')+'</tr>').join('')+'</table>';
}</script></body></html>"""
open(os.path.join(HERE, "results_entry", "report.html"), "w").write(HTML.replace("__DATA__", json.dumps(D).replace("</", "<\\/")))
print("ok")
