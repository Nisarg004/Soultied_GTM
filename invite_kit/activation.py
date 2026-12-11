"""Activation: after "Invite", the inviter shares one moment (movie night, a game, a letter...) to the app they pick.

Each moment has:
- a link that carries the moment (?act=<key>) and the app it went out on (src) and a draft id (d), so the
  founder can see which moment and which app bring partners in, without knowing who anyone is;
- a hook sticker: the moment's pixel art above a "tap" tag, made to sit on top of the link sticker in an
  Instagram or Snapchat story, still (PNG) and moving (GIF and WebP);
- a landing page the hook opens: that moment, in the room's own pixel art, with one button to take the seat.

The inviter shares everything from their own phone. Soultied never posts and never messages the partner.
"""
from __future__ import annotations

import base64
import html
import math
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from string import Template
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from PIL import Image, ImageDraw, ImageFilter

from doorway.page import STYLE as DOORWAY_STYLE
from doorway.page import _font_data_uri
from gtm.config import brand, settings
from gtm.links import safe_soultied_url, tag
from gtm.render.room_card import LOOKS, PIXEL, colour, draw_scene, font
from invite_kit.page import copy, inviter_name
from invite_kit.render import ART, SCENES, STICKER_ART, _on_white, canvas_on

# A pixel pointer: 1 is the ink outline, 2 the white fill. Drawn beside the tag to say "tap me".
POINTER = ("1000000", "1100000", "1210000", "1221000", "1222100", "1222210", "1222221",
           "1222111", "1212100", "1101210", "0001210", "0000110")


def cfg() -> dict:
    return settings()["activation"]


def activities() -> list[dict[str, Any]]:
    return copy()["activities"]


def activity(key: str) -> dict[str, Any]:
    for item in activities():
        if item["key"] == key:
            return item
    raise ValueError(f"Unknown activity {key!r}")


def channels() -> dict[str, str]:
    """App -> the `src` tag on its links."""
    return dict(cfg()["channels"])


def activity_link(invite_url: str | None, key: str, channel: str, draft_id: str) -> str:
    """The invite link for one moment on one app. Anything off soultied.app falls back to home."""
    activity(key)                                       # unknown moments fail loudly
    if channel not in channels():
        raise ValueError(f"Unknown channel {channel!r}")
    base = safe_soultied_url(invite_url) or settings()["links"]["base"]
    parts = urlsplit(base)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != cfg()["link_param"]]
    with_act = urlunsplit(parts._replace(query=urlencode([*query, (cfg()["link_param"], key)])))
    return tag(with_act, channels()[channel], f"{draft_id}-{key}-{channel}")


def page_link(invite_url: str | None, key: str, draft_id: str) -> str:
    """The landing page's own button link before the page reads where it was opened from."""
    base = safe_soultied_url(invite_url) or settings()["links"]["base"]
    parts = urlsplit(base)
    with_act = urlunsplit(parts._replace(query=urlencode([(cfg()["link_param"], key)])))
    return tag(with_act, settings()["invite_kit"]["link_src"], f"{draft_id}-{key}")


# ---------- hook stickers ----------

def _art(kind: str, colourway: int) -> Image.Image:
    look, partner = LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)]
    art = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
    ART[kind](canvas_on(art), look, partner, 0)
    return art


def _pointer(draw: ImageDraw.ImageDraw, x: int, y: int, block: int) -> None:
    fills = {"1": colour("ink"), "2": colour("paper_light")}
    for r, row in enumerate(POINTER):
        for c, cell in enumerate(row):
            if cell in fills:
                draw.rectangle([x + c * block, y + r * block, x + (c + 1) * block - 1, y + (r + 1) * block - 1],
                               fill=fills[cell])


