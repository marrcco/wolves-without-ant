#!/usr/bin/env python3
"""Step 4: build a self-contained interactive HTML page from results/windows.json
(and results/pageviews.csv if present).

Usage: python build_page.py --results results --out results/index.html
"""
import argparse, csv, json, os

TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wolves Without Ant</title>
<style>
:root{--bg:#fff;--fg:#1a1a1a;--mut:#6b6b6b;--line:#e3e3e3;--bar:#9aa7b8;--hi:#236192;--card:#f6f7f9}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#14171b;--fg:#ececec;--mut:#9aa0a6;--line:#2c3138;--bar:#4a5666;--hi:#6fb1e6;--card:#1c2026}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:28px;line-height:1.2;margin:0 0 8px}h2{font-size:18px;margin:36px 0 8px}
.sub{color:var(--mut);margin:0 0 24px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:0 0 24px}
.stat{background:var(--card);border-radius:8px;padding:12px 14px}.stat b{display:block;font-size:24px}.stat span{color:var(--mut);font-size:13px}
.ctl{display:flex;flex-wrap:wrap;gap:16px;align-items:center;margin:12px 0;font-size:14px}
.ctl select,.ctl input{font:inherit}
svg text{fill:var(--fg);font:12px system-ui,sans-serif}svg .m{fill:var(--mut)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:6px 8px;text-align:right;border-bottom:1px solid var(--line)}
th:nth-child(-n+4),td:nth-child(-n+4){text-align:left}th{cursor:pointer;color:var(--mut);font-weight:600;white-space:nowrap}
tr.w td{color:var(--hi);font-weight:700}.tw{overflow-x:auto}
.note{color:var(--mut);font-size:13px}
</style></head><body><main>
<h1 id="title"></h1><p class="sub" id="sub"></p>
<div class="stats" id="stats"></div>
<h2>Best stretches without a team's leading scorer</h2>
<div class="ctl">
<label>Metric <select id="metric"><option value="win_pct">Win %</option><option value="net">Net rating</option></select></label>
<label>Min. games in stretch <input id="mg" type="range" min="10" max="40" value="15"> <b id="mgv">15</b></label>
</div>
<div id="chart"></div>
<p class="note" id="chartnote"></p>
<h2>Full ranking</h2>
<div class="tw"><table id="tbl"></table></div>
<div id="pvwrap"><h2>Attention vs. the record</h2><div id="pv"></div><p class="note">Daily English Wikipedia pageviews. Dashed line = first game without Edwards.</p></div>
<h2>Method</h2>
<p class="note">Leading scorer = highest points per game for the team that season among players with at least 25% of team games (min. 10). A stretch is 10+ consecutive team games the leader missed; traded players only count within their tenure. Net rating = points per 100 possessions scored minus allowed (possessions = FGA + 0.44&middot;FTA &minus; OREB + TOV, averaged across both teams). Edwards is set as Minnesota's 2026-27 leader by override because the season is in progress. Data: NBA Stats API regular-season game logs, 1999-00 through games played <span id="through"></span>. Short stretches swing on a handful of games; raise the minimum to see sturdier samples.</p>
</main>
<script>
const D=__DATA__, PV=__PV__;
const W=D.windows, wi=D.meta.wolves_index, wolves=wi==null?null:W[wi];
const $=id=>document.getElementById(id);
const pct=x=>x.toFixed(3).replace(/^0/,''), sgn=x=>(x>=0?'+':'')+x.toFixed(1);
$('through').textContent=D.meta.latest_date;
function label(w){return w.season+' '+w.team+' ('+w.leader+')'}
function ranked(){
  const mg=+$('mg').value, m=$('metric').value;
  const r=W.filter(w=>w.games>=mg).sort((a,b)=>b[m]-a[m]||b.net-a.net);
  r.forEach((w,i)=>w._r=i+1);return r;
}
function render(){
  const mg=+$('mg').value, m=$('metric').value; $('mgv').textContent=mg;
  const r=ranked(), N=20, top=r.slice(0,N);
  const wr=wolves&&wolves.games>=mg?wolves:null;
  const rows=top.slice(); if(wr&&!top.includes(wr)) rows.push(wr);
  const wid=Math.max(320,Math.min(860,document.body.clientWidth-32)),L=Math.min(250,wid*.42),bh=22,H=rows.length*bh+30;
  const vals=rows.map(w=>w[m]), mx=Math.max(...vals,0), mn=Math.min(...vals,0), sc=(wid-L-110)/(mx-mn||1);
  const x0=L+(0-mn)*sc;
  let s=`<svg width="${wid}" height="${H}" role="img" aria-label="Ranked bar chart">`;
  rows.forEach((w,i)=>{
    const y=i*bh+4, v=w[m], bw=Math.abs(v)*sc, bx=v>=0?x0:x0-bw, hi=w===wolves;
    const gap=(wr&&!top.includes(wr)&&i==rows.length-1)?6:0;
    s+=`<text x="${L-8}" y="${y+gap+14}" text-anchor="end" style="font-weight:${hi?700:400}">${w._r}. ${label(w)}</text>`;
    s+=`<rect x="${bx}" y="${y+gap+2}" width="${bw}" height="${bh-6}" rx="2" fill="${hi?'var(--hi)':'var(--bar)'}"/>`;
    s+=`<text x="${v>=0?bx+bw+6:bx-6}" y="${y+gap+14}" text-anchor="${v>=0?'start':'end'}" class="m">${m=='win_pct'?pct(v):sgn(v)} · ${w.wins}-${w.losses}</text>`;
  });
  $('chart').innerHTML=s+'</svg>';
  $('chartnote').textContent=`${r.length} stretches of ${mg}+ games since 1999-00. `+(wr?`Minnesota's current stretch ranks #${wr._r} by ${m=='win_pct'?'win %':'net rating'}.`:`Minnesota's current stretch (${wolves.games} games) is too short for this filter.`);
  table(r);
}
let sortKey=null,sortDir=-1;
function table(r){
  const cols=[['_r','#'],['season','Season'],['team','Team'],['leader','Leader out'],['games','G'],['win_pct','Win %'],['net','Net'],['ortg','ORtg'],['drtg','DRtg'],['with_win_pct','Win % w/ him']];
  let rows=r.slice(0,50); if(wolves&&r.includes(wolves)&&!rows.includes(wolves)) rows.push(wolves);
  if(sortKey) rows.sort((a,b)=>sortDir*((a[sortKey]>b[sortKey])-(a[sortKey]<b[sortKey])));
  let h='<thead><tr>'+cols.map(c=>`<th data-k="${c[0]}">${c[1]}</th>`).join('')+'</tr></thead><tbody>';
  rows.forEach(w=>{h+=`<tr class="${w===wolves?'w':''}"><td>${w._r}</td><td>${w.season}</td><td>${w.team}</td><td>${w.leader}</td><td>${w.games}</td><td>${pct(w.win_pct)}</td><td>${sgn(w.net)}</td><td>${w.ortg.toFixed(1)}</td><td>${w.drtg.toFixed(1)}</td><td>${w.with_win_pct==null?'–':pct(w.with_win_pct)}</td></tr>`});
  $('tbl').innerHTML=h+'</tbody>';
  $('tbl').querySelectorAll('th').forEach(th=>th.onclick=()=>{const k=th.dataset.k;sortDir=sortKey==k?-sortDir:-1;sortKey=k;table(r)});
}
function header(){
  if(!wolves){$('title').textContent='Best team stretches without their leading scorer';return}
  $('title').textContent=`Minnesota is ${wolves.wins}-${wolves.losses} without ${wolves.leader}. How rare is that?`;
  $('sub').textContent=`Every stretch of 10+ games since 1999-00 in which a team's leading scorer was out, ranked. Through ${D.meta.latest_date}.`;
  const r10=ranked(); const all=W.filter(w=>w.games>=wolves.games);
  const byNet=[...all].sort((a,b)=>b.net-a.net).indexOf(wolves)+1, byWin=[...all].sort((a,b)=>b.win_pct-a.win_pct||b.net-a.net).indexOf(wolves)+1;
  const st=[[`${wolves.wins}-${wolves.losses}`,`record without ${wolves.leader.split(' ').pop()} (${wolves.games} games)`],
    [sgn(wolves.net),'net rating (per 100 poss.)'],[`${wolves.drtg.toFixed(1)}`,'defensive rating'],
    [`#${byNet} of ${all.length}`,`by net rating, ${wolves.games}+ game stretches`],[`#${byWin} of ${all.length}`,'by win %, same group']];
  $('stats').innerHTML=st.map(x=>`<div class="stat"><b>${x[0]}</b><span>${x[1]}</span></div>`).join('');
}
function pageviews(){
  if(!PV||!PV.length){$('pvwrap').style.display='none';return}
  const series=[...new Set(PV.map(r=>r.series))], dates=[...new Set(PV.map(r=>r.date))].sort();
  const w=Math.max(320,Math.min(860,document.body.clientWidth-32)),h=220,p=36;
  const col=['var(--hi)','var(--bar)'];
  let s=`<svg width="${w}" height="${h+24}">`;
  series.forEach((sr,si)=>{
    const d=PV.filter(r=>r.series==sr), mx=Math.max(...d.map(r=>r.views));
    const pts=d.map(r=>`${p+dates.indexOf(r.date)*(w-p-8)/(dates.length-1)},${h-8-(r.views/mx)*(h-30)}`).join(' ');
    s+=`<polyline fill="none" stroke="${col[si%2]}" stroke-width="2" points="${pts}"/><text x="${p+6}" y="${16+si*14}" style="fill:${col[si%2]}">${sr} (peak ${mx.toLocaleString()}, own scale)</text>`;
  });
  if(wolves){const i=dates.indexOf(wolves.start);if(i>=0){const x=p+i*(w-p-8)/(dates.length-1);s+=`<line x1="${x}" x2="${x}" y1="0" y2="${h}" stroke="currentColor" stroke-dasharray="4 4" opacity=".5"/>`}}
  s+=`<text x="${p}" y="${h+16}" class="m">${dates[0]}</text><text x="${w-8}" y="${h+16}" text-anchor="end" class="m">${dates[dates.length-1]}</text></svg>`;
  $('pv').innerHTML=s;
}
$('metric').onchange=render;$('mg').oninput=render;window.onresize=()=>{render();pageviews()};
header();render();pageviews();
</script></body></html>"""

ap = argparse.ArgumentParser()
ap.add_argument("--results", default="results")
ap.add_argument("--out", default="results/index.html")
a = ap.parse_args()

data = json.load(open(os.path.join(a.results, "windows.json")))
pv = []
pvp = os.path.join(a.results, "pageviews.csv")
if os.path.exists(pvp):
    pv = [dict(date=r["date"], series=r["series"], views=int(r["views"])) for r in csv.DictReader(open(pvp))]
html = TEMPLATE.replace("__DATA__", json.dumps(data)).replace("__PV__", json.dumps(pv))
open(a.out, "w").write(html)
print(f"Wrote {a.out} ({len(html) // 1024} KB; pageviews: {len(pv)} rows)")