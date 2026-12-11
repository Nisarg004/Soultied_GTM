"""Build the page a partner lands on from an invite link. One self-contained HTML file per variant.

The page holds no tracker and makes no request. It contains only the inviter's cleaned first name
and a proposed night. The partner's own browser converts that night to their time zone, so we never
need to know where they are.
"""
from __future__ import annotations

import base64
import html
import io
import re
from datetime import datetime, timedelta
from functools import lru_cache
from string import Template
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

from gtm.config import ROOT, brand, load_yaml, settings
from gtm.factory import clean_name
from gtm.links import safe_soultied_url, tag
from gtm.render.room_card import LOOKS, drawable, draw_scene


@lru_cache
def copy() -> dict[str, Any]:
    return load_yaml(ROOT / "doorway" / "copy.yaml")


def proposed_night(now: datetime, zone: str) -> datetime:
    """The next Friday evening in the inviter's own time that is at least `min_lead_hours` away."""
    cfg = settings()["doorway"]
    local = now.astimezone(ZoneInfo(zone))
    day = local.replace(hour=cfg["night_hour"], minute=0, second=0, microsecond=0)
    day += timedelta(days=(cfg["night_weekday"] - day.weekday()) % 7)
    while day - local < timedelta(hours=cfg["min_lead_hours"]):
        day += timedelta(days=7)
    return day


def variant_link(url: str | None, variant: str, draft_id: str) -> str:
    """The invite link, tagged with the variant and a draft ID. Anything off soultied.app falls back to home."""
    base = safe_soultied_url(url) or settings()["links"]["base"]
    parts = urlsplit(tag(base, "doorway", draft_id))
    query = [*parse_qsl(parts.query), ("v", variant)]
    return urlunsplit(parts._replace(query=urlencode(query)))


def scene_png(colourway: int) -> bytes:
    scene = draw_scene(118, LOOKS[colourway % len(LOOKS)])
    scene = scene.resize((scene.width * 4, scene.height * 4), resample=0)   # 0 = nearest, keeps the pixels crisp
    buffer = io.BytesIO()
    scene.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


@lru_cache
def _font_data_uri() -> str:
    return "data:font/ttf;base64," + base64.b64encode((ROOT / brand()["font"]).read_bytes()).decode()


def _day_text(night: datetime) -> str:
    hour = night.hour % 12 or 12
    suffix = "am" if night.hour < 12 else "pm"
    return f"{night.strftime('%A')} {night.day} {night.strftime('%B')}, {hour}:{night.minute:02d} {suffix} {night.tzname()}"


STYLE = Template("""
@font-face { font-family: 'Pixelify Sans'; src: url($font) format('truetype'); font-weight: 400 700; }
* { box-sizing: border-box; border-radius: 0; font-family: inherit; }
h1, .eyebrow { font-family: 'Pixelify Sans'; font-variant-ligatures: none; }
body { font-family: $body_font; -webkit-font-smoothing: antialiased; margin: 0; background: $paper; color: $ink; padding: 20px 14px 40px;
  text-rendering: optimizeLegibility; font-feature-settings: 'kern', 'liga'; font-kerning: normal; }
p, li { text-wrap: pretty; }
h1, h2 { text-wrap: balance; letter-spacing: .3px; }
strong, b { font-weight: 600; }
.card { max-width: 440px; margin: 0 auto; background: $paper_light; border: 4px solid $ink; box-shadow: 8px 8px 0 $cocoa; padding: 22px 20px; }
.eyebrow { color: $terracotta; font-size: 13px; letter-spacing: 3px; text-transform: uppercase; margin: 0 0 8px; }
h1 { font-size: 32px; line-height: 1.1; margin: 0 0 14px; }
.scene { display: block; width: 100%; height: auto; image-rendering: pixelated; border: 4px solid $ink; box-shadow: 5px 5px 0 $cocoa; margin: 0 0 18px; }
p { font-size: 17px; line-height: 1.6; margin: 0 0 14px; }
.plan { background: $paper; border: 3px solid $ink; padding: 12px 14px; margin: 0 0 16px; }
.plan .label { color: $cocoa; font-size: 14px; margin: 0 0 4px; }
.plan .when { font-size: 20px; margin: 0 0 6px; }
.plan .mine { color: $terracotta; margin: 0 0 6px; }
.plan .hint { font-size: 14px; color: $cocoa; margin: 0; }
.steps { margin: 0 0 16px; padding-left: 22px; }
.steps li { font-size: 16px; line-height: 1.4; margin-bottom: 8px; }
.btn { display: block; text-align: center; text-decoration: none; background: $terracotta; color: $paper_light; font-weight: 600; letter-spacing: .3px; font-size: 19px; padding: 12px 14px; border: 3px solid $ink; box-shadow: 4px 4px 0 $ink; margin: 0 0 12px; }
.btn:active { box-shadow: none; transform: translate(4px, 4px); }
.btn:focus-visible, .ghost:focus-visible { outline: 3px solid $starlight; outline-offset: 3px; }
.ghost { display: block; text-align: center; color: $ink; font-size: 16px; padding: 10px; border: 3px solid $ink; background: $paper; text-decoration: none; margin: 0 0 12px; }
.small { font-size: 14px; color: $cocoa; margin: 6px 0 0; }
.device { background: $butter; border: 3px solid $ink; padding: 10px 12px; font-size: 15px; margin: 0 0 14px; }
.site { max-width: 440px; margin: 0 auto 18px; display: flex; justify-content: space-between; align-items: center; gap: 12px; }
.wordmark { font-family: 'Pixelify Sans'; font-size: 24px; color: $ink; }
.tagline { font-size: 14px; color: $cocoa; }
/* On a laptop or desktop: a wide page, the room on the left and the invite on the right */
@media (min-width: 900px) {
  body { padding: 0 48px 48px; }
  .site { max-width: 1080px; margin: 0 auto 36px; padding: 16px 0; border-bottom: 2px solid $ink; }
  .wordmark { font-size: 22px; }
  .card { max-width: 1080px; background: none; border: none; box-shadow: none; padding: 0; }
  h1 { font-size: 36px; margin-bottom: 24px; }
  .cols { display: grid; grid-template-columns: 1.1fr 1fr; gap: 44px; align-items: start; }
  .cols.solo { grid-template-columns: minmax(0, 560px); }
  .scene { margin: 0; }
  p { font-size: 16.5px; }
  .text { max-width: 470px; }
  .plan .when { font-size: 18px; }
  .steps li { font-size: 15px; }
  .btn { font-size: 17px; padding: 12px 16px; }
}
""")

