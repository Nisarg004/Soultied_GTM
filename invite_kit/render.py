"""The pictures in the WhatsApp invite kit: a looping room clip, a sticker pack and a movie-night card.

Everything is drawn from the same pixel art as the room card (gtm/render/room_card.py). Nothing uses a
real photo, and the clip and stickers carry no name, so one set per colourway is made once and reused.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from gtm.config import settings
from gtm.render.room_card import (BORDER, LOOKS, PIXEL, SHADOW, Canvas, Look, _centred, colour, draw_person,
                                  draw_scene, font, mix)

FLOOR_GAP = 34        # the room's floor height in art pixels, as in draw_scene
SEAT_DROP = 4         # the seat sits this far above the floor
PERSON_X = 69         # where draw_scene seats the inviter
FIRE_X = 4            # where draw_scene puts the fireplace
FLAMES = ((0, 14, 12, "terracotta"), (2, 10, 17, "terracotta"), (4, 6, 12, "butter"), (6, 3, 7, "paper_light"))
FLICKER = (1.0, 0.8, 1.1, 0.9, 1.15, 0.85, 1.0, 1.1)
BLINK_FRAMES = {5, 6, 13}
BULB_NAMES = ("butter", "terracotta", "sage", "paper")
STICKER_ART = 128     # stickers are drawn on a 128 x 128 art grid, then scaled to sticker_px


def cfg() -> dict:
    return settings()["invite_kit"]


def canvas_on(image: Image.Image) -> Canvas:
    """Draw with the room's Canvas helpers on an image we already have."""
    c = Canvas.__new__(Canvas)
    c.image = image
    c._draw = ImageDraw.Draw(image)
    return c


# ---------- the looping clip ----------

def _fire(c: Canvas, floor: int, frame: int) -> None:
    ink = colour("ink")
    c.box(FIRE_X + 7, floor - 31, 20, 27, ink)
    scale = FLICKER[frame % len(FLICKER)]
    for i, (offset, width, height, name) in enumerate(FLAMES):
        wobble = scale if i % 2 == 0 else 2 - scale
        tall = max(2, round(height * wobble))
        c.box(FIRE_X + 10 + offset, floor - 4 - tall, width, tall, colour(name))
    c.box(FIRE_X + 8, floor - 4, 18, 3, colour("cocoa"))


def _lights(c: Canvas, frame: int, width: int) -> None:
    for i, x in enumerate(range(3, width, 11)):
        sag = (2, 4, 5, 4)[i % 4]
        bulb = colour(BULB_NAMES[i % 4])
        if (i + frame) % 4 == 0:
            bulb = mix(bulb, colour("ink"), 0.55)
        c.box(x, sag + 1, 3, 4, bulb)


def _blink(c: Canvas, x: int, seat_y: int, look: Look) -> None:
    head = seat_y - 37
    skin = Image.new("RGB", (1, 1), look.skin).getpixel((0, 0))
    for eye in (6, 14):
        c.box(x + eye, head + 11, 2, 3, skin)
        c.box(x + eye, head + 13, 2, 1, colour("ink"))


def clip_frames(colourway: int) -> list[Image.Image]:
    """One loop of the room: the fire flickers, lights twinkle, the saved seat glows and the inviter blinks."""
    k = cfg()
    look = LOOKS[colourway % len(LOOKS)]
    height = k["clip_height"]
    base = draw_scene(height, look)
    floor, seat_y = height - FLOOR_GAP, height - FLOOR_GAP - SEAT_DROP
    frames = []
    for f in range(k["clip_frames"]):
        image = base.copy()
        c = canvas_on(image)
        _fire(c, floor, f)
        _lights(c, f, image.width)
        pulse = 0.18 * (1 + math.sin(2 * math.pi * f / k["clip_frames"])) / 2
        if pulse > 0.01:
            c.glow(121, seat_y - 10, 25, colour("butter"), pulse)
        if f in BLINK_FRAMES:
            _blink(c, PERSON_X, seat_y, look)
        scale = k["clip_scale"]
        frames.append(image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST))
    return frames


