"""Room card: the inviter on a pixel couch beside a glowing empty seat. All the art is drawn here."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFont

from gtm import config
from gtm.config import ROOT, brand
from gtm.factory import clean_name, shared_text

SIZES = {"square": (1080, 1080), "story": (1080, 1920)}
SCENE_WIDTH = 160   # art pixels; each one becomes a PIXEL x PIXEL block
PIXEL = 6
BORDER = 6
SHADOW = 14
RGB = tuple[int, int, int]


class Look(NamedTuple):
    skin: str
    hair: str
    top: str       # a palette name
    trousers: str  # a palette name
    long_hair: bool


LOOKS = (
    Look("#C98F63", "#3A2520", "sage", "cocoa", True),
    Look("#A86F49", "#2B1E1C", "terracotta", "starlight", False),
    Look("#E6BC92", "#7A4A2C", "butter", "starlight", True),
    Look("#7E4F35", "#2B1E1C", "paper_light", "cocoa", False),
    Look("#F0D0A8", "#A8703C", "terracotta", "cocoa", False),
    Look("#A86F49", "#4A2E22", "starlight", "sage", True),
    Look("#E6BC92", "#2B1E1C", "sage", "starlight", False),
    Look("#7E4F35", "#3A2520", "butter", "terracotta", True),
)


def rgb(value: str) -> RGB:
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def colour(name: str) -> RGB:
    return rgb(brand()["palette"][name])


def mix(a: RGB, b: RGB, amount: float) -> RGB:
    r, g, bl = (round(x + (y - x) * amount) for x, y in zip(a, b))
    return r, g, bl


class Canvas:
    def __init__(self, width: int, height: int, fill: RGB) -> None:
        self.image = Image.new("RGB", (width, height), fill)
        self._draw = ImageDraw.Draw(self.image)

    def box(self, x: int, y: int, w: int, h: int, fill: RGB) -> None:
        self._draw.rectangle((x, y, x + w - 1, y + h - 1), fill=fill)

    def outlined(self, x: int, y: int, w: int, h: int, fill: RGB, line: RGB) -> None:
        self.box(x, y, w, h, line)
        self.box(x + 1, y + 1, w - 2, h - 2, fill)

    def glow(self, cx: int, cy: int, radius: int, tint: RGB, strength: float) -> None:
        """A stepped glow with hard edges, so it still reads as pixel art."""
        pixels = self.image.load()
        assert pixels is not None
        for y in range(max(0, cy - radius), min(self.image.height, cy + radius)):
            for x in range(max(0, cx - radius), min(self.image.width, cx + radius)):
                distance = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / radius
                if distance < 1:
                    amount = strength * (3 - int(distance * 3)) / 3
                    pixels[x, y] = mix(pixels[x, y], tint, amount)  # type: ignore[index,arg-type]


def draw_person(c: Canvas, x: int, seat_y: int, look: Look) -> None:
    """A seated character, 22 wide. `seat_y` is the top of the cushion."""
    ink, skin, hair = colour("ink"), rgb(look.skin), rgb(look.hair)
    top, legs = colour(look.top), colour(look.trousers)
    head = seat_y - 37
    # Hair behind the head, then the head itself.
    if look.long_hair:
        c.outlined(x - 1, head + 2, 24, 25, hair, ink)
    c.outlined(x + 1, head - 2, 20, 14, hair, ink)
    c.box(x + 5, head - 3, 12, 1, ink)
    c.outlined(x + 3, head + 3, 16, 17, skin, ink)
    c.box(x + 3, head, 16, 5, hair)
    c.box(x + 4, head + 5, 5, 2, hair)
    # Eyes, cheeks and a small smile.
    for eye in (6, 14):
        c.box(x + eye, head + 11, 2, 3, ink)
    blush = mix(skin, colour("terracotta"), 0.55)
    c.box(x + 4, head + 15, 2, 1, blush)
    c.box(x + 16, head + 15, 2, 1, blush)
    c.box(x + 9, head + 15, 1, 1, ink)
    c.box(x + 10, head + 16, 3, 1, ink)
    c.box(x + 13, head + 15, 1, 1, ink)
    # Body, arms, hands, legs and shoes.
    c.outlined(x + 2, head + 20, 18, 18, top, ink)
    shade = mix(top, ink, 0.25)
    c.box(x + 5, head + 25, 1, 11, shade)
    c.box(x + 16, head + 25, 1, 11, shade)
    c.box(x + 7, head + 33, 8, 3, skin)
    c.outlined(x + 2, seat_y, 9, 17, legs, ink)
    c.outlined(x + 11, seat_y, 9, 17, legs, ink)
    c.outlined(x + 1, seat_y + 16, 10, 5, colour("cocoa"), ink)
    c.outlined(x + 11, seat_y + 16, 10, 5, colour("cocoa"), ink)


def _window(c: Canvas, x: int, y: int) -> None:
    ink, frame = colour("ink"), colour("cocoa")
    c.outlined(x, y, 40, 32, frame, ink)
    c.box(x + 3, y + 3, 34, 26, colour("starlight"))
    c.box(x + 26, y + 6, 6, 8, colour("paper_light"))
    c.box(x + 25, y + 5, 4, 6, colour("starlight"))
    for sx, sy in ((6, 7), (12, 20), (9, 14), (30, 23), (22, 24)):
        c.box(x + sx, y + sy, 1, 1, colour("butter"))
    c.box(x + 19, y + 3, 2, 26, frame)
    c.box(x + 3, y + 15, 34, 2, frame)


def _fireplace(c: Canvas, x: int, floor: int) -> None:
    ink, brick = colour("ink"), mix(colour("cocoa"), colour("terracotta"), 0.45)
    c.outlined(x, floor - 48, 34, 50, brick, ink)
    for row in range(5):
        c.box(x + 1, floor - 40 + row * 9, 32, 1, mix(brick, ink, 0.35))
    c.outlined(x - 2, floor - 52, 38, 6, colour("cocoa"), ink)
    c.outlined(x + 6, floor - 32, 22, 32, ink, ink)
    for offset, width, height, name in ((0, 14, 12, "terracotta"), (2, 10, 17, "terracotta"),
                                        (4, 6, 12, "butter"), (6, 3, 7, "paper_light")):
        c.box(x + 10 + offset, floor - 4 - height, width, height, colour(name))
    c.box(x + 8, floor - 4, 18, 3, colour("cocoa"))
    c.glow(x + 17, floor - 12, 26, colour("butter"), 0.22)
    c.outlined(x + 5, floor - 60, 7, 8, colour("sage"), ink)       # mug
    c.outlined(x + 20, floor - 63, 9, 11, colour("paper"), ink)    # frame
    c.box(x + 22, floor - 60, 5, 5, colour("terracotta"))


def draw_scene(height: int, look: Look) -> Image.Image:
    ink = colour("ink")
    wall = mix(colour("starlight"), colour("cocoa"), 0.42)
    floor = height - 34
    c = Canvas(SCENE_WIDTH, height, wall)
    for x in range(0, SCENE_WIDTH, 10):
        c.box(x, 0, 1, floor, mix(wall, colour("paper"), 0.05))
    c.box(0, floor, SCENE_WIDTH, 34, colour("cocoa"))
    c.box(0, floor, SCENE_WIDTH, 2, ink)
    for x in range(0, SCENE_WIDTH, 22):
        c.box(x, floor + 2, 1, 32, mix(colour("cocoa"), ink, 0.3))

    names = ("butter", "terracotta", "sage", "paper")
    for i, x in enumerate(range(3, SCENE_WIDTH, 11)):   # string lights
        sag = (2, 4, 5, 4)[i % 4]
        c.box(x - 3, sag, 11, 1, ink)
        c.box(x, sag + 1, 3, 4, colour(names[i % 4]))

    _window(c, 88, max(14, floor - 96))
    c.outlined(40, floor + 12, 118, 17, mix(colour("terracotta"), colour("paper"), 0.35), ink)   # rug
    for x in range(44, 154, 6):
        c.box(x, floor + 15, 3, 1, colour("paper_light"))
        c.box(x + 2, floor + 25, 3, 1, colour("paper_light"))
    _fireplace(c, 4, floor)

    sofa, dark = colour("terracotta"), mix(colour("terracotta"), ink, 0.3)
    seat_y = floor - 4
    c.box(54, seat_y + 18, 4, 5, ink)
    c.box(142, seat_y + 18, 4, 5, ink)
    c.outlined(54, seat_y - 30, 92, 44, dark, ink)            # back
    c.outlined(58, seat_y - 27, 42, 28, sofa, ink)
    c.outlined(100, seat_y - 27, 42, 28, sofa, ink)
    c.outlined(48, seat_y - 14, 12, 33, sofa, ink)            # arms
    c.outlined(140, seat_y - 14, 12, 33, sofa, ink)
    for x in (59, 100):
        c.outlined(x, seat_y, 41, 10, mix(sofa, colour("paper"), 0.18), ink)
    c.box(60, seat_y + 10, 80, 8, dark)

    c.glow(121, seat_y - 10, 25, colour("butter"), 0.55)      # the empty seat
    for dx in range(0, 34, 4):                                # dashed outline: someone belongs here
        c.box(104 + dx, seat_y - 24, 2, 1, colour("paper_light"))
        c.box(104 + dx, seat_y - 3, 2, 1, colour("paper_light"))
    for dy in range(0, 20, 4):
        c.box(104, seat_y - 24 + dy, 1, 2, colour("paper_light"))
        c.box(137, seat_y - 24 + dy, 1, 2, colour("paper_light"))
    c.outlined(113, seat_y - 18, 15, 12, colour("butter"), ink)   # a cushion that saves the seat
    c.box(116, seat_y - 13, 9, 1, colour("paper_light"))
    draw_person(c, 69, seat_y, look)
    return c.image


def font(size: int, weight: str = "Regular") -> ImageFont.FreeTypeFont:
    # The basic layout has no ligatures. This font's "fi" ligature looks like an "A" ("SoAa").
    face = ImageFont.truetype(str(ROOT / brand()["font"]), size, layout_engine=ImageFont.Layout.BASIC)
    face.set_variation_by_name(weight)
    return face


def drawable(text: str) -> bool:
    """False if the font would draw any character as an empty box."""
    face = font(40)
    missing = bytes(face.getmask("\uffff"))
    return all(ch == " " or bytes(face.getmask(ch)) != missing for ch in text)


def _centred(draw: ImageDraw.ImageDraw, y: int, text: str, size: int, fill: RGB, width: int, weight: str) -> None:
    face = font(size, weight)
    while draw.textlength(text, font=face) > width - 120:   # shrink long names until they fit
        size -= 2
        face = font(size, weight)
    draw.text((width / 2, y), text, font=face, fill=fill, anchor="mm")


def render_card(name: str | None, colourway: int, folder: Path, stem: str) -> list[Path]:
    """Write the square and story cards and return their paths."""
    words = shared_text()["room_card"]
    inviter = clean_name(name, shared_text()["card_name"])
    if not drawable(inviter):
        inviter = shared_text()["card_name"]
    look = LOOKS[colourway % len(LOOKS)]
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for label, (width, height) in SIZES.items():
        card = Image.new("RGB", (width, height), colour("paper"))
        draw = ImageDraw.Draw(card)
        scene = draw_scene(118 if label == "square" else 176, look)
        scene = scene.resize((scene.width * PIXEL, scene.height * PIXEL), Image.Resampling.NEAREST)
        x, y = (width - scene.width) // 2, 60 if label == "square" else 240
        frame = (x - BORDER, y - BORDER, x + scene.width + BORDER - 1, y + scene.height + BORDER - 1)
        draw.rectangle([v + SHADOW for v in frame], fill=colour("cocoa"))
        draw.rectangle(frame, fill=colour("ink"))
        card.paste(scene, (x, y))
        base = y + scene.height
        gap = min((height - base) / 4, 110)
        text = words["headline"].format(inviter=inviter)
        _centred(draw, round(base + gap * 1.2), text, 72, colour("ink"), width, "Bold")
        _centred(draw, round(base + gap * 2.2), words["line"], 48, colour("terracotta"), width, "Medium")
        _centred(draw, round(base + gap * 3.1), words["site"], 34, colour("cocoa"), width, "Regular")
        path = folder / f"{stem}-{label}.png"
        card.save(path)
        paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="also draw all 8 colourways")
    args = parser.parse_args()
    folder = config.OUT / "cards"
    paths = render_card("Aanya", 0, folder, "demo-aanya")
    if args.demo:
        for i in range(1, len(LOOKS)):
            paths += render_card(None, i, folder, f"demo-look-{i}")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