SCRIPT = """
(function () {
  var plan = document.getElementById('plan');
  if (plan) {
    var when = new Date(plan.getAttribute('data-night'));
    if (!isNaN(when)) {
      var fmt = new Intl.DateTimeFormat(undefined, { weekday: 'long', hour: 'numeric', minute: '2-digit' });
      var mine = document.getElementById('mine');
      mine.textContent = mine.getAttribute('data-template').replace('{local}', fmt.format(when));
      mine.hidden = false;
      var hour = when.getHours();
      document.getElementById('hint').hidden = !(hour >= LATE || hour < EARLY);
    }
  }
  var phone = window.matchMedia && window.matchMedia('(pointer: coarse) and (max-width: 820px)').matches;
  if (phone) { document.getElementById('device').hidden = false; }
})();
"""


def render(variant: str, *, name: str | None, colourway: int, invite_url: str | None,
           night: datetime, draft_id: str) -> str:
    """The full HTML of one variant. `name` is cleaned here, so a hostile name can't inject anything."""
    words, cfg = copy(), settings()["doorway"]
    if variant not in words["variants"]:
        raise ValueError(f"Unknown doorway variant {variant!r}")
    v = words["variants"][variant]
    inviter = clean_name(name, words["fallback_name"])
    if not drawable(inviter):
        inviter = words["fallback_name"]
    esc = html.escape
    join = esc(variant_link(invite_url, variant, draft_id), quote=True)
    fill = {"inviter": inviter}
    title = esc(v["heading"].format(**fill))

    top = f'<p class="eyebrow">{esc(words["eyebrow"])}</p><h1>{title}</h1>'
    art = ""
    if variant != "A":
        alt = esc(words["alt"].format(**fill), quote=True)
        scene = "data:image/png;base64," + base64.b64encode(scene_png(colourway)).decode()
        art = f'<div class="art"><img class="scene" alt="{alt}" src="{scene}"></div>'
    body = [f"<p>{esc(v['lead'])}</p>"]
    if "plan_label" in v:
        body.append(
            f'<div class="plan" id="plan" data-night="{esc(night.isoformat(), quote=True)}">'
            f'<p class="label">{esc(v["plan_label"].format(**fill))}</p>'
            f'<p class="when">{esc(_day_text(night))}</p>'
            f'<p class="mine" id="mine" hidden data-template="{esc(v["plan_mine"], quote=True)}"></p>'
            f'<p class="hint" id="hint" hidden>{esc(v["plan_hint"].format(**fill))}</p></div>')
    if "steps" in v:
        items = "".join(f"<li>{esc(s.format(**fill))}</li>" for s in v["steps"])
        body.append(f'<p class="label">{esc(v["steps_title"])}</p><ol class="steps">{items}</ol>')
    if "free_line" in v:
        body.append(f"<p>{esc(v['free_line'])}</p>")
    body.append(f'<p class="device" id="device" hidden>{esc(words["phone_note"])}</p>')
    body.append(f'<a class="btn" href="{join}">{esc(v["button"])}</a>')
    if "peek" in v:
        peek = esc(settings()["links"]["base"], quote=True)
        body.append(f'<a class="ghost" href="{peek}">{esc(v["peek"])}</a>')
    body.append(f'<p class="small">{esc(v["trust"])}</p>')

    og = words["og"]
    heading = og["title"].format(**fill) if variant != "A" else "Soultied"
    description = og["description"] if variant != "A" else "A home for two, however far apart."
    meta = (f'<meta property="og:title" content="{esc(heading, quote=True)}">'
            f'<meta property="og:description" content="{esc(description, quote=True)}">'
            f'<meta property="og:type" content="website">')
    if variant != "A":
        image = f"{cfg['og_base']}{esc(draft_id, quote=True)}.png"
        meta += (f'<meta property="og:image" content="{image}">'
                 f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                 f'<meta name="twitter:card" content="summary_large_image">')
    style = STYLE.substitute(font=_font_data_uri(), body_font=brand()["body_font"], **brand()["palette"])
    script = SCRIPT.replace("LATE", str(cfg["late_from"])).replace("EARLY", str(cfg["early_until"]))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title}</title>{meta}<style>{style}</style></head>'
            f'<body><header class="site"><span class="wordmark">Soultied</span>'
            f'<span class="tagline">{esc(words["site_tagline"])}</span></header>'
            f'<main class="card">{top}<div class="cols{"" if art else " solo"}">{art}'
            f'<div class="text">{"".join(body)}</div></div></main><script>{script}</script></body></html>')


def visible_text(page: str) -> str:
    """The words a person reads on the page, for the brand checks."""
    page = page.split("</style>", 1)[-1].split("<script>", 1)[0]
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))).strip()