def write_clip(colourway: int, folder: Path, stem: str = "room-clip") -> dict[str, Path]:
    """A looping GIF (for previews) and, when ffmpeg is installed, an MP4 (what WhatsApp plays)."""
    k = cfg()
    frames = clip_frames(colourway)
    folder.mkdir(parents=True, exist_ok=True)
    out = {"gif": folder / f"{stem}.gif"}
    frames[0].save(out["gif"], save_all=True, append_images=frames[1:], duration=k["clip_frame_ms"], loop=0,
                   disposal=1)
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        with tempfile.TemporaryDirectory() as tmp:
            n = 0
            for _ in range(k["clip_loops"]):
                for frame in frames:
                    frame.save(Path(tmp) / f"f{n:04d}.png")
                    n += 1
            mp4 = folder / f"{stem}.mp4"
            fps = 1000 / k["clip_frame_ms"]
            result = subprocess.run(
                [ffmpeg, "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-i", str(Path(tmp) / "f%04d.png"),
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)],
                capture_output=True, check=False)
            if result.returncode == 0:
                out["mp4"] = mp4
    return out


# ---------- sticker art ----------
# Each piece is drawn on a 128 x 128 art grid. `f` is the frame number (0 for a still sticker).

def _bitmap(c: Canvas, rows: tuple[str, ...], x0: int, y0: int, size: int, fill, outline: bool = True) -> None:
    """Draw a small 1/0 bitmap, each cell `size` art pixels, with an ink outline around the shape."""
    ink = colour("ink")
    if outline:
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == "1":
                    c.box(x0 + x * size - 2, y0 + y * size - 2, size + 4, size + 4, ink)
    for y, row in enumerate(rows):
        for x, bit in enumerate(row):
            if bit == "1":
                c.box(x0 + x * size, y0 + y * size, size, size, fill)


HEART = ("01100110", "11111111", "11111111", "11111111", "01111110", "00111100", "00011000")
STAR = ("0000100000", "0000100000", "0001110000", "1111111111", "0111111110", "0011111100",
        "0011111100", "0111001110", "0110000110", "1000000001")
ZED = ("11111", "00010", "00100", "01000", "11111")


def _heart(c: Canvas, cx: int, cy: int, size: int) -> None:
    x0, y0 = cx - 4 * size, cy - 4 * size
    _bitmap(c, HEART, x0, y0, size, colour("terracotta"))
    if size > 1:                                           # a shine, where there is room for one
        c.box(x0 + size + 1, y0 + size, size - 1, size - 1, colour("paper_light"))


def _skin(look: Look):
    return Image.new("RGB", (1, 1), look.skin).getpixel((0, 0))


def _couch(c: Canvas, x: int, seat_y: int, look: Look, empty_seat: bool, partner: Look | None = None) -> None:
    ink, sofa = colour("ink"), colour("terracotta")
    dark = mix(sofa, ink, 0.3)
    c.outlined(x, seat_y - 30, 84, 44, dark, ink)
    c.outlined(x + 3, seat_y - 27, 39, 28, sofa, ink)
    c.outlined(x + 42, seat_y - 27, 39, 28, sofa, ink)
    c.outlined(x - 6, seat_y - 14, 12, 33, sofa, ink)
    c.outlined(x + 78, seat_y - 14, 12, 33, sofa, ink)
    for sx in (x + 4, x + 42):
        c.outlined(sx, seat_y, 38, 10, mix(sofa, colour("paper"), 0.18), ink)
    c.box(x + 5, seat_y + 10, 74, 8, dark)
    draw_person(c, x + 10, seat_y, look)
    if partner is not None:
        draw_person(c, x + 50, seat_y, partner)
    elif empty_seat:
        c.outlined(x + 54, seat_y - 18, 15, 12, colour("butter"), ink)
        c.box(x + 57, seat_y - 13, 9, 1, colour("paper_light"))


