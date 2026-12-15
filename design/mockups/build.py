"""Build the three phase-2 mock-ups from data/latest.json.  python design/mockups/build.py"""
import json
from pathlib import Path

HERE = Path(__file__).parent
d = json.loads((HERE.parent.parent / "data" / "latest.json").read_text())
rows = [{"s": e["slug"], "r": e["rank"], "f": [f["name"] + (" †" if f["deceased"] else "") for f in e["founders"]],
         "c": e["company"], "o": e["others_value_usd"], "e": e["equity_value_usd"], "p": e["founders_pct"] or 0,
         "st": e["status"]} for e in d["entries"]]
data = json.dumps({"asof": d["as_of"], "t": d["totals"], "rows": rows})

JS = """
const D=__DATA__, R=D.rows;
const fmt=v=>{const a=Math.abs(v);return a>=1e12?'$'+(v/1e12).toFixed(2)+'T':a>=1e11?'$'+(v/1e9).toFixed(0)+'B':'$'+(v/1e9).toFixed(1)+'B'};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const lead=e=>{const n=e.f.length-1;return esc(e.f[0])+(n?` <span class="co">&amp; ${n} co-founder${n>1?'s':''}</span>`:'')};
const ini=e=>e.f[0].replace(' †','').split(/\\s+/).map(w=>w[0]).filter(c=>/[A-ZÀ-Ž]/.test(c)).slice(0,2).join('');
const hash=s=>[...s].reduce((h,c)=>(h*31+c.charCodeAt(0))>>>0,7);
const pct=v=>(v*100).toFixed(v<0.1?1:0)+'%';
const date=new Date(D.asof+'T12:00:00Z').toLocaleDateString('en-US',{month:'long',day:'numeric',year:'numeric',timeZone:'UTC'});
document.querySelectorAll('[data-date]').forEach(n=>n.textContent=date);
"""

