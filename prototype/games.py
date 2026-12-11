"""The games in Soultied, as invites: for each game a pixel drawing, a hook sticker (still and moving),
a square card for chats and a link per app, in the same style as the moments in the invite kit.

The words live in prototype/soultied_app.yaml (activation_demo.games). Nothing here names a person
except the inviter's first name on the card, and that is the fictional demo couple.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from PIL import Image, ImageColor, ImageDraw

from gtm.config import settings
from gtm.links import safe_soultied_url, tag
from gtm.render.room_card import BORDER, PIXEL, SHADOW, Canvas, colour, font, mix
from invite_kit.activation import channels, hook_sticker
from invite_kit.render import STICKER_ART, _bitmap, _disc, _heart, _on_white, canvas_on

STONE = ("0011100", "0111110", "1111111", "1111111", "0111110")
BOLT = ("00011", "00110", "01100", "11111", "00110", "01100", "11000")


def _c(name: str):
    return colour(name)


# ---------- drawings, on the 128 x 128 sticker grid ----------

def _tug(c: Canvas) -> None:
    ink = _c("ink")
    for x in range(10, 118, 6):                                        # a twisted rope
        c.box(x, 62 + (x // 6) % 2, 6, 6, mix(_c("butter"), _c("cocoa"), 0.35))
        c.box(x, 62 + (x // 6) % 2, 1, 6, ink)
    c.box(10, 61, 108, 1, ink); c.box(10, 69, 108, 1, ink)
    for x in (14, 104):                                                # two hands holding on
        c.outlined(x, 54, 12, 22, _c("paper_light"), ink)
        for k in range(3):
            c.box(x + 2, 59 + k * 5, 8, 1, mix(_c("paper"), ink, 0.3))
    c.box(63, 40, 2, 24, ink)                                          # a little flag in the middle
    _heart(c, 64, 34, 2)
    c.box(64, 74, 1, 12, ink); c.box(40, 88, 48, 2, _c("terracotta"))  # the line on the ground


def _quick(c: Canvas) -> None:
    ink = _c("ink")
    _disc(c, 64, 60, 36, ink)
    _disc(c, 64, 60, 32, _c("paper_light"))
    c.outlined(58, 16, 12, 8, _c("terracotta"), ink)                   # the stopwatch button
    for a in range(12):
        x, y = 64 + 27 * math.cos(a * math.pi / 6), 60 + 27 * math.sin(a * math.pi / 6)
        c.box(int(x) - 1, int(y) - 1, 3, 3, mix(_c("paper"), ink, 0.35))
    _bitmap(c, BOLT, 52, 40, 5, _c("butter"))


def _rps(c: Canvas) -> None:
    ink = _c("ink")
    _bitmap(c, STONE, 8, 58, 5, mix(_c("paper"), _c("cocoa"), 0.45))  # stone
    c.outlined(48, 40, 30, 38, _c("paper_light"), ink)                 # paper
    for k in range(4):
        c.box(53, 48 + k * 7, 20 - (k % 2) * 6, 2, mix(_c("paper"), ink, 0.3))
    for dx, dy in ((0, 0), (12, 0)):                                   # scissors: two loops and blades
        _disc(c, 94 + dx, 78 + dy, 6, ink)
        _disc(c, 94 + dx, 78 + dy, 3, _c("paper_light"))
    for k in range(18):
        c.box(96 + k // 2, 70 - k * 2, 3, 3, _c("starlight"))
        c.box(104 - k // 2, 70 - k * 2, 3, 3, mix(_c("starlight"), _c("paper_light"), 0.3))


def _doodle(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(16, 22, 74, 74, _c("paper_light"), ink)                 # a sheet with a scribbled heart
    pts = [(53, 44), (46, 36), (36, 38), (32, 48), (38, 60), (53, 74), (68, 60), (74, 48), (70, 38), (60, 36), (53, 44)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for t in range(9):
            c.box(int(x0 + (x1 - x0) * t / 8), int(y0 + (y1 - y0) * t / 8), 3, 3, _c("terracotta"))
    for k in range(16):                                                # a pencil, tip on the page
        c.box(84 + k * 2, 88 - k * 3, 7, 7, ink)
    for k in range(15):
        c.box(85 + k * 2, 88 - k * 3, 5, 5, _c("butter"))
    c.box(84, 88, 4, 4, _c("cocoa"))
    c.outlined(110, 40, 8, 8, _c("terracotta"), ink)


def _coasters(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(8, 70, 112, 14, _c("cocoa"), ink)                       # the table edge
    for i, (x, name) in enumerate(((30, "terracotta"), (62, "sage"), (94, "butter"))):
        _disc(c, x, 58, 13, ink)
        _disc(c, x, 58, 11, _c(name))
        _disc(c, x, 58, 5, mix(_c(name), _c("paper_light"), 0.4))
        for k in range(3):                                             # slide lines
            c.box(x - 26 - k * 2, 52 + k * 5, 8, 1, mix(_c("paper"), ink, 0.25))
    _heart(c, 64, 30, 2)


def _kitchen(c: Canvas) -> None:
    ink = _c("ink")
    _disc(c, 56, 64, 30, ink)                                          # a pan with an egg
    _disc(c, 56, 64, 27, _c("starlight"))
    c.outlined(84, 60, 36, 9, _c("cocoa"), ink)
    _disc(c, 56, 64, 15, _c("paper_light"))
    _disc(c, 58, 62, 6, _c("butter"))
    for k in range(3):                                                 # three wisps of steam
        for y in range(16):
            c.box(42 + k * 14 + int(2.5 * math.sin(y / 2.4 + k)), 16 + y, 2, 1, _c("paper_light"))


def _fireflies(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(38, 18, 52, 10, _c("cocoa"), ink)                       # lid
    c.outlined(32, 28, 64, 74, mix(_c("starlight"), _c("sage"), 0.25), ink)
    for x, y in ((48, 50), (72, 44), (60, 70), (80, 82), (44, 86)):
        c.glow(x, y, 9, _c("butter"), 0.7)
        c.box(x - 2, y - 2, 4, 4, _c("butter"))
    c.box(40, 34, 3, 50, mix(_c("paper_light"), _c("starlight"), 0.4))  # shine on the glass


def _boats(c: Canvas) -> None:
    ink = _c("ink")
    for x in range(0, 128):                                            # waves
        y = 84 + int(3 * math.sin(x / 7))
        c.box(x, y, 1, 128 - y - 20, mix(_c("starlight"), _c("sage"), 0.4))
        c.box(x, y, 1, 2, _c("paper_light"))
    hull = [(30, 70), (98, 70), (86, 84), (42, 84)]
    for y in range(70, 85):                                            # a folded paper boat
        t = (y - 70) / 14
        x0, x1 = int(30 + 12 * t), int(98 - 12 * t)
        c.box(x0, y, x1 - x0, 1, _c("paper_light"))
    c.box(30, 70, 68, 1, ink); c.box(42, 84, 44, 1, ink)
    for y in range(36, 70):
        half = (y - 36) * 20 // 34
        c.box(64 - half, y, 2 * half + 1, 1, mix(_c("paper_light"), _c("paper"), 0.4))
        c.box(64 - half, y, 1, 1, ink); c.box(64 + half, y, 1, 1, ink)
    _heart(c, 64, 60, 1)


def _noughts(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(16, 16, 96, 96, _c("paper_light"), ink)
    for i in (1, 2):
        c.box(16 + i * 32, 22, 2, 84, ink)
        c.box(22, 16 + i * 32, 84, 2, ink)
    for gx, gy in ((0, 0), (1, 1), (2, 2)):
        _heart(c, 32 + gx * 32, 32 + gy * 32, 2)
    for gx, gy in ((2, 0), (0, 2)):
        _disc(c, 32 + gx * 32, 32 + gy * 32, 10, _c("starlight"))
        _disc(c, 32 + gx * 32, 32 + gy * 32, 5, _c("paper_light"))


def _fence(c: Canvas) -> None:
    ink = _c("ink")
    c.box(0, 96, 128, 20, mix(_c("sage"), ink, 0.25))                  # grass
    for x in range(14, 116, 18):                                       # pickets
        c.outlined(x, 50, 10, 46, _c("paper_light"), ink)
        c.box(x + 2, 46, 6, 4, _c("paper_light")); c.box(x + 3, 44, 4, 2, _c("paper_light"))
    c.outlined(8, 60, 112, 6, _c("paper"), ink); c.outlined(8, 80, 112, 6, _c("paper"), ink)
    for x, name in ((30, "terracotta"), (66, "butter"), (100, "terracotta")):   # flowers in front
        c.box(x, 98, 2, 12, mix(_c("sage"), ink, 0.4))
        _disc(c, x + 1, 96, 5, ink); _disc(c, x + 1, 96, 4, _c(name)); c.box(x, 95, 3, 3, _c("butter") if name != "butter" else _c("cocoa"))


def _lanterns(c: Canvas) -> None:
    ink = _c("ink")
    for cx, cy, s in ((42, 40, 1.0), (86, 62, 0.8), (54, 92, 0.6)):
        w, h = int(30 * s), int(36 * s)
        c.outlined(cx - w // 2, cy - h // 2, w, h, _c("terracotta"), ink)
        c.box(cx - w // 2 + 3, cy - h // 2 + 3, w - 6, h - 6, _c("butter"))
        c.box(cx - w // 2, cy - h // 2 - 3, w, 3, ink); c.box(cx - w // 2, cy + h // 2, w, 3, ink)
        c.box(cx - 1, cy + h // 2 + 3, 2, 5, _c("butter"))
        for dx, dy in ((-w // 2 - 6, -4), (w // 2 + 4, 2), (0, -h // 2 - 8)):     # a few sparks instead of a glow
            c.box(cx + dx, cy + dy, 2, 2, _c("butter"))


def _ludo(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(14, 14, 100, 100, _c("paper_light"), ink)
    for (x, y, name) in ((14, 14, "terracotta"), (78, 14, "sage"), (14, 78, "butter"), (78, 78, "starlight")):
        c.outlined(x, y, 36, 36, _c(name), ink)
        _disc(c, x + 18, y + 18, 9, _c("paper_light"))
    c.outlined(50, 50, 28, 28, _c("paper"), ink)
    c.outlined(52, 52, 24, 24, _c("paper_light"), ink)                 # the die, showing six
    for dx in (58, 69):
        for dy in (56, 63, 70):
            c.box(dx, dy, 3, 3, ink)


def _chess(c: Canvas) -> None:
    ink = _c("ink")
    for gx in range(4):                                                # a corner of the board
        for gy in range(2):
            c.box(16 + gx * 24, 92 + gy * 12, 24, 12, _c("paper_light") if (gx + gy) % 2 else _c("cocoa"))
    c.box(16, 91, 96, 1, ink)
    knight = ("0011100", "0111110", "1110110", "1111110", "0011110", "0111110", "0111110", "1111111", "1111111")
    from invite_kit.render import _bitmap as bm
    bm(c, knight, 44, 18, 8, _c("paper_light"))
    c.box(68, 34, 4, 4, ink)                                           # the knight's eye


def _carrom(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(12, 12, 104, 104, _c("cocoa"), ink)
    c.box(20, 20, 88, 88, mix(_c("butter"), _c("paper"), 0.5))
    for x, y in ((22, 22), (98, 22), (22, 98), (98, 98)):              # pockets
        _disc(c, x + 4, y + 4, 6, ink)
    _disc(c, 64, 64, 18, mix(_c("terracotta"), _c("paper"), 0.5))
    for i, name in enumerate(("paper_light", "ink", "paper_light", "ink", "paper_light", "ink")):
        a = i * math.pi / 3
        _disc(c, 64 + int(11 * math.cos(a)), 64 + int(11 * math.sin(a)), 4, _c(name) if name != "ink" else mix(ink, _c("cocoa"), 0.3))
    _disc(c, 64, 64, 4, _c("terracotta"))                              # the queen
    _disc(c, 64, 96, 6, _c("starlight")); _disc(c, 64, 96, 3, _c("paper_light"))   # the striker


def _escape(c: Canvas) -> None:
    ink = _c("ink")
    c.outlined(36, 14, 56, 100, _c("cocoa"), ink)
    c.outlined(42, 20, 44, 94, mix(ink, _c("cocoa"), 0.35), ink)
    c.box(46, 24, 36, 86, mix(ink, _c("starlight"), 0.3))
    c.box(74, 64, 5, 5, _c("butter"))                                  # the handle
    c.box(46, 108, 36, 2, _c("butter"))                                # light under the door
    for x, y in ((22, 30), (104, 46), (16, 86), (110, 92)):
        c.box(x, y, 3, 3, _c("paper_light"))


DRAW = {"tug": _tug, "quick": _quick, "rps": _rps, "doodle": _doodle, "coasters": _coasters,
        "kitchen": _kitchen, "fireflies": _fireflies, "boats": _boats, "noughts": _noughts,
        "fence": _fence, "lanterns": _lanterns, "ludo": _ludo, "chess": _chess, "carrom": _carrom, "escape": _escape}
SKY = {"live": "terracotta", "anytime": "sage"}


# ---------- watch: one TV, a different thing on its screen ----------

GHOST = ("0011100", "0111110", "1101011", "1111111", "1111111", "1111111", "1010101")


def _tv(c: Canvas, screen: str = "ink") -> tuple[int, int, int, int]:
    """A pixel TV on little legs; returns the screen box (x, y, w, h) to draw on."""
    ink = _c("ink")
    c.box(40, 100, 6, 12, ink); c.box(82, 100, 6, 12, ink)               # legs
    c.box(52, 4, 3, 14, ink); c.box(73, 4, 3, 14, ink)                  # aerial
    c.outlined(14, 16, 100, 86, _c("cocoa"), ink)
    c.box(20, 22, 76, 74, ink)
    c.box(22, 24, 72, 70, _c(screen) if screen != "ink" else mix(ink, _c("starlight"), 0.5))
    for y in (34, 46, 58):                                              # speaker grille
        c.box(100, y, 8, 3, mix(_c("cocoa"), ink, 0.5))
    _disc(c, 104, 80, 4, _c("butter"))                                  # the knob
    return 22, 24, 72, 70


def _cosy(c: Canvas) -> None:
    x, y, w, h = _tv(c, "starlight")
    c.box(x, y + 46, w, 24, mix(_c("sage"), _c("ink"), 0.35))           # hills at dusk
    _disc(c, x + 50, y + 22, 9, _c("butter"))                           # a low sun
    c.outlined(x + 12, y + 32, 18, 16, _c("paper_light"), _c("ink")); c.box(x + 18, y + 40, 6, 8, _c("terracotta"))   # a cottage
    c.box(x + 10, y + 28, 22, 4, _c("terracotta"))
    _popcorn(c, 92, 84)


def _popcorn(c: Canvas, cx: int, cy: int, k: int = 1) -> None:
    ink = _c("ink")
    c.outlined(cx - 12 * k, cy, 24 * k, 26 * k, _c("paper_light"), ink)
    for i in range(3):
        c.box(cx - 9 * k + i * 7 * k, cy + 2, 3 * k, 23 * k, _c("terracotta"))
    for dx, dy in ((-10, -4), (-3, -7), (4, -5), (10, -3), (-6, -1), (2, -1), (8, 0)):
        _disc(c, cx + dx * k, cy + dy * k, 4 * k, ink); _disc(c, cx + dx * k, cy + dy * k, 3 * k, _c("paper_light"))


def _scary(c: Canvas) -> None:
    x, y, w, h = _tv(c)
    _bitmap(c, GHOST, x + 18, y + 10, 5, _c("paper_light"))
    c.box(x + 28, y + 26, 4, 4, _c("ink")); c.box(x + 40, y + 26, 4, 4, _c("ink"))
    for sx, sy in ((x + 6, y + 6), (x + 62, y + 12), (x + 58, y + 56)):
        c.box(sx, sy, 2, 2, _c("paper_light"))


def _cry(c: Canvas) -> None:
    x, y, w, h = _tv(c, "terracotta")
    _heart(c, x + w // 2, y + 26, 3)
    c.box(x + 52, y + 44, 4, 6, _c("starlight")); c.box(x + 53, y + 50, 2, 3, _c("starlight"))   # one tear
    ink = _c("ink")
    c.outlined(78, 86, 34, 22, _c("paper_light"), ink)                  # a tissue box
    c.box(82, 90, 26, 4, _c("starlight"))
    c.outlined(88, 74, 12, 14, _c("paper_light"), ink)


def _series(c: Canvas) -> None:
    x, y, w, h = _tv(c)
    for i in range(14):                                                  # a big play button
        c.box(x + 26 + i, y + 14 + i, 2, 30 - 2 * i, _c("paper_light"))
    c.box(x + 8, y + 54, w - 16, 4, mix(_c("paper_light"), _c("ink"), 0.6))
    c.box(x + 8, y + 54, (w - 16) * 2 // 3, 4, _c("terracotta"))         # most of the way through
    for i in range(4):                                                   # episode dots
        c.box(x + 22 + i * 8, y + 62, 4, 4, _c("butter") if i < 3 else mix(_c("paper_light"), _c("ink"), 0.5))


def _match(c: Canvas) -> None:
    x, y, w, h = _tv(c, "sage")
    c.box(x, y, w, 22, _c("starlight"))
    c.box(x + 22, y + 22, 28, h - 22, mix(_c("butter"), _c("sage"), 0.5))   # the pitch
    for i in range(3):
        c.box(x + 28 + i * 7, y + 30, 3, 22, _c("paper_light"))         # stumps
    c.box(x + 26, y + 28, 22, 2, _c("paper_light"))
    _disc(c, x + 58, y + 38, 4, _c("terracotta")); c.box(x + 57, y + 36, 2, 5, _c("paper_light"))   # the ball


def _link(c: Canvas) -> None:
    x, y, w, h = _tv(c, "starlight")
    c.box(x + 6, y + 6, w - 12, 10, _c("paper_light"))                 # a link bar
    for i in range(3):
        c.box(x + 10 + i * 5, y + 9, 3, 3, _c("terracotta"))
    c.box(x + 28, y + 10, 30, 2, mix(_c("paper_light"), _c("ink"), 0.5))
    for i in range(12):                                                  # play
        c.box(x + 28 + i, y + 26 + i, 2, 26 - 2 * i, _c("paper_light"))
    c.box(x + 8, y + 60, w - 16, 3, _c("butter"))


WATCH_DRAW = {"cosy": _cosy, "scary": _scary, "cry": _cry, "series": _series, "match": _match, "link": _link}


def art(key: str, draw: dict | None = None) -> Image.Image:
    image = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
    (draw or DRAW)[key](canvas_on(image))
    return image


# ---------- the card for chats ----------

def _fit(draw: ImageDraw.ImageDraw, text: str, size: int, weight: str, width: int):
    face = font(size, weight)
    while draw.textlength(text, font=face) > width and size > 20:
        size -= 4
        face = font(size, weight)
    return face


def card(game: dict, inviter: str, draw: dict | None = None, picture: Image.Image | None = None) -> Image.Image:
    """A square card: the game on a table in its own colour, then its name and one line."""
    width = settings()["invite_kit"]["card_px"]
    ink = _c("ink")
    scene = Canvas(160, 118, ImageColor.getrgb(game["tint"]))
    scene.box(0, 92, 160, 26, _c("cocoa"))
    scene.box(0, 92, 160, 2, ink)
    scene.glow(80, 54, 56, _c("butter"), 0.25)
    picture = picture if picture is not None else art(game["key"], draw)
    box = picture.getbbox()
    picture = picture.crop(box)
    if picture.height > 96:
        picture = picture.resize((picture.width * 96 // picture.height, 96), Image.Resampling.NEAREST)
    scene.image.paste(picture, ((160 - picture.width) // 2, 98 - picture.height), picture)
    pic = scene.image.resize((160 * PIXEL, 118 * PIXEL), Image.Resampling.NEAREST)
    out = Image.new("RGB", (width, width), _c("paper"))
    draw = ImageDraw.Draw(out)
    x, y = (width - pic.width) // 2, 60
    frame = (x - BORDER, y - BORDER, x + pic.width + BORDER - 1, y + pic.height + BORDER - 1)
    draw.rectangle([v + SHADOW for v in frame], fill=_c("cocoa"))
    draw.rectangle(frame, fill=ink)
    out.paste(pic, (x, y))
    base = y + pic.height
    for text, size, fill, weight, at in ((game["name"], 72, ink, "Bold", 70), (game["line"].format(inviter=inviter), 46, _c("terracotta"), "Medium", 150),
                                         ("soultied.app", 34, _c("cocoa"), "Regular", 216)):
        draw.text((width / 2, base + at), text, font=_fit(draw, text, size, weight, width - 120), fill=fill, anchor="mm")
    return out


# ---------- links ----------

def game_link(invite_url: str, key: str, channel: str, draft_id: str, prefix: str = "game") -> str:
    """The invite link for one game on one app: ?act=game-<key>, tagged with the app it went out on."""
    cfg = settings()["activation"]
    base = safe_soultied_url(invite_url) or settings()["links"]["base"]
    parts = urlsplit(base)
    query = [(k, v) for k, v in parse_qsl(parts.query) if k != cfg["link_param"]]
    with_act = urlunsplit(parts._replace(query=urlencode([*query, (cfg["link_param"], f"{prefix}-{key}")])))
    return tag(with_act, channels()[channel], f"{draft_id}-{prefix}-{key}-{channel}")


# ---------- write everything ----------

def write_games(games: list[dict], *, inviter: str, invite_url: str, draft_id: str, colourway: int, folder: Path,
                prefix: str = "game") -> list[dict[str, Any]]:
    """Games (prefix "game") or things to watch together (prefix "watch"): same pictures, cards and links."""
    act = settings()["activation"]
    folder.mkdir(parents=True, exist_ok=True)
    draw = WATCH_DRAW if prefix == "watch" else DRAW
    out = []
    for g in games:
        key, drawing = g["key"], art(g["key"], draw)
        stem = folder / f"hook-{prefix}-{key}"
        hook_sticker("", g["hook"], colourway, art=drawing).save(f"{stem}.png")
        frames = [hook_sticker("", g["hook"], colourway, f, art=drawing) for f in range(1, act["hook_frames"] + 1)]
        frames[0].save(f"{stem}.webp", "WEBP", save_all=True, append_images=frames[1:], duration=act["hook_frame_ms"], loop=0, quality=70, method=2)
        moving = [_on_white(f).quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
        moving[0].save(f"{stem}.gif", save_all=True, append_images=moving[1:], duration=act["hook_frame_ms"], loop=0, disposal=2)
        card(g, inviter, draw).save(folder / f"card-{prefix}-{key}-square.png")
        rel = f"generated/kit/{folder.name}" if folder.name != "kit" else "generated/kit"
        out.append({"key": f"{prefix}-{key}", "game": key, "label": g["name"], "mode": g["mode"], "icon": g["icon"], "tint": g["tint"], "plus": bool(g.get("plus")), "kind": prefix,
                    "hook": g["hook"], "note": g["note"], "button": g["button"], "heading": g["heading"].format(inviter=inviter),
                    "line": g["line"].format(inviter=inviter),
                    "hook_png": f"{rel}/hook-{prefix}-{key}.png", "hook_gif": f"{rel}/hook-{prefix}-{key}.gif", "hook_webp": f"{rel}/hook-{prefix}-{key}.webp",
                    "square": f"{rel}/card-{prefix}-{key}-square.png", "story": f"{rel}/card-{prefix}-{key}-square.png",
                    "links": {ch: game_link(invite_url, key, ch, draft_id, prefix) for ch in channels()}})
    return out


# ---------- game stickers: a little trash talk for game invites ----------
# Same look as the kit's stickers (pixel art, a caption, a white sticker edge), and they all move.

PIPS = {1: ((1, 1),), 2: ((0, 0), (2, 2)), 3: ((0, 0), (1, 1), (2, 2)), 4: ((0, 0), (2, 0), (0, 2), (2, 2)),
        5: ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2)), 6: ((0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2))}
CROWN = ("1000100010001", "1100110011001", "1110111011101", "1111111111111", "1111111111111", "1111111111111")
CUP = ("111111111111", "111111111111", "011111111110", "011111111110", "001111111100", "000111111000", "000011110000",
       "000001100000", "000001100000", "000111111000", "001111111100")


def _die(c: Canvas, f: int) -> None:
    ink = _c("ink")
    face = (6, 2, 5, 3, 1, 4, 6, 6)[f % 8] if f else 6
    hop = (0, 6, 10, 6, 0, 0, 0, 0)[f % 8] if f else 0
    x, y = 36, 14 - hop
    c.box(x + 4, 74, 48, 4, mix(_c("paper"), ink, 0.25))               # its shadow on the table
    c.outlined(x, y, 56, 56, _c("paper_light"), ink)
    c.box(x + 2, y + 50, 52, 4, mix(_c("paper"), ink, 0.12))
    for gx, gy in PIPS[face]:
        c.box(x + 10 + gx * 15, y + 10 + gy * 15, 7, 7, _c("terracotta") if face == 1 else ink)


def _cup(c: Canvas, f: int) -> None:
    ink = _c("ink")
    _bitmap(c, CUP, 28, 14, 6, _c("butter"))
    c.outlined(40, 82, 48, 8, _c("cocoa"), ink)
    for hx in (18, 102):                                               # handles
        c.outlined(hx, 20, 8, 22, _c("butter"), ink)
    c.box(40, 22, 6, 18, _c("paper_light"))                            # shine
    _heart(c, 64, 38, 2)
    for i, (sx, sy) in enumerate(((14, 8), (108, 4), (112, 56), (10, 60))):
        if not f or (f + i) % 3:
            c.box(sx, sy, 4, 4, _c("paper_light"))


def _crown(c: Canvas, f: int) -> None:
    ink = _c("ink")
    tilt = (0, 1, 2, 1, 0, -1, -2, -1)[f % 8] if f else 0
    _bitmap(c, CROWN, 25, 30 + tilt, 6, _c("butter"))
    for gx, name in ((37, "terracotta"), (61, "sage"), (85, "terracotta")):
        c.outlined(gx, 52 + tilt, 7, 7, _c(name), ink)
    for i, (sx, sy) in enumerate(((16, 18), (110, 22), (64, 10))):
        if not f or (f + i) % 2:
            c.box(sx, sy, 4, 4, _c("paper_light")); c.box(sx - 3, sy + 1, 10, 2, _c("paper_light")); c.box(sx + 1, sy - 3, 2, 10, _c("paper_light"))


def _three(c: Canvas, f: int) -> None:
    for i, cx in enumerate((30, 64, 98)):
        lift = 6 if f and f % 3 == i else 0
        _heart(c, cx, 46 - lift, 3 + (1 if i == 1 else 0))


def _slow(c: Canvas, f: int) -> None:
    _quick(c)
    if f:                                                              # the hand ticks round
        a = f * math.pi / 4
        for k in range(20):
            c.box(int(64 + k * math.cos(a)), int(60 + k * math.sin(a)), 3, 3, _c("terracotta"))


def _remote(c: Canvas, f: int) -> None:
    ink = _c("ink")
    tilt = (0, -2, -3, -2, 0, 0, 0, 0)[f % 8] if f else 0
    c.outlined(46, 12 + tilt, 36, 76, mix(ink, _c("cocoa"), 0.4), ink)
    _disc(c, 64, 28 + tilt, 7, _c("terracotta"))                        # the big button
    for gx in (54, 70):
        for gy in (46, 58, 70):
            c.box(gx, gy + tilt, 6, 5, _c("paper_light"))
    if not f or f % 2:
        for i, (dx, dy) in enumerate(((-4, -6), (0, -10), (4, -6))):
            c.box(64 + dx * 3, 4 + dy // 2 + tilt, 3, 3, _c("butter"))


def _shh(c: Canvas, f: int) -> None:
    from invite_kit.render import _face
    _face(c, 64, 50, "blush", f)
    c.box(62, 54, 4, 22, _c("ink")); c.box(63, 55, 2, 20, _c("butter"))  # a finger over the lips


def _ghost(c: Canvas, f: int) -> None:
    bob = (0, 2, 4, 2, 0, -2, -4, -2)[f % 8] if f else 0
    _bitmap(c, GHOST, 32, 14 + bob, 9, _c("paper_light"))
    c.box(50, 42 + bob, 7, 7, _c("ink")); c.box(72, 42 + bob, 7, 7, _c("ink"))
    c.box(60, 56 + bob, 8, 6, _c("ink"))


def _snack(c: Canvas, f: int) -> None:
    _popcorn(c, 64, 40 - ((0, 2, 4, 2, 0, 0, 0, 0)[f % 8] if f else 0), 2)


STICKER_DRAW = {"die": _die, "cup": _cup, "crown": _crown, "three": _three, "slow": _slow,
                "remote": _remote, "shh": _shh, "ghost": _ghost, "snack": _snack}


def _fill_box(image: Image.Image, box: int, still: Image.Image | None = None) -> tuple[Image.Image, tuple[int, int]]:
    """Crop the picture to what is drawn (measured on the still frame, so it doesn't jump) and scale it up to fill the box."""
    bbox = (still or image).getchannel("A").getbbox() or (0, 0, image.width, image.height)
    pad = 6                                                              # room for the picture's own movement
    bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(image.width, bbox[2] + pad), min(image.height, bbox[3] + pad))
    crop = image.crop(bbox)
    k = max(1, box // max(crop.size))
    pic = crop.resize((crop.width * k, crop.height * k), Image.Resampling.NEAREST)
    return pic, ((box - pic.width) // 2, (box - pic.height) // 2)


def game_sticker(kind: str, caption: str, colourway: int, frame: int = 0, index: int | None = None) -> Image.Image:
    from invite_kit.render import ART, _finish
    from gtm.render.room_card import LOOKS
    image = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
    if kind in STICKER_DRAW:
        STICKER_DRAW[kind](canvas_on(image), frame)
    else:
        ART[kind](canvas_on(image), LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)], frame)
    still = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
    if kind in STICKER_DRAW:
        STICKER_DRAW[kind](canvas_on(still), 0)
    else:
        ART[kind](canvas_on(still), LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)], 0)
    plates = settings()["activation"]["sticker_plates"]                 # the plate colour cycles through the palette
    name = plates[(sum(map(ord, kind)) if index is None else index) % len(plates)]
    pic, (px, py) = _fill_box(image, settings()["activation"]["sticker_art_px"], still)
    return premium(lambda c, ox, oy, f: c.image.alpha_composite(pic, (ox + px, oy + py + 8)), caption, _c(name), frame,
                   badge="cocoa" if name == "terracotta" else "terracotta")


