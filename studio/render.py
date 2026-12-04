"""Self-contained playable HTML renderer and report preview images."""
from __future__ import annotations

import html
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .schema import GameSpec
from .sprites import contrast, hex_rgb, luminance, render_sprite, sprite_data_url

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(size: int, bold: bool = False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, int(c))):02x}" for c in rgb)


def _readable(panel, preferred, dark="#f5f0e6", light="#1a1410"):
    if contrast(panel, preferred) >= 4.5:
        return preferred
    return hex_rgb(light) if luminance(panel) > 0.45 else hex_rgb(dark)


def _danger_color(panel, preferred, fallback):
    return preferred if contrast(panel, preferred) >= 3.0 else fallback


def _spec_payload(spec: GameSpec) -> dict:
    return {
        "title": spec.title,
        "tagline": spec.tagline,
        "narrative": spec.narrative,
        "antagonist": spec.antagonist_name,
        "palette": spec.palette,
        "sprites": {
            key: sprite_data_url(grid, spec.palette, 10) for key, grid in spec.sprites.items()
        },
        "stages": [
            {
                "id": st.id,
                "pig": st.pig_name,
                "house": st.house_name,
                "resource": st.resource_name,
                "goal": st.goal,
                "click": st.click_power,
                "limit": st.time_limit,
                "intro": st.intro,
                "win": st.win_text,
                "gens": [
                    {"id": g.id, "name": g.name, "desc": g.desc, "cost": g.base_cost,
                     "growth": g.growth, "prod": g.production, "sprite": g.sprite}
                    for g in st.generators
                ],
                "ups": [
                    {"id": u.id, "name": u.name, "desc": u.desc, "cost": u.cost,
                     "kind": u.kind, "target": u.target, "mult": u.multiplier}
                    for u in st.upgrades
                ],
                "milestones": [{"at": m.at, "text": m.text} for m in st.milestones],
            }
            for st in spec.stages
        ],
        "final": spec.final_win_text,
    }


def render_html(spec: GameSpec, path: str | Path) -> Path:
    payload = _spec_payload(spec)
    p = [hex_rgb(c) for c in spec.palette]
    bg, panel, accent, accent2, danger0, ink0 = p
    ink = _readable(panel, ink0)
    danger = _danger_color(panel, danger0, accent)
    data = json.dumps(payload)
    html_text = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(spec.title)}</title>
<style>
:root {{
  --bg: {_hex(bg)}; --panel: {_hex(panel)}; --accent: {_hex(accent)};
  --accent2: {_hex(accent2)}; --danger: {_hex(danger)}; --ink: {_hex(ink)};
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; min-height: 100vh; color: var(--ink);
  background: var(--bg);
  background-image:
    linear-gradient(rgba(255,255,255,.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,.035) 1px, transparent 1px);
  background-size: 16px 16px;
  font-family: "Courier New", ui-monospace, monospace;
  letter-spacing: .3px;
}}
.pixel {{ image-rendering: pixelated; image-rendering: crisp-edges; }}
.wrap {{ max-width: 1080px; margin: 0 auto; padding: 18px 18px 40px; }}
header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; margin-bottom:14px; }}
h1 {{ margin:0; font-size: 30px; text-transform:uppercase; letter-spacing:1px; color:var(--accent); text-shadow: 2px 2px 0 var(--bg); }}
.tagline {{ margin:4px 0 0; color: var(--ink); opacity:.82; font-size:13px; }}
.resource {{ background:var(--panel); border:3px solid var(--accent); padding:10px 14px; min-width:190px;
  box-shadow: 0 5px 0 rgba(0,0,0,.35); display:flex; align-items:center; gap:10px; }}
.resource img {{ width:48px; height:48px; }}
.resource .label {{ font-size:10px; opacity:.7; text-transform:uppercase; }}
.resource .value {{ font-size:24px; font-weight:bold; color:var(--accent2); }}
.stagebar {{ display:flex; gap:8px; margin-bottom:12px; }}
.stage {{ flex:1; background:var(--panel); border:2px solid var(--accent); padding:8px 10px; display:flex;
  align-items:center; gap:8px; opacity:.6; box-shadow: 0 4px 0 rgba(0,0,0,.3); }}