def page(title, fonts, css, body, script):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{fonts}&display=swap" rel="stylesheet"><style>{css}</style></head><body>{body}
<script>{{{JS.replace('__DATA__', data)}{script}}}</script></body></html>"""

# ---------------------------------------------------------------- A: Open house
A_CSS = """
:root{--bg:#fff;--ink:#222;--mute:#5e6166;--mist:#f4f5f4;--sea:#0072B5;--ochre:#A86A06;--line:#e6e7e8}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Figtree,system-ui,sans-serif}
a{color:inherit}header{display:flex;justify-content:space-between;align-items:center;padding:18px max(5vw,16px);border-bottom:1px solid var(--line)}
.logo{font-weight:800;font-size:19px;display:flex;gap:10px;align-items:center;text-decoration:none}
.logo i{width:28px;height:28px;border-radius:50%;background:conic-gradient(var(--ochre) 0 30deg,var(--sea) 30deg)}
nav{display:flex;gap:4px}nav a{text-decoration:none;padding:10px 14px;border-radius:999px;font-weight:500}nav a:hover{background:var(--mist)}
main{max-width:1240px;margin:0 auto;padding:0 max(5vw,16px)}
.hero{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:48px;align-items:center;padding:48px 0 32px}
h1{font-size:clamp(40px,5.4vw,68px);line-height:1.02;font-weight:800;margin:0 0 18px;letter-spacing:-.02em}
.lede{font-size:18px;color:var(--mute);max-width:34ch;margin:0 0 24px}
.chips{display:flex;gap:8px;flex-wrap:wrap}.chips button{font:inherit;font-weight:600;font-size:15px;min-height:44px;padding:0 18px;border-radius:999px;border:1px solid var(--line);background:#fff;cursor:pointer}
.chips button[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.mosaic{position:relative;height:440px;border-radius:24px;overflow:hidden;background:var(--mist)}
.tile{position:absolute;padding:2px}.tile>div{position:relative;height:100%;border-radius:10px;background:var(--sea);color:#fff;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-start;padding:10px 12px}
.tile.rest>div{background:#8fb4cc}.tile b{font-size:15px;line-height:1.2}.tile small{font-size:13px;opacity:.9}
.tile .fs{position:absolute;left:0;right:0;bottom:0;background:var(--ochre)}
.cap{display:flex;gap:18px;margin:12px 0 0;font-size:14px;color:var(--mute)}.cap i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
h2{font-size:24px;font-weight:700;margin:40px 0 16px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:20px}
.card{border-radius:16px;padding:18px;background:#fff;box-shadow:0 1px 2px rgba(34,34,34,.06),0 6px 20px rgba(34,34,34,.08);text-decoration:none;display:flex;flex-direction:column;gap:6px}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.mono{width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-weight:700;font-size:18px}
.rk{font-weight:700;color:var(--mute)}.nm{font-weight:600;line-height:1.3}.co{font-weight:400;color:var(--mute)}.cmp{color:var(--mute);font-size:15px}
.val{font-size:26px;font-weight:800;letter-spacing:-.01em;margin-top:4px}
.bar{display:flex;gap:2px;height:8px;border-radius:4px;overflow:hidden;background:var(--mist)}.bar .o{background:var(--sea)}.bar .f{background:var(--ochre)}
.small{font-size:14px;color:var(--mute)}
.list{margin:8px 0 64px}.row{display:grid;grid-template-columns:36px 44px minmax(0,1.4fr) minmax(0,1fr) 90px;gap:14px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line);text-decoration:none}
.row .mono{width:40px;height:40px;font-size:14px}.row .val{font-size:17px;margin:0;text-align:right}
@media(max-width:820px){.hero{grid-template-columns:1fr;gap:24px;padding-top:28px}.mosaic{height:300px}nav a:not(:first-child){display:none}
.row{grid-template-columns:28px 40px minmax(0,1fr) 76px}.row .bar{display:none}}
"""
A_BODY = """<header><a class="logo" href="#"><i></i>Prosperity List</a><nav><a href="#">The list</a><a href="#">How it works</a><a href="#">Sources</a></nav></header>
<main><section class="hero"><div><h1 id="h"></h1><p class="lede" id="lede"></p>
<div class="chips"><button aria-pressed="true">All</button><button aria-pressed="false">Public</button><button aria-pressed="false">Private</button><button aria-pressed="false">Living founders</button></div></div>
<div><div class="mosaic" id="mosaic" role="img" aria-label="Each company's value as a tile; the ochre strip is the founders' share"></div>
<p class="cap"><span><i style="background:var(--sea)"></i>Held by others</span><span><i style="background:var(--ochre)"></i>Held by founders</span></p></div></section>
<h2>The top 10</h2><div class="cards" id="cards"></div><h2>The rest of the list</h2><div class="list" id="list"></div></main>"""
A_JS = """
const T=['#DCEBF5','#F4E7D3','#E6E3F3','#F3E1E6','#E2EFE3'];
const tint=e=>T[hash(e.s)%T.length];
h.textContent=`${fmt(D.t.others_value_usd).replace('T',' trillion')} created for other people.`;
lede.innerHTML=`That's what the companies of ${R.length} founding teams are worth today, minus what the founders still own. As of the close on <span data-date>${date}</span>.`;
cards.innerHTML=R.slice(0,10).map(e=>`<a class="card" href="#"><div class="top"><span class="mono" style="background:${tint(e)}">${ini(e)}</span><span class="rk">#${e.r}</span></div>
<span class="nm">${lead(e)}</span><span class="cmp">${esc(e.c)}</span><span class="val">${fmt(e.o)}</span>
<span class="bar"><span class="o" style="flex:${1-e.p}"></span>${e.p>.002?`<span class="f" style="flex:${e.p}"></span>`:''}</span><span class="small">Founders own ${pct(e.p)}</span></a>`).join('');
const mx=R[10].o;
list.innerHTML=R.slice(10,20).map(e=>`<a class="row" href="#"><span class="rk">${e.r}</span><span class="mono" style="background:${tint(e)}">${ini(e)}</span>
<span><span class="nm">${lead(e)}</span><br><span class="cmp">${esc(e.c)}</span></span><span class="bar" style="width:${e.o/mx*100}%"><span class="o" style="flex:${1-e.p}"></span><span class="f" style="flex:${e.p}"></span></span><span class="val">${fmt(e.o)}</span></a>`).join('');
function tm(it,x,y,w,h,out){if(it.length===1){out.push({...it[0],x,y,w,h});return}
 const tot=it.reduce((s,i)=>s+i.v,0);let acc=0,k=0;while(k<it.length-1&&acc+it[k].v<tot/2){acc+=it[k].v;k++}if(!k){acc=it[0].v;k=1}
 const fr=acc/tot;if(w>=h){tm(it.slice(0,k),x,y,w*fr,h,out);tm(it.slice(k),x+w*fr,y,w*(1-fr),h,out)}else{tm(it.slice(0,k),x,y,w,h*fr,out);tm(it.slice(k),x,y+h*fr,w,h*(1-fr),out)}}
const top=R.slice().sort((a,b)=>b.e-a.e).slice(0,20), rest=R.filter(r=>!top.includes(r));
const items=top.map(e=>({...e,v:e.e})).concat([{c:`${rest.length} more companies`,v:rest.reduce((s,e)=>s+e.e,0),p:0,rest:1}]);
function draw(){const W=mosaic.clientWidth,H=mosaic.clientHeight,out=[];tm(items,0,0,W,H,out);
 mosaic.innerHTML=out.map(t=>`<div class="tile${t.rest?' rest':''}" style="left:${t.x}px;top:${t.y}px;width:${t.w}px;height:${t.h}px"><div>${t.w>70&&t.h>44?`<b>${esc(t.c)}</b>${t.h>64?`<small>${fmt(t.v)}</small>`:''}`:''}<span class="fs" style="height:${t.p*100}%"></span></div></div>`).join('')}
const ro=new ResizeObserver(draw);ro.observe(mosaic);
"""

# ---------------------------------------------------------------- B: Graphics desk
B_CSS = """
:root{--bg:#FFE3DC;--ink:#1A1817;--mute:#5b514e;--oc:#006FA8;--cl:#990F3D;--card:#fff}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 'Libre Franklin',system-ui,sans-serif}
header{display:flex;justify-content:space-between;align-items:center;padding:18px max(5vw,16px);border-bottom:2px solid var(--ink)}
.logo{font-weight:800;font-size:20px}nav{display:flex;gap:22px}nav a{color:inherit;text-decoration:none;font-weight:500;padding:10px 0}
main{max-width:1240px;margin:0 auto;padding:0 max(5vw,16px)}
.hero{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,6fr);gap:56px;padding:44px 0 36px;align-items:start}
h1{font-size:clamp(34px,4.2vw,54px);line-height:1.05;font-weight:800;margin:0 0 16px;letter-spacing:-.015em}
.lede{color:var(--mute);font-size:18px;max-width:38ch}
.chart h2{font-size:17px;font-weight:700;margin:0 0 14px}.chart .r{display:grid;grid-template-columns:minmax(0,230px) minmax(0,1fr);gap:14px;align-items:center;margin:0 0 10px}
.lab{font-size:14px;line-height:1.25}.lab b{display:block;font-size:15px}
.trk{display:flex;align-items:center;gap:8px}.seg{display:flex;gap:2px;height:22px}.seg .o{background:var(--oc);border-radius:3px 0 0 3px}.seg .f{background:var(--cl);border-radius:0 3px 3px 0}
.trk span.v{font-weight:700;font-size:14px;white-space:nowrap}.note{font-size:14px;color:var(--mute);margin-top:12px}.key{display:flex;gap:18px;font-size:14px;margin:0 0 14px}.key i{display:inline-block;width:12px;height:12px;margin-right:6px;vertical-align:-1px}
h3{font-size:22px;font-weight:800;margin:28px 0 14px;border-top:2px solid var(--ink);padding-top:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px;margin-bottom:60px}
.c{background:var(--card);border-radius:10px;padding:16px}.c .n{font-weight:700;line-height:1.3}.c .m{color:var(--mute);font-size:14px}.c .v{font-size:24px;font-weight:800;margin:8px 0 6px}
.mini{display:flex;gap:2px;height:6px}.mini .o{background:var(--oc)}.mini .f{background:var(--cl)}.co{font-weight:400;color:var(--mute)}
@media(max-width:820px){.hero{grid-template-columns:1fr;gap:28px}.chart .r{grid-template-columns:1fr;gap:4px}nav a:not(:first-child){display:none}}
"""
B_BODY = """<header><span class="logo">The Prosperity List</span><nav><a href="#">The list</a><a href="#">How it works</a><a href="#">Sources</a></nav></header>
<main><section class="hero"><div><h1 id="h"></h1><p class="lede" id="lede"></p></div>
<div class="chart"><h2>The ten biggest, and how little the founders kept</h2><p class="key"><span><i style="background:var(--oc)"></i>Held by others</span><span><i style="background:var(--cl)"></i>Held by founders</span></p><div id="bars"></div><p class="note" id="note"></p></div></section>
<h3>Next on the list</h3><div class="grid" id="grid"></div></main>"""
B_JS = """
const pctO=D.t.others_value_usd/D.t.equity_value_usd;
h.textContent=`Of ${fmt(D.t.equity_value_usd)} these founders built, ${Math.round(pctO*100)}% now belongs to other people.`;
lede.innerHTML=`${R.length} founding teams, ranked by the wealth their companies hold for employees, pension funds and everyday investors. Data as of <span data-date>${date}</span>.`;
const mx=Math.max(...R.slice(0,10).map(e=>e.e));
bars.innerHTML=R.slice(0,10).map(e=>`<div class="r"><div class="lab"><b>${lead(e)}</b>${esc(e.c)}</div><div class="trk"><span class="seg" style="width:${e.e/mx*82}%"><span class="o" style="flex:${1-e.p}"></span>${e.p>.002?`<span class="f" style="flex:${e.p}"></span>`:''}</span><span class="v">${fmt(e.o)}</span></div></div>`).join('');
const big=R.slice(0,10).reduce((a,b)=>b.p>a.p?b:a);
note.textContent=`Biggest founders' share in the top ten: ${big.c}, at ${pct(big.p)}. Bars show total company value; the label is the part held by others.`;
grid.innerHTML=R.slice(10,22).map(e=>`<div class="c"><div class="m">#${e.r}</div><div class="n">${lead(e)}</div><div class="m">${esc(e.c)}</div><div class="v">${fmt(e.o)}</div><div class="mini"><span class="o" style="flex:${1-e.p}"></span><span class="f" style="flex:${e.p}"></span></div><div class="m">Founders own ${pct(e.p)}</div></div>`).join('');
"""

# ---------------------------------------------------------------- C: Monochrome plus one
C_CSS = """
:root{--mint:#B8F5D0;--ink:#000;--mute:#5f5f5f}
*{box-sizing:border-box;min-width:0}body{margin:0;background:#fff;color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif}
header{display:flex;justify-content:space-between;align-items:center;padding:18px max(4vw,16px)}
.logo{font:700 20px 'Space Grotesk',sans-serif}nav{display:flex;gap:4px}nav a{color:inherit;text-decoration:none;padding:10px 14px;border-radius:999px;font-weight:500}nav a:first-child{background:#000;color:#fff}
.split{display:grid;grid-template-columns:1fr 1fr;min-height:520px}
.field{background:var(--mint);padding:56px max(4vw,16px);display:flex;flex-direction:column;justify-content:flex-end}
.field .big{font:700 clamp(72px,10vw,148px)/.9 'Space Grotesk',sans-serif;letter-spacing:-.04em;margin:0}
.field p{font-size:20px;max-width:28ch;margin:18px 0 0}
.dots{padding:56px max(4vw,16px);display:flex;flex-direction:column;justify-content:center;gap:20px}
.dg{display:grid;grid-template-columns:repeat(10,1fr);gap:10px;max-width:420px}.dg i{aspect-ratio:1;border-radius:50%;background:#000}.dg i.f{background:#fff;border:2.5px solid #000}
.dots p{max-width:40ch;margin:0;font-size:17px}.dots small{color:var(--mute);font-size:14px}
main{padding:0 max(4vw,16px) 64px;max-width:1300px;margin:0 auto}
h2{font:700 28px 'Space Grotesk',sans-serif;margin:44px 0 12px}
.row{display:grid;grid-template-columns:70px minmax(0,1fr) minmax(0,160px) 110px;gap:16px;align-items:center;padding:16px 0;border-top:1.5px solid #000}
.rk{font:700 34px 'Space Grotesk',sans-serif}.nm{font-weight:600;font-size:17px}.co{font-weight:400;color:var(--mute)}.cmp{color:var(--mute)}
.v{font:700 22px 'Space Grotesk',sans-serif;text-align:right}.sm{display:flex;gap:2px;height:10px}.sm .o{background:#000}.sm .f{background:#fff;border:1.5px solid #000}
.pf{font-size:13px;color:var(--mute)}
@media(max-width:820px){.split{grid-template-columns:1fr}.field{min-height:300px}.row{grid-template-columns:44px minmax(0,1fr) 86px}.row>div:nth-child(3){display:none}.rk{font-size:24px}nav a:not(:first-child){display:none}}
"""
C_BODY = """<header><span class="logo">Prosperity List</span><nav><a href="#">The list</a><a href="#">How it works</a><a href="#">Sources</a></nav></header>
<section class="split"><div class="field"><p class="big" id="big"></p><p id="sub"></p></div>
<div class="dots"><div class="dg" id="dg" role="img"></div><p id="dp"></p><small>As of the close on <span data-date></span>. Each dot is 1% of the companies' combined value.</small></div></section>
<main><h2>Ranked by wealth created for others</h2><div id="list"></div></main>"""
C_JS = """
const po=D.t.others_value_usd/D.t.equity_value_usd, n=Math.round(po*100);
big.textContent=fmt(D.t.others_value_usd);
sub.textContent=`created for other people by the companies of ${R.length} founding teams.`;
dg.innerHTML=Array.from({length:100},(_,i)=>`<i class="${i<n?'':'f'}"></i>`).join('');
dg.setAttribute('aria-label',`${n} of 100 dots filled: ${n}% held by others`);
dp.innerHTML=`<b>Of every $100 these companies are worth, $${n} belongs to someone other than the founders.</b>`;
list.innerHTML=R.slice(0,12).map(e=>`<div class="row"><div class="rk">${e.r}</div><div><div class="nm">${lead(e)}</div><div class="cmp">${esc(e.c)}</div></div><div><div class="sm"><span class="o" style="flex:${1-e.p}"></span>${e.p>.002?`<span class="f" style="flex:${e.p}"></span>`:''}</div><div class="pf">Founders own ${pct(e.p)}</div></div><div class="v">${fmt(e.o)}</div></div>`).join('');
"""

for name, title, fonts, css, body, js in [
    ("a-open-house", "Prosperity List, direction A", "family=Figtree:wght@400;500;600;700;800", A_CSS, A_BODY, A_JS),
    ("b-graphics-desk", "Prosperity List, direction B", "family=Libre+Franklin:wght@400;500;700;800", B_CSS, B_BODY, B_JS),
    ("c-monochrome-mint", "Prosperity List, direction C", "family=Space+Grotesk:wght@700&family=Inter:wght@400;500;600", C_CSS, C_BODY, C_JS),
]:
    (HERE / f"{name}.html").write_text(page(title, fonts, css, body, js))
    print("wrote", name)