def write_game_stickers(stickers: list[dict], colourway: int, folder: Path, prefix: str = "game") -> list[dict[str, str]]:
    act = settings()["activation"]
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for i, s in enumerate(stickers):
        stem = folder / f"{prefix}sticker-{s['key']}"
        frames = [game_sticker(s["art"], s["caption"], colourway, f, i) for f in range(1, act["hook_frames"] + 1)]
        game_sticker(s["art"], s["caption"], colourway, index=i).save(f"{stem}.png")
        frames[0].save(f"{stem}.webp", "WEBP", save_all=True, append_images=frames[1:], duration=act["hook_frame_ms"] + 30, loop=0, quality=72, method=2)
        moving = [_on_white(f).quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
        moving[0].save(f"{stem}.gif", save_all=True, append_images=moving[1:], duration=act["hook_frame_ms"] + 30, loop=0, disposal=2)
        out.append({"id": f"{prefix[0]}s-{s['key']}", "label": s["label"], "src": f"generated/kit/{stem.name}.gif", "clear": f"generated/kit/{stem.name}.webp"})
    return out


# ---------- each game's own set: five feelings, two sweet cards ----------
# The game's picture at 3x, a moving feeling drawn over it, and a caption. Same white sticker edge as the kit.

BOB = (0, 1, 2, 1, 0, -1, -2, -1)


def _over_love(c: Canvas, f: int) -> None:
    rise = (f * 3) % 24 if f else 0
    for i, (x, y, k) in enumerate(((104, 46, 2), (94, 30, 1), (112, 24, 1))):
        yy = y - (rise + i * 8) % 24
        if yy > 12:
            _heart(c, x, yy, k)


def _over_tease(c: Canvas, f: int) -> None:
    for i, (x, y) in enumerate(((12, 14), (114, 22), (110, 78), (16, 70))):
        if f and (f + i) % 3 == 0:
            continue
        big = 3 if (f + i) % 2 else 2
        c.box(x - big, y, big * 2 + 1, 1 + (big > 2), _c("butter")); c.box(x, y - big, 1 + (big > 2), big * 2 + 1, _c("butter"))
        c.box(x, y, 1, 1, _c("paper_light"))


def _over_win(c: Canvas, f: int) -> None:
    names = ("terracotta", "butter", "sage", "starlight", "paper_light")
    for i in range(14):
        x = (i * 37 + 11) % 124
        y = ((i * 23 + (f or 0) * 5) % 70)
        c.box(x, y, 3, 2 if i % 2 else 3, _c(names[i % len(names)]))


def _over_sorry(c: Canvas, f: int) -> None:
    ink = _c("ink")
    c.box(10, 16, 3, 66, ink)                                            # the pole
    wave = (0, 1, 2, 1, 0, -1, -2, -1)[f % 8] if f else 0
    for col in range(22):
        dy = int(round(wave * math.sin(col / 3.5)))
        c.box(13 + col, 18 + dy, 1, 16, ink if col == 21 else _c("paper_light"))
        c.box(13 + col, 17 + dy, 1, 1, ink); c.box(13 + col, 34 + dy, 1, 1, ink)


def _over_miss(c: Canvas, f: int) -> None:
    ink = _c("ink")
    for cx, cy, r in ((96, 20, 6), (105, 17, 7), (113, 21, 5)):
        _disc(c, cx, cy, r + 1, ink)
    for cx, cy, r in ((96, 20, 6), (105, 17, 7), (113, 21, 5)):
        _disc(c, cx, cy, r, _c("paper_light"))
    c.box(90, 21, 28, 5, _c("paper_light")); c.box(90, 26, 28, 1, ink)
    for i, x in enumerate((94, 101, 108, 115)):
        y = 30 + ((f or 0) * 4 + i * 7) % 14
        c.box(x, y, 2, 4, _c("starlight"))


HEART_L = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")


def _mascot(feeling: str, f: int) -> Image.Image:
    """A round face that reacts to the game: heart eyes, a cheeky wink, a big grin, a worried wobble, or tears."""
    img = Image.new("RGBA", (72, 72), (0, 0, 0, 0))
    c, ink, cx, cy = canvas_on(img), _c("ink"), 36, 36
    TEAR = mix(_c("starlight"), _c("paper_light"), 0.6)
    _disc(c, cx, cy, 31, ink); _disc(c, cx, cy, 29, _c("butter"))
    c.box(cx - 15, cy - 19, 7, 4, _c("paper_light"))                       # shine
    blink = f == 5
    eyes = ((cx - 11, cy - 6), (cx + 11, cy - 6))
    if feeling in ("love", "tease", "win"):
        for sx in (-21, 14):
            c.box(cx + sx, cy + 4, 7, 4, _c("terracotta"))                  # rosy cheeks
    if feeling == "love":
        pulse = 1 if f and f % 2 else 0
        for ex, ey in eyes:
            _bitmap(c, HEART_L, ex - 7 - pulse, ey - 5 - pulse, 2 if not pulse else 2, _c("terracotta"), outline=False)
        c.box(cx - 5, cy + 10, 10, 2, ink); c.box(cx - 7, cy + 8, 2, 2, ink); c.box(cx + 5, cy + 8, 2, 2, ink)
    elif feeling == "tease":
        c.box(eyes[0][0] - 3, eyes[0][1] - 4, 6, 8, ink); c.box(eyes[0][0] - 2, eyes[0][1] - 3, 2, 2, _c("paper_light"))
        c.box(eyes[1][0] - 5, eyes[1][1], 10, 2, ink); c.box(eyes[1][0] - 5, eyes[1][1] - 2, 2, 2, ink)   # the wink
        c.box(cx - 8, cy + 9, 16, 2, ink); c.box(cx + 6, cy + 7, 2, 2, ink)
        c.box(cx - 1, cy + 11, 6, 5 + (1 if f and f % 2 else 0), _c("terracotta")); c.box(cx + 1, cy + 11, 1, 3, mix(_c("terracotta"), ink, 0.3))   # tongue out
    elif feeling == "win":
        for ex, ey in eyes:                                                # happy ^ ^ eyes
            for k in range(6):
                c.box(ex - 6 + k * 2, ey + 2 - 2 * min(k, 5 - k), 2, 2, ink)
        c.box(cx - 10, cy + 6, 20, 10, ink); c.box(cx - 8, cy + 8, 16, 6, _c("terracotta")); c.box(cx - 8, cy + 6, 16, 2, _c("paper_light"))   # big grin
    else:
        for ex, ey in eyes:
            if blink:
                c.box(ex - 3, ey + 2, 6, 2, ink)
            else:
                c.box(ex - 3, ey - 4, 6, 8, ink); c.box(ex - 2, ey - 3, 2, 2, _c("paper_light"))
        if feeling == "sorry":
            c.box(eyes[0][0] - 5, eyes[0][1] - 9, 6, 2, ink); c.box(eyes[0][0] + 1, eyes[0][1] - 11, 2, 2, ink)   # worried brows
            c.box(eyes[1][0] - 1, eyes[1][1] - 9, 6, 2, ink); c.box(eyes[1][0] - 3, eyes[1][1] - 11, 2, 2, ink)
            for k in range(6):
                c.box(cx - 9 + k * 3, cy + 10 + (k % 2) * 2, 3, 2, ink)       # wobbly mouth
            d = (f % 4) * 2 if f else 0
            c.box(cx + 22, cy - 14 + d, 4, 6, TEAR); c.box(cx + 23, cy - 16 + d, 2, 2, TEAR)   # a sweat drop
        else:                                                              # miss you: frown and tears
            c.box(cx - 4, cy + 11, 8, 2, ink); c.box(cx - 6, cy + 13, 2, 2, ink); c.box(cx + 4, cy + 13, 2, 2, ink)
            c.box(eyes[0][0] - 4, eyes[0][1] - 8, 6, 2, ink); c.box(eyes[1][0] - 2, eyes[1][1] - 8, 6, 2, ink)   # sad brows
            c.box(eyes[0][0] + 2, eyes[0][1] - 10, 2, 2, ink); c.box(eyes[1][0] - 4, eyes[1][1] - 10, 2, 2, ink)
            fall = (f % 4) * 3 if f else 4
            for ex, side in ((eyes[0][0] - 6, 0), (eyes[1][0] + 4, 1)):     # big tears rolling down the cheeks
                ty = cy + fall - 2
                c.box(ex, ty, 3, 4, TEAR); c.box(ex + 1 - side, ty - 2, 2, 2, TEAR); c.box(ex, ty + 4, 3, 1, mix(TEAR, ink, 0.25))
    return img


OVERLAY = {"love": _over_love, "tease": _over_tease, "win": _over_win, "sorry": _over_sorry, "miss": _over_miss}


def set_sticker(picture: Image.Image, feeling: str, caption: str, frame: int = 0, key: str = "", tint: str = "#7A5A48") -> Image.Image:
    """One feeling sticker for a game: its picture on a plate in the game's colour, the reacting face and the feeling's effect."""
    art_px = settings()["activation"]["sticker_art_px"]
    pic = picture.resize((art_px, art_px), Image.Resampling.NEAREST)
    return premium(lambda c, ox, oy, f: c.image.alpha_composite(pic, (ox, oy)), caption, ImageColor.getrgb(tint), frame,
                   _mascot(feeling, frame), OVERLAY[feeling], BADGE[feeling])


def write_sets(items: list[dict], sets: dict, *, prefix: str, inviter: str, folder: Path) -> dict[str, dict[str, Any]]:
    """For every game (or watch pick): its five feeling stickers, two sweet cards and its clear picture."""
    act = settings()["activation"]
    draw = WATCH_DRAW if prefix == "watch" else DRAW
    folder.mkdir(parents=True, exist_ok=True)
    for feeling in sets["feelings"]:                                      # the faces, for "make your own" in the browser
        _mascot(feeling, 0).save(folder / f"face-{feeling}.png")
    out = {}
    for g in items:
        key, words = g["key"], sets[prefix][g["key"]]
        picture = art(key, draw)
        picture.save(folder / f"art-{prefix}-{key}.png")
        stickers = []
        for feeling, caption in zip(sets["feelings"], words["stickers"]):
            stem = folder / f"set-{prefix}-{key}-{feeling}"
            set_sticker(picture, feeling, caption, key=key, tint=g["tint"]).save(f"{stem}.png")
            frames = [set_sticker(picture, feeling, caption, f, key, g["tint"]) for f in range(1, act["hook_frames"] + 1)]
            frames[0].save(f"{stem}.webp", "WEBP", save_all=True, append_images=frames[1:], duration=act["hook_frame_ms"] + 30, loop=0, quality=88, method=4)
            moving = [_on_white(f).quantize(255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]   # clean colours, no dither noise
            moving[0].save(f"{stem}.gif", save_all=True, append_images=moving[1:], duration=act["hook_frame_ms"] + 30, loop=0, disposal=2)
            stickers.append({"id": f"s{prefix[0]}-{key}-{feeling}", "label": caption, "feeling": feeling,
                             "src": f"generated/kit/{stem.name}.gif", "clear": f"generated/kit/{stem.name}.webp"})
        cards = []
        for i, (title, line) in enumerate(words["cards"]):
            name = folder / f"sweet-{prefix}-{key}-{i}.png"
            withface = picture.copy()
            withface.alpha_composite(_mascot(sets["feelings"][i % len(sets["feelings"])], 0), (STICKER_ART - 70, STICKER_ART - 72))
            card({**g, "name": title, "line": line}, inviter, draw, withface).save(name)
            cards.append({"id": f"c-{prefix}-{key}-{i}", "label": title, "src": f"generated/kit/{name.name}"})
        out[f"{prefix}-{key}"] = {"stickers": stickers, "cards": cards, "art": f"generated/kit/art-{prefix}-{key}.png"}
    return out


# ---------- the premium finish: a coloured plate, depth, a pixel tag, a die-cut edge with a soft shadow ----------

def _plate(c: Canvas, x: int, y: int, w: int, h: int, tint: tuple, r: int = 18) -> None:
    """A rounded pixel plate in the game's colour: outline, two light bands, a top highlight and a bottom shade."""
    ink = _c("ink")
    def rounded(x0, y0, w0, h0, rr, col):
        for yy in range(h0):
            dy = max(0, rr - yy, yy - (h0 - 1 - rr))
            inset = rr - int(math.sqrt(max(0, rr * rr - dy * dy))) if dy else 0
            c.box(x0 + inset, y0 + yy, w0 - 2 * inset, 1, col)
    rounded(x - 2, y - 2, w + 4, h + 4, r + 2, ink)
    rounded(x, y, w, h, r, mix(tint, ink, 0.18))                          # bottom shade shows under the face
    rounded(x, y, w, h - 5, r, tint)
    rounded(x + 6, y + 6, w - 12, h - 18, max(4, r - 6), mix(tint, _c("paper_light"), 0.08))
    rounded(x + 14, y + 12, w - 28, h - 34, max(3, r - 10), mix(tint, _c("paper_light"), 0.15))
    c.box(x + r, y + 3, w - 2 * r, 2, mix(tint, _c("paper_light"), 0.42))  # the shine along the top
    c.box(x + r - 6, y + 5, 4, 2, mix(tint, _c("paper_light"), 0.3))


def _shadow_of(img: Image.Image, alpha: float) -> Image.Image:
    ink = _c("ink")
    a = img.getchannel("A").point(lambda v: int(v * alpha))
    out = Image.new("RGBA", img.size, (*ink, 0)); out.putalpha(a)
    return out


BADGE = {"love": "terracotta", "tease": "cocoa", "win": "sage", "sorry": "cocoa", "miss": "starlight"}   # one colour per feeling


def _tag(c: Canvas, cx: int, y: int, w: int, h: int, colour_name: str = "terracotta") -> None:
    """The caption tag: a pixel badge in the feeling's colour, with a highlight and a hard shadow."""
    ink, x, fill = _c("ink"), cx - w // 2, _c(colour_name)
    c.box(x + 2, y + 3, w, h, ink)                                       # hard shadow
    c.box(x - 1, y - 1, w + 2, h + 2, ink)
    c.box(x, y, w, h, fill)
    c.box(x, y, w, 2, mix(fill, _c("paper_light"), 0.35))
    c.box(x, y + h - 2, w, 2, mix(fill, ink, 0.3))


def premium(draw_art, caption: str, tint: tuple, frame: int = 0, face: Image.Image | None = None,
            overlay=None, badge: str = "terracotta") -> Image.Image:
    """Compose a premium sticker. `draw_art(canvas, ox, oy, frame)` draws the art at (ox, oy) on the art layer;
    `overlay(canvas, frame)` draws the feeling's effect on a STICKER_ART layer."""
    from PIL import ImageFilter
    act, kit = settings()["activation"], settings()["invite_kit"]
    size, grid = kit["sticker_px"], act["sticker_grid"]
    unit = size // grid
    base = Image.new("RGBA", (grid, grid), (0, 0, 0, 0))
    c = canvas_on(base)
    _plate(c, 9, 14, grid - 18, 118, tint)
    for i, (sx, sy) in enumerate(((20, 24), (148, 30), (24, 110), (146, 104))):   # tiny sparkles on the plate
        if not frame or (frame + i) % 3:
            col = mix(tint, _c("paper_light"), 0.55)
            c.box(sx - 2, sy, 5, 1, col); c.box(sx, sy - 2, 1, 5, col)
    bob = round(2 * math.sin(frame / 8 * 2 * math.pi)) if frame else 0
    art = Image.new("RGBA", (grid, grid), (0, 0, 0, 0))
    draw_art(canvas_on(art), 26, 4 + bob, frame)
    base.alpha_composite(_shadow_of(art, 0.28), (3, 4))
    base.alpha_composite(art)
    if face is not None:
        pop = round(2 * math.sin((frame + 2) / 8 * 2 * math.pi)) if frame else 0
        spot = (grid - face.width - 4, 132 - face.height + 6 + pop)
        base.alpha_composite(_shadow_of(face, 0.3), (spot[0] + 3, spot[1] + 4))
        base.alpha_composite(face, spot)
    if overlay is not None:
        fx = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
        overlay(canvas_on(fx), frame)
        base.alpha_composite(fx, ((grid - STICKER_ART) // 2, 4))
    # the caption tag, sized to the words
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    text_px = 44
    face_font = font(text_px, "Bold")
    while draw.textlength(caption, font=face_font) > size - 90:
        text_px -= 3; face_font = font(text_px, "Bold")
    tw = int(draw.textlength(caption, font=face_font) / unit) + 12
    _tag(c, grid // 2, 138, tw, 20, badge)
    image = base.resize((grid * unit, grid * unit), Image.Resampling.NEAREST)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(image, ((size - image.width) // 2, (size - image.height) // 2))
    d = ImageDraw.Draw(canvas)
    ty = (size - image.height) // 2 + (138 + 10) * unit
    d.text((size / 2 + 2, ty + 3), caption, font=face_font, fill=_c("ink"), anchor="mm")
    d.text((size / 2, ty), caption, font=face_font, fill=_c("paper_light"), anchor="mm")
    # die-cut: a thick white edge and a soft shadow under it
    edge = canvas.getchannel("A").point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(act["sticker_edge"] * 2 + 1))
    edge = edge.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 110 else 0)
    shadow = Image.new("RGBA", canvas.size, (*_c("ink"), 0))
    shadow.putalpha(edge.filter(ImageFilter.GaussianBlur(act["sticker_shadow_blur"])).point(lambda v: int(v * act["sticker_shadow_alpha"])))
    out = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, act["sticker_shadow_drop"]))
    white = Image.new("RGBA", canvas.size, (255, 255, 255, 0)); white.putalpha(edge)
    out.alpha_composite(white)
    out.alpha_composite(canvas)
    return out
