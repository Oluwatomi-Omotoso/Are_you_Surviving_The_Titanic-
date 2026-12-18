"""
Hand-drawn SVG/HTML pieces for the app: the ship at each moment of the night,
the survival gauge, the '100 versions of you' crowd and the boarding pass.
Everything is plain SVG + CSS, so it renders with st.html and needs no extra packages.
"""

from __future__ import annotations

import base64
import hashlib
import html
import random

GOLD = "#e9b949"
TEAL = "#4fb3a4"
RED = "#c4553f"
SLATE = "#4b5a6d"


def as_img(svg: str, alt: str = "", max_width: int | None = None, radius: int = 0) -> str:
    """Streamlit's st.html strips inline <svg>, so ship each drawing as an <img> data URI.
    CSS animations inside the SVG still play."""
    uri = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
    mw = f"max-width:{max_width}px;" if max_width else ""
    return (f'<img src="{uri}" alt="{html.escape(alt)}" '
            f'style="width:100%;{mw}height:auto;display:block;margin:0 auto;border-radius:{radius}px">')


# --------------------------------------------------------------------------- ship

_MARKERS = {
    "first": (470, 168),
    "second": (292, 203),
    "third_bow": (688, 226),
    "third_stern": (222, 226),
}


def _stars(seed: int = 7, n: int = 70, opacity: float = 1.0) -> str:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = rng.uniform(0, 900), rng.uniform(0, 185)
        r = rng.choice([0.6, 0.8, 1.0, 1.3])
        o = rng.uniform(0.35, 0.95) * opacity
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" opacity="{o:.2f}"/>')
    return "".join(out)


def _ship_body(lights: bool, marker: str | None) -> str:
    lit = "#ffd98a" if lights else "#252b33"
    win = "#fbe6b0" if lights else "#3b4048"
    parts = []
    # hull (black above the waterline, red antifouling below)
    hull = "M 176 186 L 742 176 L 727 270 L 205 270 Q 180 262 177 232 Z"
    parts.append('<clipPath id="hullclip"><path d="' + hull + '"/></clipPath>')
    parts.append(f'<path d="{hull}" fill="#111418" stroke="#2c3138" stroke-width="1"/>')
    parts.append('<rect x="160" y="250" width="600" height="30" fill="#7a1f1a" clip-path="url(#hullclip)"/>')
    parts.append('<line x1="178" y1="190" x2="740" y2="180" stroke="#e9e4d8" stroke-width="1.2" opacity=".6"/>')
    # portholes
    for row_y in (200, 214):
        for i, x in enumerate(range(200, 716, 12)):
            if (i + row_y) % 7 == 0:
                continue
            y = row_y - (x - 176) * 0.0177  # follow the sheer line
            parts.append(f'<circle cx="{x}" cy="{y:.1f}" r="1.7" fill="{lit}"/>')
    # superstructure
    parts.append('<path d="M 255 186 L 655 179 L 655 162 L 255 168 Z" fill="#e9e4d8"/>')
    parts.append('<path d="M 300 168 L 622 162 L 622 150 L 300 156 Z" fill="#dcd5c5"/>')
    parts.append('<path d="M 628 179 L 660 178 L 660 149 L 628 150 Z" fill="#e9e4d8"/>')
    for x in range(265, 650, 9):
        y = 174 - (x - 255) * 0.0175
        parts.append(f'<rect x="{x}" y="{y:.1f}" width="4" height="3" fill="{win}"/>')
    # funnels, raked back
    for x in (338, 418, 498, 578):
        top = 86
        parts.append(f'<polygon points="{x},160 {x+28},159 {x+17},{top} {x-11},{top+1}" fill="#d39a3a"/>')
        parts.append(f'<polygon points="{x-9},{top+14} {x+19},{top+13} {x+17},{top} {x-11},{top+1}" fill="#141414"/>')
    # masts and wireless aerial
    parts.append('<line x1="702" y1="178" x2="708" y2="64" stroke="#c9c2b2" stroke-width="2.2"/>')
    parts.append('<line x1="218" y1="186" x2="212" y2="74" stroke="#c9c2b2" stroke-width="2.2"/>')
    parts.append('<line x1="708" y1="68" x2="212" y2="78" stroke="#c9c2b2" stroke-width=".6" opacity=".7"/>')
    if marker in _MARKERS:
        mx, my = _MARKERS[marker]
        parts.append(
            f'<g><circle class="you-pulse" cx="{mx}" cy="{my}" r="5" fill="none" stroke="{GOLD}" stroke-width="2"/>'
            f'<circle cx="{mx}" cy="{my}" r="4.5" fill="{GOLD}" stroke="#2b2116" stroke-width="1"/>'
            f'<rect x="{mx-17}" y="{my-30}" width="34" height="15" rx="3" fill="{GOLD}"/>'
            f'<text x="{mx}" y="{my-19}" text-anchor="middle" font-size="10" font-weight="700" '
            'font-family="Georgia, serif" fill="#1d1608">YOU</text></g>'
        )
    return "".join(parts)