def _popcorn(c: Canvas, cx: int, top: int, f: int = 0) -> None:
    ink = colour("ink")
    for i, (dx, dy) in enumerate(((-16, 0), (-6, -6), (6, -4), (16, 0), (-11, -12), (1, -14), (12, -11), (0, 4))):
        c.outlined(cx + dx - 6, top + dy - 6, 12, 11, colour("paper_light" if i % 3 else "butter"), ink)
    if f:                                     # a kernel popping out of the bucket
        hop = (0, 10, 18, 22, 18, 10, 4, 0)[f % 8]
        c.outlined(cx - 20 + f % 3 * 16, top - 14 - hop, 10, 9, colour("paper_light"), ink)
    for row in range(36):                    # a bucket that narrows towards the bottom
        inset = row // 4
        c.box(cx - 24 + inset, top + 4 + row, 48 - 2 * inset, 1, ink)
        for stripe in range(6):
            sx = cx - 22 + inset + stripe * (44 - 2 * inset) // 6
            name = "terracotta" if stripe % 2 == 0 else "paper_light"
            c.box(sx, top + 4 + row, (44 - 2 * inset) // 6, 1, colour(name))


def _letter(c: Canvas, cx: int, cy: int, f: int = 0) -> None:
    ink = colour("ink")
    lift = (0, 1, 2, 3, 2, 1, 0, 0)[f % 8] if f else 0
    cy -= lift
    c.outlined(cx - 34, cy - 22, 68, 44, colour("paper_light"), ink)
    for i in range(34):                      # the flap: a V from the top corners to the middle
        y = cy - 21 + i * 22 // 34
        c.box(cx - 33 + i, y, 1, 1, ink)
        c.box(cx + 32 - i, y, 1, 1, ink)
    _heart(c, cx, cy + 4, 2 + (1 if f % 4 in (1, 2) else 0))


def _wave(c: Canvas, look: Look, f: int = 0) -> None:
    x, seat_y = 53, 74
    draw_person(c, x, seat_y, look)
    head = seat_y - 37
    ink = colour("ink")
    up = f % 4 in (0, 1)
    arm_y = head + (8 if up else 12)
    c.outlined(x + 20, arm_y, 6, 16, colour(look.top), ink)               # the raised arm
    c.outlined(x + 19 + (0 if up else 3), arm_y - 7, 8, 8, _skin(look), ink)   # the waving hand
    _heart(c, x + 42, head + 2 - (f % 8 if f else 0), 2)


def _hug(c: Canvas, look: Look, partner: Look, f: int = 0) -> None:
    seat_y = 82
    draw_person(c, 38, seat_y, look)
    draw_person(c, 66, seat_y, partner)
    ink = colour("ink")
    c.outlined(56, seat_y - 14, 14, 6, colour(look.top), ink)              # arms around each other
    rise = (0, 3, 6, 9, 12, 15, 18, 21)[f % 8] if f else 0
    _heart(c, 64, seat_y - 52 - rise, 2)


def _sun(c: Canvas, cx: int, cy: int) -> None:
    ink = colour("ink")
    for dx, dy, w, h in ((-2, -30, 4, 10), (-2, 20, 4, 10), (-30, -2, 10, 4), (20, -2, 10, 4)):
        c.outlined(cx + dx, cy + dy, w, h, colour("butter"), ink)
    c.outlined(cx - 18, cy - 18, 36, 36, colour("butter"), ink)
    c.box(cx - 10, cy - 10, 6, 6, colour("paper_light"))


def _mug(c: Canvas, cx: int, top: int, f: int = 0) -> None:
    ink = colour("ink")
    for i, sx in enumerate((-8, 0, 8)):     # steam that drifts
        sway = (0, 1, 0, -1)[(f + i) % 4]
        for k in range(3):
            c.box(cx + sx + sway + (k % 2), top - 18 + k * 5, 2, 4, colour("paper_light"))
    c.outlined(cx - 18, top, 36, 34, colour("sage"), ink)
    c.outlined(cx + 16, top + 8, 10, 16, colour("sage"), ink)
    c.box(cx + 18, top + 11, 6, 10, (0, 0, 0, 0))
    c.box(cx - 15, top + 3, 30, 4, colour("cocoa"))
    _heart(c, cx, top + 20, 1)


def _disc(c: Canvas, cx: int, cy: int, r: int, fill) -> None:
    for y in range(-r, r + 1):
        half = int((r * r - y * y) ** 0.5)
        c.box(cx - half, cy + y, 2 * half + 1, 1, fill)


def _moon(c: Canvas, cx: int, cy: int, f: int = 0, cut=(0, 0, 0, 0), r: int = 22) -> None:
    """A crescent moon. `cut` fills the bite: clear on a sticker, the sky colour in a scene."""
    _disc(c, cx, cy, r + 2, colour("ink"))
    _disc(c, cx, cy, r, colour("butter"))
    _disc(c, cx + r // 2, cy - r // 3, r, cut)                            # the bite that makes a crescent
    for i, (sx, sy) in enumerate(((r + 8, -r), (r + 14, 4), (r - 2, r))):
        if not f or (f + i) % 3 != 0:
            c.box(cx + sx, cy + sy, 3, 3, colour("paper_light"))
    if f:                                                                 # Zs drifting up
        for i in range(2):
            y = cy - 10 - ((f * 3 + i * 12) % 24)
            _bitmap(c, ZED, cx + 8 + i * 12, y, 2, colour("paper_light"))


def _controller(c: Canvas, cx: int, cy: int) -> None:
    ink = colour("ink")
    c.outlined(cx - 40, cy - 14, 80, 30, colour("starlight"), ink)
    c.outlined(cx - 46, cy - 6, 20, 28, colour("starlight"), ink)
    c.outlined(cx + 26, cy - 6, 20, 28, colour("starlight"), ink)
    c.box(cx - 32, cy - 4, 12, 4, colour("paper_light"))
    c.box(cx - 28, cy - 8, 4, 12, colour("paper_light"))
    for (bx, by, name) in ((22, -6, "terracotta"), (30, 0, "butter"), (22, 6, "sage"), (14, 0, "paper_light")):
        c.outlined(cx + bx - 3, cy + by - 3, 7, 7, colour(name), ink)


def _vinyl(c: Canvas, cx: int, cy: int, f: int = 0) -> None:
    ink = colour("ink")
    for r, name in ((34, "ink"), (30, "starlight"), (12, "terracotta"), (3, "paper_light")):
        for y in range(-r, r + 1):
            half = int((r * r - y * y) ** 0.5)
            c.box(cx - half, cy + y, 2 * half + 1, 1, colour(name) if name != "ink" else ink)
    angle = (f % 8) * math.pi / 4
    gx, gy = int(cx + 20 * math.cos(angle)), int(cy + 20 * math.sin(angle))
    c.box(gx - 2, gy - 2, 4, 4, colour("paper"))                          # a shine that spins
    for i in range(3):                                                    # notes floating off
        if not f or (f + i) % 3:
            c.box(cx + 36 + i * 6, cy - 30 - i * 8, 3, 8, ink)
            c.box(cx + 33 + i * 6, cy - 24 - i * 8, 5, 3, ink)


def _star(c: Canvas, cx: int, cy: int, f: int = 0) -> None:
    size = 6 + (1 if f % 4 in (1, 2) else 0)
    _bitmap(c, STAR, cx - 5 * size, cy - 5 * size, size, colour("butter"))
    if f % 2:
        for sx, sy in ((-40, -30), (38, -24), (36, 30)):
            c.box(cx + sx, cy + sy, 3, 3, colour("paper_light"))


def _calendar(c: Canvas, cx: int, cy: int) -> None:
    ink = colour("ink")
    c.outlined(cx - 30, cy - 28, 60, 56, colour("paper_light"), ink)
    c.box(cx - 29, cy - 27, 58, 12, colour("terracotta"))
    for rx in (-18, 14):
        c.outlined(cx + rx, cy - 34, 5, 12, colour("cocoa"), ink)
    for row in range(3):
        for col in range(5):
            c.box(cx - 24 + col * 10, cy - 8 + row * 10, 6, 6, mix(colour("paper"), ink, 0.15))
    _heart(c, cx + 16, cy + 16, 1)


def _mini_fire(c: Canvas, cx: int, floor: int, f: int = 0) -> None:
    ink, brick = colour("ink"), mix(colour("cocoa"), colour("terracotta"), 0.45)
    c.outlined(cx - 30, floor - 56, 60, 58, brick, ink)
    c.outlined(cx - 34, floor - 62, 68, 8, colour("cocoa"), ink)
    c.outlined(cx - 18, floor - 38, 36, 38, ink, ink)
    scale = FLICKER[f % len(FLICKER)]
    for i, (offset, width, height, name) in enumerate(((0, 22, 18, "terracotta"), (4, 14, 26, "terracotta"),
                                                       (7, 8, 18, "butter"), (9, 4, 10, "paper_light"))):
        tall = max(3, round(height * (scale if i % 2 == 0 else 2 - scale)))
        c.box(cx - 11 + offset, floor - 5 - tall, width, tall, colour(name))
    c.box(cx - 14, floor - 5, 28, 4, colour("cocoa"))


# ---------- feelings ----------

LIPS = ("0011011100", "0111111110", "1111111111", "0100000010", "0111111110", "0011111100")
TULIP = ("10101", "11111", "11111", "01110")
CLOUD = ("0011100", "0111110", "1111111", "1111111")
SPARK = ("010", "111", "010")


def _face(c: Canvas, cx: int, cy: int, mood: str, f: int = 0) -> None:
    """A round pixel face. `mood` picks the eyes and mouth; `f` animates tears, hearts and sparkles."""
    ink, r = colour("ink"), 30
    _disc(c, cx, cy, r + 2, ink)
    _disc(c, cx, cy, r, colour("butter"))
    c.box(cx - 14, cy - 18, 6, 4, colour("paper_light"))                 # a shine
    if mood in ("blush", "hearteyes", "kiss"):
        for sx in (-20, 12):
            c.box(cx + sx, cy + 4, 8, 4, colour("terracotta"))           # rosy cheeks
    if mood == "hearteyes":
        for ex in (-12, 12):
            _bitmap(c, HEART, cx + ex - 4, cy - 10, 1, colour("terracotta"), outline=False)
    elif mood in ("blush", "sleepy"):
        for ex in (-14, 8):
            c.box(cx + ex, cy - 6, 7, 2, ink)                             # happy closed eyes
    else:
        for ex in (-12, 8):
            c.box(cx + ex, cy - 9, 4, 6, ink)
    if mood == "sad":
        c.box(cx - 8, cy + 14, 16, 2, ink)
        c.box(cx - 10, cy + 16, 2, 2, ink)
        c.box(cx + 8, cy + 16, 2, 2, ink)
        drop = (0, 3, 6, 9, 12, 15, 18, 0)[f % 8] if f else 0
        c.outlined(cx - 15, cy - 1 + drop, 5, 7, colour("starlight"), ink)   # a tear
    elif mood == "excited":
        c.outlined(cx - 12, cy + 8, 24, 12, colour("terracotta"), ink)   # a big open grin
        c.box(cx - 10, cy + 9, 20, 3, colour("paper_light"))
        for i, (sx, sy) in enumerate(((-46, -30), (38, -36), (40, 22))):
            if not f or (f + i) % 3:
                _bitmap(c, SPARK, cx + sx, cy + sy, 3, colour("paper_light"))
    elif mood == "sleepy":
        c.box(cx - 5, cy + 12, 10, 3, ink)
        rise = (f % 8) * 2 if f else 0
        _bitmap(c, ZED, cx + 28, cy - 26 - rise, 2, colour("paper_light"))
        _bitmap(c, ZED, cx + 42, cy - 36 - rise // 2, 1, colour("paper_light"))
    elif mood == "kiss":
        _bitmap(c, LIPS, cx - 6, cy + 8, 1, colour("terracotta"))
    else:                                                                    # a smile
        c.box(cx - 10, cy + 12, 20, 2, ink)
        c.box(cx - 12, cy + 10, 2, 2, ink)
        c.box(cx + 10, cy + 10, 2, 2, ink)
    if mood in ("blush", "kiss", "hearteyes") and f:
        rise = (0, 4, 8, 12, 16, 20, 24, 28)[f % 8]
        _heart(c, cx + 34, cy - 18 - rise, 2)


def _kiss(c: Canvas, look: Look, partner: Look, f: int = 0) -> None:
    seat_y = 86
    draw_person(c, 42, seat_y, look)
    draw_person(c, 62, seat_y, partner)
    rise = (0, 3, 6, 9, 12, 15, 18, 21)[f % 8] if f else 0
    _bitmap(c, LIPS, 52, 18 - rise, 2, colour("terracotta"))


def _miss(c: Canvas, look: Look, f: int = 0) -> None:
    draw_person(c, 53, 86, look)
    ink = colour("ink")
    _bitmap(c, CLOUD, 40, 6, 6, colour("paper_light"))
    for i, rx in enumerate((46, 60, 74, 86)):                              # rain that falls
        drop = ((f + i * 2) % 8) * 2 if f else (i % 2) * 4
        c.box(rx, 34 + drop, 2, 5, colour("starlight"))
    _heart(c, 92, 60, 2)
    c.box(90, 66, 1, 1, ink)


def _love(c: Canvas, f: int = 0) -> None:
    big = 7 + (1 if f and f % 4 in (1, 2) else 0)
    _heart(c, 64, 52, big)
    for i, (dx, dy) in enumerate(((-38, -26), (36, -30), (40, 22))):
        if not f or (f + i) % 4:
            _heart(c, 64 + dx, 52 + dy, 2)


def _flowers(c: Canvas, cx: int, top: int, count: int, f: int = 0) -> None:
    ink = colour("ink")
    names = ("terracotta", "butter", "paper_light")
    offsets = (0,) if count == 1 else (-16, 0, 16)
    for i, dx in enumerate(offsets):
        sway = (0, 1, 0, -1)[(f + i) % 4] if f else 0
        c.box(cx + dx - 1 + sway, top + 14, 3, 40 - abs(dx), colour("sage"))   # stems
        _bitmap(c, TULIP, cx + dx - 7 + sway, top + abs(dx) // 2, 3, colour(names[i % 3]))
    if count > 1:
        c.outlined(cx - 20, top + 44, 40, 12, colour("cocoa"), ink)           # the wrap


def _sorry(c: Canvas, look: Look, f: int = 0) -> None:
    draw_person(c, 44, 84, look)
    _flowers(c, 78, 40, 1, f)


# kind -> how to draw it. Each takes (canvas, look, partner look, frame).
ART = {
    "wave": lambda c, l, p, f: _wave(c, l, f),
    "couch": lambda c, l, p, f: _couch(c, 22, 66, l, empty_seat=True),
    "together": lambda c, l, p, f: _couch(c, 22, 66, l, empty_seat=False, partner=p),
    "popcorn": lambda c, l, p, f: _popcorn(c, 64, 34, f),
    "heart": lambda c, l, p, f: _heart(c, 64, 46, 7 + (1 if f % 4 in (1, 2) else 0) if f else 7),
    "letter": lambda c, l, p, f: _letter(c, 64, 46, f),
    "hug": lambda c, l, p, f: _hug(c, l, p, f),
    "morning": lambda c, l, p, f: (_sun(c, 44, 40), _mug(c, 82, 48, f)),
    "night": lambda c, l, p, f: _moon(c, 56, 50, f),
    "coffee": lambda c, l, p, f: _mug(c, 60, 40, f),
    "game": lambda c, l, p, f: _controller(c, 64, 46),
    "song": lambda c, l, p, f: _vinyl(c, 56, 50, f),
    "proud": lambda c, l, p, f: _star(c, 64, 46, f),
    "days": lambda c, l, p, f: _calendar(c, 64, 50),
    "warm": lambda c, l, p, f: _mini_fire(c, 64, 86, f),
    "kiss": lambda c, l, p, f: _kiss(c, l, p, f),
    "miss": lambda c, l, p, f: _miss(c, l, f),
    "love": lambda c, l, p, f: _love(c, f),
    "sorry": lambda c, l, p, f: _sorry(c, l, f),
    "thanks": lambda c, l, p, f: _flowers(c, 64, 26, 3, f),
    "blush": lambda c, l, p, f: _face(c, 64, 46, "blush", f),
    "hearteyes": lambda c, l, p, f: _face(c, 64, 46, "hearteyes", f),
    "smooch": lambda c, l, p, f: _face(c, 64, 46, "kiss", f),
    "sad": lambda c, l, p, f: _face(c, 64, 46, "sad", f),
    "excited": lambda c, l, p, f: _face(c, 64, 46, "excited", f),
    "sleepy": lambda c, l, p, f: _face(c, 64, 46, "sleepy", f),
}


def _finish(art: Image.Image, caption: str) -> Image.Image:
    """Scale the art up, add the caption and a white sticker edge on a clear background."""
    k = cfg()
    size = k["sticker_px"]
    image = art.resize((size, size), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(image)
    face, text_size = font(56, "Bold"), 56
    while draw.textlength(caption, font=face) > size - 60:
        text_size -= 4
        face = font(text_size, "Bold")
    draw.text((size / 2, size - 62), caption, font=face, fill=colour("ink"), anchor="mm",
              stroke_width=8, stroke_fill=colour("paper_light"))
    edge = image.getchannel("A").filter(ImageFilter.MaxFilter(k["sticker_outline"] * 2 + 1))
    out = Image.new("RGBA", image.size, (255, 255, 255, 0))
    out.paste(Image.new("RGBA", image.size, (255, 255, 255, 255)), mask=edge)
    out.alpha_composite(image)
    return out


def sticker(kind: str, caption: str, colourway: int, frame: int = 0) -> Image.Image:
    """One 512 x 512 sticker. Frame 0 is the still version; later frames animate it."""
    if kind not in ART:
        raise ValueError(f"Unknown sticker {kind!r}")
    look, partner = LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)]
    art = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
    ART[kind](canvas_on(art), look, partner, frame)
    return _finish(art, caption)


def write_stickers(captions: dict[str, str], colourway: int, folder: Path, prefix: str = "sticker") -> list[Path]:
    """Still stickers: a WebP for WhatsApp and a PNG preview each."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for kind, caption in captions.items():
        image = sticker(kind, caption, colourway)
        webp = folder / f"{prefix}-{kind}.webp"
        image.save(webp, "WEBP", quality=80, method=2)
        image.save(folder / f"{prefix}-{kind}.png")
        paths.append(webp)
    return paths


def write_moving_stickers(captions: dict[str, str], colourway: int, folder: Path, prefix: str = "moving") -> list[Path]:
    """Animated stickers: an animated WebP for WhatsApp and a GIF to send or preview."""
    k = cfg()
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for kind, caption in captions.items():
        frames = [sticker(kind, caption, colourway, f) for f in range(1, k["moving_frames"] + 1)]
        webp = folder / f"{prefix}-{kind}.webp"
        frames[0].save(webp, "WEBP", save_all=True, append_images=frames[1:], duration=k["moving_frame_ms"],
                       loop=0, quality=70, method=2)
        gif_frames = [_on_white(f) for f in frames]
        gif_frames[0].save(folder / f"{prefix}-{kind}.gif", save_all=True, append_images=gif_frames[1:],
                           duration=k["moving_frame_ms"], loop=0, disposal=2)
        paths.append(webp)
    return paths


def _on_white(image: Image.Image) -> Image.Image:
    """A GIF has no soft edges, so the sticker goes on a white background, like a WhatsApp GIF."""
    out = Image.new("RGB", image.size, (255, 255, 255))
    out.paste(image, mask=image.getchannel("A"))
    return out


# ---------- cards ----------

def _movie_scene(look: Look, partner: Look, height: int = 118) -> Image.Image:
    width, ink = 160, colour("ink")
    floor = height - FLOOR_GAP
    c = Canvas(width, height, mix(colour("starlight"), ink, 0.35))
    c.box(0, floor, width, FLOOR_GAP, mix(colour("cocoa"), ink, 0.35))
    c.box(0, floor, width, 2, ink)
    c.outlined(34, 8, 92, 52, ink, ink)                             # the screen
    c.box(37, 11, 86, 46, colour("starlight"))
    c.box(37, 40, 86, 17, mix(colour("sage"), colour("starlight"), 0.4))
    c.box(98, 16, 8, 8, colour("paper_light"))                      # a moon on screen
    for sx, sy in ((48, 18), (62, 28), (80, 16), (112, 30)):
        c.box(sx, sy, 1, 1, colour("butter"))
    c.glow(80, 40, 60, colour("paper_light"), 0.12)
    _couch(c, 38, floor - SEAT_DROP, look, empty_seat=True)
    c.glow(98, floor - 14, 20, colour("butter"), 0.45)
    return c.image


def _night_scene(look: Look, partner: Look, height: int = 118) -> Image.Image:
    image = draw_scene(height, look)
    shade = Image.new("RGB", image.size, colour("starlight"))
    image = Image.blend(image, shade, 0.35)
    c = canvas_on(image)
    _moon(c, 98, 24, cut=image.getpixel((93, 26)), r=4)             # a crescent in the window
    return image


def _game_scene(look: Look, partner: Look, height: int = 118) -> Image.Image:
    width, ink = 160, colour("ink")
    floor = height - FLOOR_GAP
    c = Canvas(width, height, mix(colour("sage"), ink, 0.45))
    c.box(0, floor, width, FLOOR_GAP, colour("cocoa"))
    c.box(0, floor, width, 2, ink)
    c.outlined(44, 10, 72, 46, colour("paper_light"), ink)          # a board on the table: noughts and crosses
    for i in (1, 2):
        c.box(44 + i * 24, 14, 1, 38, ink)
        c.box(48, 10 + i * 15, 64, 1, ink)
    for (gx, gy, name) in ((0, 0, "terracotta"), (1, 1, "starlight"), (2, 0, "terracotta"), (0, 2, "starlight")):
        c.outlined(50 + gx * 24, 14 + gy * 15, 10, 9, colour(name), ink)
    _couch(c, 38, floor - SEAT_DROP, look, empty_seat=True)
    c.glow(98, floor - 14, 20, colour("butter"), 0.45)
    return c.image


def _letter_scene(look: Look, partner: Look, height: int = 118) -> Image.Image:
    width, ink = 160, colour("ink")
    c = Canvas(width, height, mix(colour("terracotta"), colour("paper"), 0.55))
    for x in range(0, width, 10):
        c.box(x, 0, 1, height, mix(colour("terracotta"), colour("paper"), 0.45))
    c.outlined(30, 14, 100, 90, colour("paper_light"), ink)           # an open letter
    for row in range(6):
        c.box(40, 34 + row * 10, 80 - (row % 3) * 12, 2, mix(colour("paper"), ink, 0.25))
    c.outlined(40, 20, 44, 8, colour("butter"), ink)
    _heart(c, 116, 92, 2)
    return c.image


SCENES = {"movie": _movie_scene, "night": _night_scene, "game": _game_scene, "letter": _letter_scene}
CARD_SIZES = {"square": (1, 1), "story": (9, 16)}


def write_card(kind: str, inviter: str, words: dict, colourway: int, folder: Path) -> list[Path]:
    """One card in two sizes: square for chats, and story for WhatsApp Status."""
    look, partner = LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)]
    width = cfg()["card_px"]
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for label, (rw, rh) in CARD_SIZES.items():
        height = width * rh // rw
        card = Image.new("RGB", (width, height), colour("paper"))
        draw = ImageDraw.Draw(card)
        scene = SCENES[kind](look, partner)
        scene = scene.resize((scene.width * PIXEL, scene.height * PIXEL), Image.Resampling.NEAREST)
        x, y = (width - scene.width) // 2, 60 if label == "square" else 300
        frame = (x - BORDER, y - BORDER, x + scene.width + BORDER - 1, y + scene.height + BORDER - 1)
        draw.rectangle([v + SHADOW for v in frame], fill=colour("cocoa"))
        draw.rectangle(frame, fill=colour("ink"))
        card.paste(scene, (x, y))
        base = y + scene.height
        gap = min((height - base) / 4, 110 if label == "square" else 150)
        _centred(draw, round(base + gap * 1.2), words["headline"].format(inviter=inviter), 72, colour("ink"), width, "Bold")
        _centred(draw, round(base + gap * 2.2), words["line"], 48, colour("terracotta"), width, "Medium")
        _centred(draw, round(base + gap * 3.1), words["site"], 34, colour("cocoa"), width, "Regular")
        path = folder / f"card-{kind}-{label}.png"
        card.save(path)
        paths.append(path)
    return paths


def write_movie_card(inviter: str, words: dict, colourway: int, folder: Path, stem: str = "movie-card") -> Path:
    """The square movie-night card (kept for the walkthrough and older callers)."""
    square = write_card("movie", inviter, words, colourway, folder)[0]
    target = folder / f"{stem}.png"
    shutil.copy(square, target)
    return target


# ---------- sweet notes ----------

def _wrap(draw: ImageDraw.ImageDraw, text: str, face, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=face) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + [line] if line else lines


def note_card(note: dict, colourway: int) -> Image.Image:
    """A wide note: the pixel art on the left, a label tag and the line on the right."""
    w, h = cfg()["note_px"]
    look, partner = LOOKS[colourway % len(LOOKS)], LOOKS[(colourway + 1) % len(LOOKS)]
    card = Image.new("RGB", (w, h), colour("paper"))
    draw = ImageDraw.Draw(card)
    pad, shadow = 28, 14
    draw.rectangle([pad + shadow, pad + shadow, w - pad + shadow - 14, h - pad + shadow - 14], fill=colour("ink"))
    draw.rectangle([pad, pad, w - pad - 14, h - pad - 14], fill=colour("paper_light"), outline=colour("ink"), width=5)
    art = Image.new("RGBA", (STICKER_ART, STICKER_ART), (0, 0, 0, 0))
    ART[note["art"]](canvas_on(art), look, partner, 0)
    side = h - 2 * pad - 70
    art = art.resize((side, side), Image.Resampling.NEAREST)
    card.paste(art, (pad + 30, pad + 22), art)
    left, right = pad + side + 70, w - pad - 60
    tag = font(34, "Bold")
    label = note["label"].upper()
    tw = draw.textlength(label, font=tag)
    draw.rectangle([left, 90, left + tw + 56, 150], fill=colour("terracotta"), outline=colour("ink"), width=4)
    draw.text((left + 28 + tw / 2, 120), label, font=tag, fill=colour("paper_light"), anchor="mm")
    size = 44
    face = font(size, "Medium")
    lines = _wrap(draw, f"\u201c{note['line']}\u201d", face, right - left)
    while len(lines) > 4:
        size -= 4
        face = font(size, "Medium")
        lines = _wrap(draw, f"\u201c{note['line']}\u201d", face, right - left)
    for i, line in enumerate(lines):
        draw.text((left, 186 + i * (size + 16)), line, font=face, fill=colour("ink"))
    return card


def write_notes(notes: list[dict], colourway: int, folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for note in notes:
        path = folder / f"note-{note['key']}.png"
        note_card(note, colourway).save(path)
        paths.append(path)
    return paths