.stage.active {{ opacity:1; border-color:var(--accent2); }}
.stage.done {{ opacity:.85; border-color:var(--accent2); }}
.stage img {{ width:32px; height:32px; }}
.stage b {{ font-size:11px; text-transform:uppercase; }}
.stage small {{ display:block; font-size:9px; opacity:.65; }}
main {{ display:grid; grid-template-columns: 1.25fr .9fr; gap:14px; }}
.panel {{ background:var(--panel); border:3px solid var(--accent); box-shadow: 0 6px 0 rgba(0,0,0,.35); padding:14px; }}
.yard {{ min-height:390px; display:flex; flex-direction:column; justify-content:space-between; position:relative; overflow:hidden; }}
.yard:before {{ content:""; position:absolute; inset:0; background:
  repeating-linear-gradient(0deg, transparent 0 6px, rgba(255,255,255,.02) 6px 7px); pointer-events:none; }}
.scene {{ position:relative; height:210px; margin:4px 0 8px; }}
.house {{ position:absolute; left:10px; bottom:12px; width:150px; height:150px; opacity:.95;
  filter: drop-shadow(0 8px 0 rgba(0,0,0,.35)); }}
.pig {{ position:absolute; left:176px; bottom:12px; width:82px; height:82px; }}
.wolf {{ position:absolute; bottom:18px; width:72px; height:72px; transition:left .2s linear;
  filter: drop-shadow(0 6px 0 rgba(0,0,0,.4)); }}
.wolftrack {{ position:absolute; right:8px; bottom:0; width:56%; height:22px; background:rgba(0,0,0,.35);
  border:2px solid var(--danger); }}
.wolftrack .fill {{ height:100%; width:0%; background:var(--danger); opacity:.55; }}
.wolftrack .mark {{ position:absolute; top:-22px; right:0; font-size:10px; color:var(--danger); }}
.bar {{ height:16px; background:rgba(0,0,0,.35); border:2px solid var(--accent); position:relative; margin-top:6px; }}
.bar .fill {{ height:100%; width:0%; background:var(--accent2); transition:width .12s linear; }}
.barrow {{ display:flex; justify-content:space-between; font-size:10px; margin-top:5px; opacity:.8; }}
button {{ font-family:inherit; cursor:pointer; border:0; }}
.gather {{ width:100%; margin-top:10px; background:var(--accent); color:var(--bg); border:3px solid var(--ink);
  box-shadow: 0 5px 0 var(--ink); padding:10px 14px; display:flex; align-items:center; justify-content:center;
  gap:10px; font-weight:bold; text-transform:uppercase; font-size:15px; user-select:none; touch-action:manipulation; }}
.gather:active {{ transform:translateY(3px); box-shadow:0 2px 0 var(--ink); }}
.gather img {{ width:34px; height:34px; }}
.gather small {{ font-weight:normal; opacity:.8; }}
.shop h2 {{ font-size:12px; text-transform:uppercase; letter-spacing:1px; margin:0 0 6px; color:var(--accent); }}
.card {{ display:flex; gap:9px; align-items:center; background:rgba(0,0,0,.16); border:2px solid var(--accent);
  padding:7px; margin-bottom:7px; box-shadow:0 3px 0 rgba(0,0,0,.25); }}
.card img {{ width:40px; height:40px; flex:none; }}
.card .name {{ font-size:12px; font-weight:bold; }}
.card .desc {{ font-size:9px; opacity:.7; line-height:1.2; }}
.card .cost {{ margin-left:auto; text-align:right; font-size:10px; white-space:nowrap; }}
.buy {{ background:var(--accent2); color:var(--bg); border:2px solid var(--ink); padding:5px 7px;
  font-size:9px; font-weight:bold; text-transform:uppercase; margin-left:6px; }}
.buy:disabled {{ opacity:.28; cursor:not-allowed; }}
.upcard {{ border-color:var(--accent2); }}
.upcard .buy {{ background:var(--accent); }}
footer {{ margin-top:12px; background:var(--panel); border:2px solid rgba(255,255,255,.12); padding:9px 12px;
  min-height:40px; font-size:11px; line-height:1.4; opacity:.9; }}
#overlay {{ position:fixed; inset:0; background:rgba(0,0,0,.82); display:flex; align-items:center; justify-content:center;
  z-index:50; text-align:center; padding:20px; }}
#overlay.hidden {{ display:none; }}
.modal {{ background:var(--panel); border:4px solid var(--accent2); padding:26px 30px; max-width:520px;
  box-shadow: 0 10px 0 rgba(0,0,0,.5); }}