_BOAT_SPOTS = [
    (120, 292), (95, 318), (160, 330), (60, 300), (205, 312), (250, 336), (30, 330), (140, 348),
    (820, 300), (860, 326), (780, 336), (845, 352), (300, 350), (210, 352), (330, 318), (80, 348),
    (870, 290), (760, 312), (390, 340), (720, 348),
]


def _lifeboats(n: int) -> str:
    out = []
    for i in range(min(n, len(_BOAT_SPOTS))):
        x, y = _BOAT_SPOTS[i]
        out.append(
            f'<g transform="translate({x},{y}) scale(1.35)">'
            '<path d="M -13 0 Q 0 7 13 0 L 10 -4 L -10 -4 Z" fill="#e8e2d2" stroke="#7d7466" stroke-width=".6"/>'
            '<circle cx="-5" cy="-6" r="1.6" fill="#1d1d1d"/><circle cx="0" cy="-6.5" r="1.6" fill="#1d1d1d"/>'
            '<circle cx="5" cy="-6" r="1.6" fill="#1d1d1d"/></g>'
        )
    return "".join(out)


def _iceberg() -> str:
    return (
        '<polygon points="770,252 794,176 812,196 832,142 852,188 870,170 892,252" fill="#d7e8f1"/>'
        '<polygon points="832,142 852,188 842,252 812,196" fill="#a9c6d6"/>'
        '<polygon points="870,170 892,252 860,252" fill="#b9d3e0"/>'
    )


def _rocket() -> str:
    rays = "".join(
        f'<line x1="0" y1="0" x2="{dx}" y2="{dy}" stroke="#fff6dc" stroke-width="1.4"/>'
        for dx, dy in [(0, -22), (16, -16), (22, 0), (16, 16), (0, 22), (-16, 16), (-22, 0), (-16, -16)]
    )
    return (f'<g class="rocket" transform="translate(560,46)">{rays}<circle r="3.5" fill="#fff"/>'
            '</g>'
            '<line x1="560" y1="50" x2="548" y2="165" stroke="#fff6dc" stroke-width=".8" opacity=".35"/>')


def _carpathia() -> str:
    return (
        '<g transform="translate(640,186) scale(.32)">'
        '<path d="M 0 30 L 300 24 L 290 56 L 12 58 Z" fill="#15181d"/>'
        '<rect x="60" y="12" width="190" height="16" fill="#e9e4d8"/>'
        '<polygon points="140,12 166,12 160,-34 136,-34" fill="#c8462b"/>'
        '<polygon points="136,-34 160,-34 161,-22 137,-22" fill="#141414"/>'
        + "".join(f'<circle cx="{x}" cy="40" r="3" fill="#ffd98a"/>' for x in range(30, 280, 22))
        + "</g>"
    )