def hook_sticker(kind: str, hook: str, colourway: int, frame: int = 0, art: Image.Image | None = None) -> Image.Image:
    """The moment's art above a terracotta "tap" tag, with a pointer that bobs on the moving version.
    `art` replaces the drawing for `kind`, for pictures drawn elsewhere (the prototype's games)."""
    size = cfg()["hook_px"]
    unit = size // STICKER_ART                          # screen pixels per art pixel
    bob = round(cfg()["hook_bounce"] * math.sin(2 * math.pi * frame / cfg()["hook_frames"])) * unit if frame else 0
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    art = (art if art is not None else _art(kind, colourway)).resize((size * 3 // 4, size * 3 // 4), Image.Resampling.NEAREST)
    image.alpha_composite(art, ((size - art.width) // 2, 0))
    draw = ImageDraw.Draw(image)
    face, text_size = font(54, "Bold"), 54
    while draw.textlength(hook, font=face) > size - 150:
        text_size -= 4
        face = font(text_size, "Bold")
    top, bottom, left, right = size - 150, size - 58, 34, size - 34
    shadow = 3 * unit
    draw.rectangle([left + shadow, top + shadow, right + shadow, bottom + shadow], fill=colour("ink"))
    draw.rectangle([left, top, right, bottom], fill=colour("terracotta"), outline=colour("ink"), width=2 * unit)
    draw.text(((left + right) / 2, (top + bottom) / 2), hook, font=face, fill=colour("paper_light"), anchor="mm")
    _pointer(draw, right - 18 * unit // 2, bottom - 4 * unit + bob, unit + unit // 2)
    edge = image.getchannel("A").filter(ImageFilter.MaxFilter(settings()["invite_kit"]["sticker_outline"] * 2 + 1))
    out = Image.new("RGBA", image.size, (255, 255, 255, 0))
    out.paste(Image.new("RGBA", image.size, (255, 255, 255, 255)), mask=edge)
    out.alpha_composite(image)
    return out


def write_hooks(colourway: int, folder: Path) -> dict[str, Path]:
    """Per moment: hook-<key>.png (still), hook-<key>.webp (moving, for stickers) and hook-<key>.gif (moving)."""
    folder.mkdir(parents=True, exist_ok=True)
    out: dict[str, Path] = {}
    for item in activities():
        key, kind, words = item["key"], item["art"], item["hook"]
        still = folder / f"hook-{key}.png"
        hook_sticker(kind, words, colourway).save(still)
        frames = [hook_sticker(kind, words, colourway, f) for f in range(1, cfg()["hook_frames"] + 1)]
        frames[0].save(folder / f"hook-{key}.webp", "WEBP", save_all=True, append_images=frames[1:],
                       duration=cfg()["hook_frame_ms"], loop=0, quality=70, method=2)
        moving = [_on_white(f) for f in frames]
        moving[0].save(folder / f"hook-{key}.gif", save_all=True, append_images=moving[1:],
                       duration=cfg()["hook_frame_ms"], loop=0, disposal=2)
        out[key] = still
    return out


# ---------- landing pages ----------

def scene(key: str, colourway: int) -> Image.Image:
    look, partner = LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)]
    name = activity(key)["scene"]
    image = draw_scene(cfg()["scene_height"], look) if name == "room" else SCENES[name](look, partner)
    return image.resize((image.width * PIXEL, image.height * PIXEL), Image.Resampling.NEAREST)


EXTRA = Template("""
.art { position: relative; }
.from { position: relative; background: $paper_light; border: 3px solid $ink; box-shadow: 5px 5px 0 $cocoa; padding: 12px 14px; margin: 22px 0 0; }
.from::before { content: ''; position: absolute; left: 26px; top: -14px; border: 7px solid transparent; border-bottom-color: $ink; }
.from p { margin: 0; font-size: 15.5px; }
.from .who { font-family: 'Pixelify Sans'; color: $terracotta; font-size: 14px; margin-bottom: 4px; }
.tip { background: $butter; border: 3px solid $ink; padding: 10px 12px; font-size: 14.5px; margin: 0 0 16px; }
.more { margin: 44px 0 0; padding-top: 26px; border-top: 2px solid $ink; }
.more h2 { font-family: 'Pixelify Sans'; font-size: 22px; margin: 0 0 16px; }
.hooks { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 14px; }
.hooks a { display: block; text-decoration: none; color: $ink; background: $paper; border: 3px solid $ink; padding: 10px; text-align: center; font-size: 14px; font-weight: 600;
  transition: transform .15s ease, box-shadow .15s ease; }
.hooks a:hover, .hooks a:focus-visible { transform: translate(-3px, -3px); box-shadow: 6px 6px 0 $cocoa; outline: none; }
.hooks img { width: 100%; display: block; image-rendering: pixelated; margin-bottom: 6px; }
""")

SCRIPT = """
(function () {
  // Keep where the page was opened from (src and d) on the button, so the founder can count it.
  var here = new URLSearchParams(location.search), btn = document.getElementById('join');
  if (btn && here.get('src') && here.get('d')) {
    var url = new URL(btn.href);
    url.searchParams.set('src', here.get('src'));
    url.searchParams.set('d', here.get('d'));
    btn.href = url.toString();
  }
})();
"""


def render_page(key: str, *, name: str | None, invite_url: str | None, draft_id: str, colourway: int,
                files: dict[str, str]) -> str:
    """One moment's landing page. `files` maps hook-<key> to the hook sticker beside the page and
    activity-<key> to the other moments' pages. The scene is inlined, so the page stands alone."""
    item, words, esc = activity(key), copy()["activation"], html.escape
    inviter = inviter_name(name)
    fill = {"inviter": inviter}
    page = item["page"]
    title = esc(page["heading"].format(**fill))
    buffer = BytesIO()
    scene(key, colourway).save(buffer, "PNG")
    picture = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
    alt = esc(f"{item['label']} in {inviter}'s pixel room, with the seat beside {inviter} kept free", quote=True)
    steps = "".join(f"<li>{esc(s.format(**fill))}</li>" for s in page["steps"])
    tip = f'<p class="tip">{esc(page["tip"])}</p>' if page.get("tip") else ""
    others = "".join(
        f'<a href="{esc(files["activity-" + o["key"]], quote=True)}">'
        f'<img alt="" src="{esc(files["hook-" + o["key"]], quote=True)}">{esc(o["label"])}</a>'
        for o in activities() if o["key"] != key)
    join = esc(page_link(invite_url, key, draft_id), quote=True)
    body = (
        f'<header class="site"><span class="wordmark">Soultied</span>'
        f'<span class="tagline">{esc(copy_doorway()["site_tagline"])}</span></header>'
        f'<main class="card"><p class="eyebrow">{esc(page["eyebrow"].format(**fill))}</p><h1>{title}</h1>'
        f'<div class="cols"><div class="art"><img class="scene" alt="{alt}" src="{picture}">'
        f'<div class="from"><p class="who">{esc(inviter)}</p><p>{esc(item["note"])}</p></div></div>'
        f'<div class="text"><p>{esc(page["lead"].format(**fill))}</p><ol class="steps">{steps}</ol>{tip}'
        f'<a class="btn" id="join" href="{join}">{esc(page["button"])}</a>'
        f'<p class="small">{esc(words["free"])}</p></div></div>'
        f'<section class="more"><h2>{esc(words["more"])}</h2><div class="hooks">{others}</div></section></main>')
    palette = brand()["palette"]
    style = (DOORWAY_STYLE.substitute(font=_font_data_uri(), body_font=brand()["body_font"], **palette)
             + EXTRA.substitute(**palette))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title}</title><meta property="og:title" content="{title}">'
            f'<style>{style}</style></head><body>{body}<script>{SCRIPT}</script></body></html>')


@lru_cache
def copy_doorway() -> dict[str, Any]:
    from doorway.page import copy as doorway_copy
    return doorway_copy()


def write_pages(*, name: str | None, invite_url: str | None, draft_id: str, colourway: int,
                folder: Path) -> dict[str, Path]:
    files = {f"hook-{a['key']}": f"hook-{a['key']}.gif" for a in activities()}
    files |= {f"activity-{a['key']}": f"activity-{a['key']}.html" for a in activities()}
    out = {}
    for item in activities():
        path = folder / f"activity-{item['key']}.html"
        path.write_text(render_page(item["key"], name=name, invite_url=invite_url, draft_id=draft_id,
                                    colourway=colourway, files=files), encoding="utf-8")
        out[item["key"]] = path
    return out


def share_rows(invite_url: str | None, draft_id: str) -> list[dict[str, Any]]:
    """Per moment, the link for each app, ready for the kit page and the walkthrough."""
    return [{**item, "links": {ch: activity_link(invite_url, item["key"], ch, draft_id) for ch in channels()}}
            for item in activities()]