.modal h2 {{ margin:0 0 8px; color:var(--accent2); text-transform:uppercase; font-size:24px; }}
.modal p {{ font-size:13px; line-height:1.5; }}
.modal .houses {{ display:flex; justify-content:center; gap:8px; margin:12px 0; }}
.modal .houses img {{ width:52px; height:52px; }}
.modal button {{ margin-top:10px; background:var(--accent); color:var(--bg); border:3px solid var(--ink);
  padding:8px 14px; font-weight:bold; text-transform:uppercase; }}
@media (max-width: 820px) {{ main {{ grid-template-columns: 1fr; }} header {{ flex-direction:column; }} .wolftrack {{ width:48%; }} }}
</style></head>
<body><div class="wrap">
<header>
  <div><h1>{html.escape(spec.title)}</h1><p class="tagline">{html.escape(spec.tagline)}</p></div>
  <div class="resource"><img class="pixel" id="resicon" alt=""><div><div class="label" id="reslabel"></div><div class="value" id="resvalue">0</div></div></div>
</header>
<div class="stagebar" id="stagebar"></div>
<main>
  <section class="panel yard">
    <div class="scene">
      <img class="pixel house" id="housesprite" alt="house">
      <img class="pixel pig" id="pigsprite" alt="pig">
      <div class="wolftrack"><div class="fill" id="wolffill"></div><span class="mark" id="wolfmark">WOLF</span></div>
      <img class="pixel wolf" id="wolfsprite" alt="wolf">
    </div>
    <div>
      <div class="bar"><div class="fill" id="housefill"></div></div>
      <div class="barrow"><span id="housegoal">HOUSE 0%</span><span id="housetime">WOLF 0%</span></div>
      <button class="gather" id="gather"><img class="pixel" id="clickicon" alt=""><span id="gatherlabel">GATHER</span> <small id="clickgain">+1</small></button>
    </div>
  </section>
  <section class="panel shop">
    <h2>BUILD</h2><div id="gens"></div>
    <h2>UPGRADES</h2><div id="ups"></div>
  </section>