def ship_svg(*, label: str = "", date: str = "", angle: float = 0, sink: float = 0, lights: bool = True,
             boats: int = 0, iceberg: bool = False, rocket: bool = False, sunk: bool = False,
             carpathia: bool = False, dawn: bool = False, marker: str | None = None, pivot: int = 205,
             **_ignored) -> str:
    sky_top, sky_bottom = ("#1b2b4d", "#e5a06a") if dawn else ("#03070f", "#0d1f36")
    parts = [
        '<svg viewBox="0 0 900 360" xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-label="Titanic at {html.escape(label)}" style="width:100%;height:auto;display:block;border-radius:14px">',
        '<style>.you-pulse{animation:youpulse 1.8s ease-out infinite;transform-box:fill-box;transform-origin:center}'
        '@keyframes youpulse{0%{transform:scale(1);opacity:1}100%{transform:scale(3.2);opacity:0}}'
        '.rocket{animation:flare 2.6s ease-in-out infinite}'
        '@keyframes flare{0%{opacity:0}15%{opacity:1}65%{opacity:.9}100%{opacity:0}}</style>'
        '<defs>'
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky_top}"/>'
        f'<stop offset="1" stop-color="{sky_bottom}"/></linearGradient>'
        '<linearGradient id="seaBack" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#10304f"/>'
        '<stop offset="1" stop-color="#0a2340"/></linearGradient>'
        '<linearGradient id="seaFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b2846"/>'
        '<stop offset="1" stop-color="#030b16"/></linearGradient>'
        '</defs>',
        '<rect width="900" height="200" fill="url(#sky)"/>',
        _stars(opacity=0.25 if dawn else 1.0),
        '<rect y="198" width="900" height="54" fill="url(#seaBack)"/>',
    ]
    if iceberg:
        parts.append(_iceberg())
    if rocket:
        parts.append(_rocket())
    if carpathia:
        parts.append(_carpathia())
    if not sunk:
        parts.append(f'<g transform="translate(0,{sink}) rotate({angle},{pivot},250)">{_ship_body(lights, marker)}</g>')
    # the sea in front of the ship hides whatever has gone under
    parts.append('<rect y="250" width="900" height="110" fill="url(#seaFront)" opacity=".94"/>')
    parts.append('<line x1="0" y1="250" x2="900" y2="250" stroke="#5c8bb0" stroke-width="1" opacity=".45"/>')
    if sunk:
        for x, y, w in [(430, 258, 9), (470, 262, 6), (515, 256, 11), (560, 263, 7), (600, 259, 5), (455, 268, 4)]:
            parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="2.5" rx="1" fill="#8a8172" opacity=".8"/>')
        parts.append('<ellipse cx="510" cy="258" rx="90" ry="6" fill="none" stroke="#7aa7c7" opacity=".35"/>')
        parts.append('<ellipse cx="510" cy="258" rx="140" ry="9" fill="none" stroke="#7aa7c7" opacity=".18"/>')
    parts.append(_lifeboats(boats))
    if label:
        parts.append(
            f'<text x="24" y="44" font-family="Playfair Display, Georgia, serif" font-size="30" '
            f'font-weight="700" fill="#f3ead3">{html.escape(label)}</text>'
            f'<text x="25" y="66" font-family="Georgia, serif" font-size="13" fill="#b9b2a2" '
            f'letter-spacing="1.5">{html.escape(date.upper())}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


# --------------------------------------------------------------------------- gauge

def odds_color(p: float) -> str:
    if p < 0.3:
        return RED
    if p < 0.5:
        return "#d9913c"
    if p < 0.7:
        return GOLD
    return TEAL


def gauge_svg(p: float) -> str:
    color = odds_color(p)
    pct = max(0.0, min(1.0, p)) * 100
    needle = -90 + 180 * p
    return f"""
<svg viewBox="0 0 260 160" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:340px;display:block;margin:auto">
<style>
 .g-val {{ stroke-dasharray: 100; stroke-dashoffset: 100; animation: gfill 1.6s cubic-bezier(.2,.8,.2,1) forwards; }}
 @keyframes gfill {{ to {{ stroke-dashoffset: {100 - pct:.2f}; }} }}
 .g-needle {{ transform-origin: 130px 135px; transform: rotate(-90deg); animation: gneedle 1.6s cubic-bezier(.2,.8,.2,1) forwards; }}
 @keyframes gneedle {{ to {{ transform: rotate({needle:.1f}deg); }} }}
</style>
<path d="M 30 135 A 100 100 0 0 1 230 135" fill="none" stroke="#24364d" stroke-width="20" stroke-linecap="round"/>
<path class="g-val" pathLength="100" d="M 30 135 A 100 100 0 0 1 230 135" fill="none" stroke="{color}" stroke-width="20" stroke-linecap="round"/>
<g class="g-needle"><line x1="130" y1="135" x2="130" y2="52" stroke="#f3ead3" stroke-width="3" stroke-linecap="round"/></g>
<circle cx="130" cy="135" r="7" fill="#f3ead3"/>
<text x="30" y="156" font-size="11" fill="#8f9bab" text-anchor="middle" font-family="Georgia,serif">0%</text>
<text x="230" y="156" font-size="11" fill="#8f9bab" text-anchor="middle" font-family="Georgia,serif">100%</text>
</svg>"""


# --------------------------------------------------------------------------- crowd

def crowd_svg(n_survive: int, total: int = 100, cols: int = 20) -> str:
    rows = (total + cols - 1) // cols
    w, h = 22, 34
    icons = []
    for i in range(total):
        r, c = divmod(i, cols)
        x, y = c * w + 11, r * h + 12
        saved = i < n_survive
        color = GOLD if saved else SLATE
        delay = i * 0.012
        icons.append(
            f'<g class="pp" style="animation-delay:{delay:.3f}s" transform="translate({x},{y})">'
            f'<circle cx="0" cy="0" r="4.6" fill="{color}"/>'
            f'<path d="M -6.5 19 L -6.5 10 Q -6.5 5.5 0 5.5 Q 6.5 5.5 6.5 10 L 6.5 19 Z" fill="{color}"/></g>'
        )
    return (
        f'<svg viewBox="0 0 {cols * w} {rows * h}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto">'
        '<style>.pp{opacity:0;animation:ppin .35s ease-out forwards}'
        '@keyframes ppin{from{opacity:0}to{opacity:1}}</style>'
        + "".join(icons) + "</svg>"
    )


# --------------------------------------------------------------------------- boarding pass

_CLASS_COLORS = {1: "#8c1c13", 2: "#1f5d3a", 3: "#23466b"}
_CLASS_WORDS = {1: "First", 2: "Second", 3: "Third"}
_DECKS = {1: "ABCDE", 2: "DEF", 3: "EFG"}


def _seed(p: dict) -> int:
    key = f"{p.get('name','')}-{p['pclass']}-{p['embarked']}-{p['age']}"
    return int(hashlib.md5(key.encode()).hexdigest()[:8], 16)


def cabin_for(p: dict) -> str:
    rng = random.Random(_seed(p))
    return f"{rng.choice(_DECKS[p['pclass']])}-{rng.randint(2, 160)}"


def ticket_no(p: dict) -> str:
    return str(100000 + _seed(p) % 280000)


def companions_text(p: dict) -> str:
    bits = []
    if p.get("spouse"):
        bits.append("spouse")
    for key, one, many in (("children", "child", "children"), ("parents", "parent", "parents"),
                           ("siblings", "sibling", "siblings")):
        n = p.get(key, 0)
        if n:
            bits.append(f"{n} {one if n == 1 else many}")
    return ", ".join(bits) if bits else "Alone"


def boarding_pass_html(p: dict, port: dict) -> str:
    color = _CLASS_COLORS[p["pclass"]]
    name = html.escape(p.get("display_name") or "Passenger")
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;800&family=Special+Elite&display=swap');
.bp {{ display:flex; background:#f3ead3; color:#2b2116; border-radius:12px; overflow:hidden;
      box-shadow:0 10px 30px rgba(0,0,0,.45); font-family:Georgia,serif; position:relative;
      background-image:radial-gradient(rgba(120,90,40,.10) 1px, transparent 1px); background-size:6px 6px; }}
.bp-main {{ flex:1; padding:18px 20px 16px; border-right:2px dashed #b9a77f; min-width:0 }}
.bp-top {{ display:flex; justify-content:space-between; align-items:baseline; gap:10px; border-bottom:3px double {color}; padding-bottom:6px; flex-wrap:wrap }}
.bp-line {{ font-family:'Playfair Display',Georgia,serif; font-weight:800; letter-spacing:3px; color:{color}; font-size:20px }}
.bp-voyage {{ font-size:11px; letter-spacing:1px; text-transform:uppercase; color:#6b5a3e }}
.bp-label {{ font-size:10px; letter-spacing:1.5px; text-transform:uppercase; color:#8a7652; margin-top:12px }}
.bp-name {{ font-family:'Special Elite','Courier New',monospace; font-size:24px; line-height:1.15; word-break:break-word }}
.bp-grid {{ display:grid; grid-template-columns:minmax(0,.8fr) minmax(0,1.3fr) minmax(0,.9fr); gap:10px 14px; margin-top:12px }}
.bp-grid label {{ display:block; font-size:9.5px; letter-spacing:1.4px; text-transform:uppercase; color:#8a7652 }}
.bp-grid b {{ font-family:'Special Elite','Courier New',monospace; font-weight:400; font-size:14.5px; overflow-wrap:anywhere }}
.bp-grid small {{ display:block; font-size:10px; color:#6b5a3e }}
.bp-stub {{ width:110px; background:{color}; color:#f3ead3; display:flex; flex-direction:column; align-items:center;
           justify-content:center; padding:12px 6px; text-align:center; gap:2px }}
.bp-num {{ font-family:'Playfair Display',Georgia,serif; font-size:54px; font-weight:800; line-height:1 }}
.bp-cls {{ font-size:10px; letter-spacing:3px }}
.bp-tno {{ font-family:'Special Elite',monospace; font-size:11px; margin-top:8px; opacity:.85 }}
.bp-stamp {{ margin-top:12px; transform:rotate(-8deg); border:1.5px solid #f3ead3; font-size:9px; letter-spacing:2px; padding:2px 6px; border-radius:3px; opacity:.7; font-weight:700 }}
@media (max-width:640px) {{ .bp-grid {{ grid-template-columns:repeat(2,minmax(0,1fr)) }} .bp-stub {{ width:78px }} .bp-num {{ font-size:40px }} }}
</style>
<div class="bp">
  <div class="bp-main">
    <div class="bp-top"><span class="bp-line">R.M.S. TITANIC</span><span class="bp-voyage">Maiden voyage · to New York</span></div>
    <div class="bp-label">Passenger</div>
    <div class="bp-name">{name}</div>
    <div class="bp-grid">
      <div><label>Class</label><b>{_CLASS_WORDS[p['pclass']]}</b></div>
      <div><label>Boarding at</label><b>{port['name']}</b><small>{port['date']}</small></div>
      <div><label>Cabin</label><b>{cabin_for(p)}</b></div>
      <div><label>Fare paid</label><b>£{p['fare']:.2f}</b></div>
      <div><label>Age</label><b>{int(p['age']) if p['age'] >= 1 else 'Infant'}</b></div>
      <div><label>Travelling with</label><b>{html.escape(companions_text(p))}</b></div>
    </div>
  </div>
  <div class="bp-stub"><div class="bp-num">{p['pclass']}</div><div class="bp-cls">CLASS</div>
    <div class="bp-tno">No. {ticket_no(p)}</div><div class="bp-stamp">SOUVENIR</div></div>
</div>"""
