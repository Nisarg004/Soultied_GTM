"""The link-preview card: a pixel room with an empty seat, sized for WhatsApp and other chat apps (1200 x 630)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from doorway.page import copy
from gtm.config import settings
from gtm.factory import clean_name
from gtm.render.room_card import BORDER, LOOKS, SHADOW, colour, drawable, draw_scene, font

WIDTH, HEIGHT = 1200, 630
SCALE = 4
LEFT = 48


def _wrap(draw: ImageDraw.ImageDraw, text: str, size: int, weight: str, width: int) -> tuple[list[str], int]:
    """Greedy word wrap that shrinks the type if one word is too wide."""
    while True:
        face = font(size, weight)
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=face) <= width:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
        if all(draw.textlength(item, font=face) <= width for item in lines) or size <= 24:
            return lines, size
        size -= 2


def render_share_card(name: str | None, colourway: int, folder: Path, stem: str) -> Path:
    words = copy()
    inviter = clean_name(name, words["fallback_name"])
    if not drawable(inviter):
        inviter = words["fallback_name"]
    card = Image.new("RGB", (WIDTH, HEIGHT), colour("paper"))
    draw = ImageDraw.Draw(card)

    scene = draw_scene(118, LOOKS[colourway % len(LOOKS)])
    scene = scene.resize((scene.width * SCALE, scene.height * SCALE), Image.Resampling.NEAREST)
    top = (HEIGHT - scene.height) // 2 - 8
    frame = (LEFT - BORDER, top - BORDER, LEFT + scene.width + BORDER - 1, top + scene.height + BORDER - 1)
    draw.rectangle([v + SHADOW for v in frame], fill=colour("cocoa"))
    draw.rectangle(frame, fill=colour("ink"))
    card.paste(scene, (LEFT, top))

    x = LEFT + scene.width + 56
    room = WIDTH - x - 40
    lines, size = _wrap(draw, words["og"]["title"].format(inviter=inviter), 60, "Bold", room)
    y = 150
    for line in lines:
        draw.text((x, y), line, font=font(size, "Bold"), fill=colour("ink"), anchor="lm")
        y += size + 10
    draw.text((x, y + 30), words["og"]["card_line"], font=font(34, "Medium"), fill=colour("terracotta"), anchor="lm")
    draw.text((x, y + 86), words["og"]["card_site"], font=font(30, "Regular"), fill=colour("cocoa"), anchor="lm")

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem}.png"
    card.save(path, optimize=True)
    if path.stat().st_size > settings()["doorway"]["og_max_bytes"]:
        raise ValueError(f"{path.name} is over WhatsApp's preview size limit")
    return path