</main>
<footer id="log"></footer>
</div>
<div id="overlay" class="hidden"><div class="modal" id="modal"></div></div>
<script>
const SPEC = {data};
const $ = id => document.getElementById(id);
const fmt = n => n >= 1e6 ? (n/1e6).toFixed(2)+'M' : n >= 1e3 ? (n/1e3).toFixed(1)+'K' : Math.floor(n);
let stage = 0, res = 0, click = 1, counts = [0,0,0], genMult = [1,1,1], globalMult = 1, owned = new Set(), shopDirty = true, lastPointer = 0;
let stageStart = performance.now(), paused = true, done = false, last = performance.now(), holding = false, shown = new Set(), lastRender = 0;
const st = () => SPEC.stages[stage];
function production() {{ return st().gens.reduce((s,g,i)=>s + g.prod*counts[i]*genMult[i]*globalMult, 0); }}
function cost(i) {{ return st().gens[i].cost * Math.pow(st().gens[i].growth, counts[i]); }}
function resetStage() {{
  res = 0; click = st().click; counts = [0,0,0]; genMult = [1,1,1]; globalMult = 1; owned = new Set();
  stageStart = performance.now(); paused = false; done = false; shown = new Set(); shopDirty = true;
  $('log').textContent = st().intro;
  render(); 
}}
function buildShop() {{
  const s = st();
  $('gens').innerHTML = s.gens.map((g,i)=>{{
    const c = cost(i), can = res >= c && !done;
    return `<div class="card"><img class="pixel" src="${{SPEC.sprites[g.sprite]}}">
      <div><div class="name">${{g.name}}</div><div class="desc">${{g.desc}}</div></div>
      <div class="cost">${{fmt(c)}}<br><span style="opacity:.6">+${{(g.prod*genMult[i]*globalMult).toFixed(1)}}/s</span></div>
      <button class="buy" ${{can?'':'disabled'}} onclick="buyGen(${{i}})">BUY</button></div>`;
  }}).join('');
  $('ups').innerHTML = s.ups.map((u,i)=>{{
    const has = owned.has(u.id), can = res >= u.cost && !has && !done;
    return `<div class="card upcard"><div style="width:40px;text-align:center;font-size:20px">★</div>
      <div><div class="name">${{u.name}}</div><div class="desc">${{u.desc}}</div></div>
      <div class="cost">${{fmt(u.cost)}}<br><span style="opacity:.6">×${{u.mult}}</span></div>
      <button class="buy" ${{can?'':'disabled'}} onclick="buyUp(${{i}})">${{has?'OWNED':'BUY'}}</button></div>`;
  }}).join('');
  shopDirty = false;
}}
function syncShop() {{
  const s = st();
  document.querySelectorAll('#gens .card').forEach((card,i)=>{{
    const c = cost(i);
    card.querySelector('.cost').innerHTML = fmt(c)+'<br><span style="opacity:.6">+'+(s.gens[i].prod*genMult[i]*globalMult).toFixed(1)+'/s</span>';
    card.querySelector('.buy').disabled = res < c || done;
  }});
  document.querySelectorAll('#ups .card').forEach((card,i)=>{{
    const u = s.ups[i];
    card.querySelector('.buy').disabled = res < u.cost || owned.has(u.id) || done;
    card.querySelector('.buy').textContent = owned.has(u.id) ? 'OWNED' : 'BUY';
  }});
}}
function render() {{
  const s = st();
  $('reslabel').textContent = s.resource;
  $('resvalue').textContent = fmt(res);
  $('resicon').src = SPEC.sprites['res_'+s.id];
  $('housesprite').src = SPEC.sprites['house_'+s.id];
  $('pigsprite').src = SPEC.sprites['pig'];
  $('wolfsprite').src = SPEC.sprites['wolf'];
  $('clickicon').src = SPEC.sprites['res_'+s.id];
  $('gatherlabel').textContent = 'GATHER ' + s.resource;
  $('clickgain').textContent = '+' + click.toFixed(1);
  $('housefill').style.width = Math.min(100, 100*res/s.goal) + '%';
  $('housegoal').textContent = 'HOUSE ' + Math.min(100, Math.floor(100*res/s.goal)) + '%';
  const elapsed = (performance.now()-stageStart)/1000;
  const wolf = Math.min(100, 100*elapsed/s.limit);
  $('wolffill').style.width = wolf + '%';
  $('housetime').textContent = 'WOLF ' + Math.floor(wolf) + '%';
  $('wolfsprite').style.left = Math.max(8, 64 - 50*wolf/100) + '%';
  $('stagebar').innerHTML = SPEC.stages.map((x,i)=>
    `<div class="stage ${{i===stage?'active':''}} ${{i<stage?'done':''}}">
      <img class="pixel" src="${{SPEC.sprites['house_'+x.id]}}">
      <div><b>${{i+1}}. ${{x.pig}}</b><small>${{x.house}}</small></div>
      ${{i<stage?'<span style="margin-left:auto">✓</span>':''}}
    </div>`).join('');
  if (shopDirty) buildShop();
  syncShop();
  if (s.milestones) s.milestones.forEach((m,i)=>{{
    if (!shown.has(i) && res >= s.goal*m.at) {{ shown.add(i); $('log').textContent = m.text; }}
  }});
}}
function buyGen(i) {{ const c=cost(i); if(res<c) return; res-=c; counts[i]++; shopDirty=true; render(); }}
function buyUp(i) {{
  const u=st().ups[i]; if(owned.has(u.id)||res<u.cost) return; res-=u.cost; owned.add(u.id);
  if(u.kind==='click') click*=u.mult; else if(u.kind==='global') globalMult*=u.mult;
  else if(u.kind==='generator') {{ const idx=st().gens.findIndex(g=>g.id===u.target); if(idx>=0) genMult[idx]*=u.mult; }}
  shopDirty=true; render();
}}
function showOverlay(title, body, button, action) {{
  paused = true;
  $('modal').innerHTML = `<h2>${{title}}</h2><p>${{body}}</p>${{button?`<button onclick="${{action}}">${{button}}</button>`:''}}`;
  $('overlay').classList.remove('hidden');
}}
function nextStage() {{
  $('overlay').classList.add('hidden');
  if (stage >= SPEC.stages.length-1) {{
    const houses = SPEC.stages.map(s=>`<img class="pixel" src="${{SPEC.sprites['house_'+s.id]}}">`).join('');
    showOverlay('ALL THREE HOUSES STAND', SPEC.final + '<div class="houses">'+houses+'</div>', 'PLAY AGAIN', 'restart()');
    paused = true; return;
  }}
  stage++; resetStage();
}}
function restart() {{ $('overlay').classList.add('hidden'); stage=0; resetStage(); }}
function lose() {{ showOverlay('THE WOLF GOT IN', 'The ' + st().house + ' did not hold. The wolf is already picking his teeth. Try again, pig.', 'TRY AGAIN', 'restart()'); }}
function tick(now) {{
  if (!paused && !done) {{
    const dt = Math.min(.1, (now-last)/1000); last = now;
    res += production()*dt;
    if (holding) res += click * 3.5 * dt;
    const elapsed = (now-stageStart)/1000;
    if (elapsed >= st().limit) {{ lose(); return; }}
    if (res >= st().goal) {{
      done = true; paused = true;
      showOverlay('WAVE CLEARED', st().win, 'NEXT WAVE', 'nextStage()');
    }}
    if (now - lastRender > 100) {{ render(); lastRender = now; }}
  }}
  requestAnimationFrame(tick);
}}
function gather() {{ res += click; render(); }}
$('gather').addEventListener('pointerdown', e => {{ e.preventDefault(); lastPointer=performance.now(); holding=true; gather(); }});
$('gather').addEventListener('click', e => {{ if (performance.now()-lastPointer > 450) gather(); }});
document.querySelector('.scene').addEventListener('pointerdown', e => {{ e.preventDefault(); lastPointer=performance.now(); holding=true; gather(); }});
window.addEventListener('keydown', e => {{ if (e.code==='Space' || e.code==='Enter') {{ e.preventDefault(); gather(); }} }});
window.addEventListener('pointerup', ()=> holding=false);
window.addEventListener('pointercancel', ()=> holding=false);
$('stagebar').addEventListener('click', ()=>{{}});
resetStage(); last=performance.now(); requestAnimationFrame(tick);
</script></body></html>"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_text)
    return path


def render_preview(spec: GameSpec, path: str, stage_index: int = 2) -> None:
    """A polished UI mock for the report."""
    p = [hex_rgb(c) for c in spec.palette]
    bg, panel, accent, accent2, danger0, ink0 = p
    ink = _readable(panel, ink0)
    danger = _danger_color(panel, danger0, accent)
    W, H = 1240, 820
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 20):
        for y in range(0, H, 20):
            if (x // 20 + y // 20) % 9 == 0:
                d.rectangle([x, y, x + 2, y + 2], fill=tuple(min(255, c + 16) for c in bg))
    # header
    d.rectangle([0, 0, W, 104], fill=panel)
    d.rectangle([0, 102, W, 108], fill=accent)
    d.text((34, 18), spec.title.upper(), font=_font(34, True), fill=accent)
    d.text((36, 64), spec.tagline, font=_font(15), fill=ink)
    st = spec.stages[stage_index]
    res = render_sprite(spec.sprites[f"res_{st.id}"], spec.palette, 7, panel)
    img.paste(res, (1090, 18), res)
    d.text((1140, 24), st.resource_name.upper(), font=_font(11, True), fill=accent2)
    d.text((1140, 42), "12.4K", font=_font(20, True), fill=ink)
    # stage bar
    for i, s in enumerate(spec.stages):
        x = 34 + i * 390
        d.rounded_rectangle([x, 126, x + 372, 182], radius=6, fill=panel,
                            outline=accent2 if i == stage_index else accent, width=3)
        sp = render_sprite(spec.sprites[f"house_{s.id}"], spec.palette, 4, panel)
        img.paste(sp, (x + 10, 130), sp)
        d.text((x + 54, 138), f"{i+1}. {s.pig_name}", font=_font(13, True), fill=ink)
        d.text((x + 54, 158), s.house_name, font=_font(11), fill=accent2)
    # yard panel
    d.rounded_rectangle([34, 202, 812, 604], radius=10, fill=panel, outline=accent, width=3)
    d.rounded_rectangle([54, 236, 228, 404], radius=8, fill=tuple(min(255, c + 22) for c in panel), outline=accent, width=2)
    house = render_sprite(spec.sprites[f"house_{st.id}"], spec.palette, 17, tuple(min(255, c + 22) for c in panel))
    img.paste(house, (66, 248), house)
    pig = render_sprite(spec.sprites["pig"], spec.palette, 8, panel)
    img.paste(pig, (238, 410), pig)
    # wolf track
    d.rectangle([404, 506, 764, 536], fill=tuple(max(0, c - 20) for c in panel), outline=danger, width=2)
    d.rectangle([404, 506, 404 + 220, 536], fill=danger)
    wolf = render_sprite(spec.sprites["wolf"], spec.palette, 8, panel)
    img.paste(wolf, (600, 430), wolf)
    d.text((404, 478), f"{spec.antagonist_name.upper()} 58%", font=_font(12, True), fill=danger)
    # bars
    d.text((66, 560), f"{st.house_name.upper()}  64%", font=_font(12, True), fill=accent2)
    d.rectangle([66, 580, 780, 596], fill=tuple(max(0, c - 20) for c in panel), outline=accent, width=2)
    d.rectangle([68, 582, 68 + 452, 594], fill=accent2)
    # gather
    d.rounded_rectangle([824, 202, 1206, 604], radius=10, fill=panel, outline=accent, width=3)
    d.text((850, 220), "GATHER", font=_font(12, True), fill=accent)
    orb = render_sprite(spec.sprites[f"res_{st.id}"], spec.palette, 10, panel)
    img.paste(orb, (950, 250), orb)
    d.text((850, 360), f"+{st.click_power:.0f} {st.resource_name.lower()} / click", font=_font(13), fill=ink)
    d.rounded_rectangle([850, 400, 1180, 456], radius=5, fill=accent, outline=ink, width=2)
    d.text((920, 416), f"GATHER {st.resource_name.upper()}", font=_font(14, True), fill=bg)
    # generators
    d.text((850, 484), "BUILD", font=_font(11, True), fill=accent)
    for i, g in enumerate(st.generators[:3]):
        y = 508 + i * 30
        d.rectangle([850, y, 1180, y + 24], fill=tuple(max(0, c - 10) for c in panel))
        d.text((856, y + 4), g.name[:26], font=_font(10, True), fill=ink)
        d.text((1100, y + 4), f"{int(g.base_cost):,}", font=_font(10), fill=accent2)
    # shop / upgrades
    d.rounded_rectangle([34, 620, 1206, 784], radius=10, fill=panel, outline=accent, width=3)
    d.text((54, 634), "UPGRADES", font=_font(11, True), fill=accent2)
    for i, u in enumerate(st.upgrades[:2]):
        x = 54 + i * 560
        d.rectangle([x, 660, x + 520, 754], fill=tuple(max(0, c - 10) for c in panel), outline=accent, width=2)
        d.text((x + 10, 670), u.name, font=_font(13, True), fill=ink)
        d.text((x + 10, 694), u.desc[:70], font=_font(9), fill=ink)
        d.text((x + 10, 722), f"COST {int(u.cost):,}   x{u.multiplier:.1f}", font=_font(10, True), fill=accent2)
    img.save(path)


def render_wave_strip(spec: GameSpec, path: str) -> None:
    """Three waves side by side, used as a report figure."""
    p = [hex_rgb(c) for c in spec.palette]
    bg, panel, accent, accent2, danger0, ink0 = p
    ink = _readable(panel, ink0)
    danger = _danger_color(panel, danger0, accent)
    W, H = 1200, 420
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    for i, st in enumerate(spec.stages):
        x = 20 + i * 390
        d.rounded_rectangle([x, 18, x + 370, 402], radius=10, fill=panel, outline=accent if i < 2 else accent2, width=3)
        d.text((x + 16, 32), f"WAVE {i+1} · {st.id.upper()}", font=_font(12, True), fill=accent2)
        d.text((x + 16, 54), st.house_name, font=_font(18, True), fill=ink)
        d.rounded_rectangle([x + 20, 86, x + 132, 202], radius=6, fill=tuple(min(255, c + 20) for c in panel), outline=accent, width=2)
        house = render_sprite(spec.sprites[f"house_{st.id}"], spec.palette, 11, tuple(min(255, c + 20) for c in panel))
        img.paste(house, (x + 26, 92), house)
        pig = render_sprite(spec.sprites["pig"], spec.palette, 4, panel)
        img.paste(pig, (x + 142, 160), pig)
        wolf = render_sprite(spec.sprites["wolf"], spec.palette, 4, panel)
        img.paste(wolf, (x + 286, 74), wolf)
        d.text((x + 24, 226), st.pig_name, font=_font(13, True), fill=accent)
        d.text((x + 24, 246), f"{st.resource_name} · goal {int(st.goal):,}", font=_font(10), fill=ink)
        d.text((x + 24, 266), f"wolf deadline {int(st.time_limit)}s", font=_font(10), fill=danger)
        d.rectangle([x + 24, 296, x + 346, 312], fill=tuple(max(0, c - 20) for c in panel), outline=accent, width=2)
        d.rectangle([x + 26, 298, x + 26 + int(320 * (0.35 + i * 0.25)), 310], fill=accent2)
        d.text((x + 24, 330), f"target {int(st.target_time)}s", font=_font(10), fill=accent2)
        if i < 2:
            d.text((x + 372, 190), "→", font=_font(26, True), fill=accent)
    img.save(path)
