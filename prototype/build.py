"""Build the data and pictures for the clickable Soultied prototype (prototype/index.html).

    python -m prototype.build          # needs data/demo.db, so run the demo once first

It writes prototype/generated/: room pictures drawn with our own pixel renderer, the partner pages
(A, B, C) for Aanya and Rohan, the room cards, and data.js holding one real draft per trigger,
taken from the demo database. Everything is synthetic, like the rest of the demo.
"""
from __future__ import annotations

import json

import yaml
import shutil
import sqlite3
from pathlib import Path

from PIL import ImageDraw

from doorway.build import build_all
from doorway.page import copy as doorway_copy
from invite_kit.build import build_all as build_kits
from invite_kit.activation import share_rows
from prototype.games import write_game_stickers, write_games, write_sets
from invite_kit.page import copy as kit_copy, invite_link
from gtm.config import ROOT, brand
from gtm.render.room_card import LOOKS, Canvas, colour, draw_person, draw_scene, mix

OUT = ROOT / "prototype" / "generated"
DB = ROOT / "data" / "demo.db"
COUPLE = "plc_aanya_rohan"
SCALE = 6
HEIGHT = 118

# What each trigger is, in plain words, and which part of the app it belongs to.
TRIGGERS = {
    "S0": ("Seat", "Invite not shared yet", "Place built, but the invite link was never shared."),
    "S1": ("Seat", "Invite waiting", "Invite shared, partner hasn't joined after about 6 hours."),
    "S2": ("Seat", "Try a watch party", "Still no partner after about 2 days: offer a way in without a room."),
    "S3": ("Seat", "Last reminder", "About 5 days: one last, gentle idea. Then the machine stops."),
    "W1": ("Week 1", "Day 1: first letter", "Both seats taken: point them to today's letter."),
    "W2": ("Week 1", "Day 2: a game", "Suggest one of the five free games."),
    "W3": ("Week 1", "Day 3: movie night", "Suggest a first movie night."),
    "W4": ("Week 1", "Day 5: the fire", "Explain the fire, the days you both showed up."),
    "W5": ("Week 1", "Day 7: one week", "A small recap of their first week."),
    "K1": ("Keep", "Plus offer", "Hit a free limit while both are active."),
    "K3": ("Keep", "Quiet week", "Neither has visited for 7 days: one gentle hello."),
}


def _canvas_on(image) -> Canvas:
    c = Canvas.__new__(Canvas)
    c.image = image
    c._draw = ImageDraw.Draw(image)
    return c


def _rooms(height: int):
    """The room with Rohan's seat saved, and the same room with both of them on the couch."""
    alone = draw_scene(height, LOOKS[0])
    together = alone.copy()
    c = _canvas_on(together)
    ink, sofa = colour("ink"), colour("terracotta")
    seat_y = height - 34 - 4
    c.box(100, seat_y - 30, 42, 50, mix(sofa, ink, 0.3))   # paint over the glow, cushion and dashes
    c.outlined(100, seat_y - 27, 42, 28, sofa, ink)
    c.outlined(100, seat_y, 41, 10, mix(sofa, colour("paper"), 0.18), ink)
    c.box(100, seat_y + 10, 40, 8, mix(sofa, ink, 0.3))
    c.box(140, seat_y - 14, 1, 33, ink)
    draw_person(c, 110, seat_y, LOOKS[1])
    return alone, together


def room_pictures() -> None:
    alone, together = _rooms(HEIGHT)
    for name, image in (("room_alone", alone), ("room_together", together)):
        image.resize((image.width * SCALE, image.height * SCALE), resample=0).save(OUT / f"{name}.png")


APP_ROOM_HEIGHT = 196     # art pixels: a tall room for the app's home screen (the scene is 160 wide)
APP_ROOM_SCALE = 4


def app_rooms() -> None:
    """The home screen's room: taller than the card, with things on the walls and a letter on the table."""
    for name, image in zip(("app_room_alone", "app_room_together"), _rooms(APP_ROOM_HEIGHT)):
        c = _canvas_on(image)
        ink, floor = colour("ink"), APP_ROOM_HEIGHT - 34
        c.outlined(12, 34, 30, 22, colour("cocoa"), ink)                      # a framed heart
        c.box(15, 37, 24, 16, colour("paper_light"))
        for dx, dy, w in ((22, 41, 3), (27, 41, 3), (21, 42, 11), (22, 44, 9), (24, 46, 5), (26, 48, 1)):
            c.box(dx, dy, w, 2 if w > 3 else 1, colour("terracotta"))
        c.outlined(50, 26, 18, 24, colour("cocoa"), ink)                       # a little plant print
        c.box(53, 29, 12, 18, colour("paper"))
        c.box(58, 32, 2, 13, colour("sage"))
        for y in range(33, 44, 3):
            c.box(55, y, 3, 1, colour("sage")); c.box(60, y + 1, 3, 1, colour("sage"))
        c.outlined(136, 30, 18, 16, colour("cocoa"), ink)                      # a photo of the two of them
        c.box(139, 33, 12, 10, mix(colour("butter"), colour("paper"), 0.4))
        c.box(141, 37, 3, 6, colour("sage")); c.box(146, 37, 3, 6, colour("terracotta"))
        c.box(152, 60, 2, floor - 60, ink)                                     # a floor lamp
        c.outlined(145, 52, 15, 10, colour("butter"), ink)
        c.outlined(66, floor + 17, 70, 5, mix(colour("cocoa"), ink, 0.2), ink)  # a low table with a letter on it
        c.box(70, floor + 22, 3, 8, ink); c.box(129, floor + 22, 3, 8, ink)
        c.outlined(94, floor + 12, 14, 9, colour("paper_light"), ink)
        c.box(99, floor + 15, 4, 3, colour("terracotta"))
        c.outlined(116, floor + 11, 7, 7, colour("sage"), ink)                 # and a mug
        image.resize((image.width * APP_ROOM_SCALE, image.height * APP_ROOM_SCALE), resample=0).save(OUT / f"{name}.png")


def partner_pages() -> None:
    for path in build_all():
        if path.parent.name == COUPLE:
            shutil.copy(path, OUT / f"doorway_{path.name}")


def drafts() -> dict:
    if not DB.exists():
        raise SystemExit("No data/demo.db yet. Run the demo once (make demo), then build again.")
    conn = sqlite3.connect(DB)
    found = {}
    for trigger, (stage, label, when) in TRIGGERS.items():
        row = conn.execute(
            "SELECT content, why, channel, card_path, place_id FROM messages WHERE trigger = ? "
            "ORDER BY (place_id = ?) DESC, id LIMIT 1", (trigger, COUPLE)).fetchone()
        if row is None:
            continue
        content, why, channel, card, place = row
        body = json.loads(content)
        card_name = None
        if card and Path(card).exists():
            card_name = f"card_{trigger}.png"
            shutil.copy(card, OUT / card_name)
        found[trigger] = {
            "stage": stage, "label": label, "when": when, "why": why, "channel": channel,
            "subject": body.get("subject", ""), "text": body.get("text", ""),
            "share_text": body.get("share_text", ""), "card_line": body.get("card", ""),
            "card": card_name, "from_demo_couple": place == COUPLE,
        }
    return found


def invite_kit() -> dict:
    """Copy Aanya's invite kit in, and return what Rohan's chat shows."""
    for page in build_kits():
        if page.parent.name == COUPLE:
            shutil.rmtree(OUT / "kit", ignore_errors=True)
            shutil.copytree(page.parent, OUT / "kit")
    og = doorway_copy()["og"]
    night = next(c for c in kit_copy()["cards"] if c["key"] == "night")
    return {"message": kit_copy()["messages"][0]["text"],
            "link": invite_link(f"https://soultied.app/join/demo-{COUPLE.removeprefix('plc_')}", f"kit-{COUPLE}"),
            "preview": {"title": og["title"].format(inviter="Aanya"), "description": og["description"]},
            "night": night["share_text"],
            "night_link": invite_link(f"https://soultied.app/join/demo-{COUPLE.removeprefix('plc_')}",
                                      f"kit-{COUPLE}-night")}


DEMO_YAML = yaml.safe_load((ROOT / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))["activation_demo"]


def activation() -> dict:
    """The moments Aanya can share, each with its hook sticker, its card, its page and a link per app."""
    url = f"https://soultied.app/join/demo-{COUPLE.removeprefix('plc_')}"
    words = kit_copy()["activation"]
    kit = kit_copy()
    extras = {
        "stickers": [{"id": f"s-{k}", "label": v, "src": f"generated/kit/sticker-{k}.png"} for k, v in kit["stickers"].items()],
        "feelings": [{"id": f"f-{k}", "label": v, "src": f"generated/kit/feel-{k}.png"} for k, v in kit["feelings"].items()]
                    + [{"id": f"fm-{k}", "label": v, "src": f"generated/kit/feelmove-{k}.gif", "clear": f"generated/kit/feelmove-{k}.webp"}
                       for k, v in kit["feelings_moving"].items()],
        "notes": [{"id": f"n-{n['key']}", "label": n["label"], "src": f"generated/kit/note-{n['key']}.png", "text": n["line"]}
                  for n in kit["notes"]],
        "gifs": [{"id": f"g-{k}", "label": v, "src": f"generated/kit/moving-{k}.gif", "clear": f"generated/kit/moving-{k}.webp"} for k, v in kit["moving"].items()],
        "cards": [{"id": f"c-{c['key']}", "label": c["label"], "src": f"generated/kit/card-{c['key']}-square.png",
                   "text": c["share_text"]} for c in kit["cards"]],
    }
    games = yaml.safe_load((ROOT / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))["activation_demo"]["games"]
    extras["game"] = write_game_stickers(games["stickers"], colourway=0, folder=OUT / "kit")
    watch = yaml.safe_load((ROOT / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))["activation_demo"]["watch"]
    extras["watch"] = write_game_stickers(watch["stickers"], colourway=0, folder=OUT / "kit", prefix="watch")
    return {"extras": extras,
            "apps": {k: v["label"] for k, v in words["channels"].items()},
            "how": {k: v["how"] for k, v in words["channels"].items()},
            "moments": [{"key": m["key"], "label": m["label"], "hook": m["hook"], "note": m["note"],
                         "button": m["page"]["button"], "heading": m["page"]["heading"].format(inviter="Aanya"),
                         "hook_gif": f"generated/kit/hook-{m['key']}.gif", "hook_png": f"generated/kit/hook-{m['key']}.png",
                         "hook_webp": f"generated/kit/hook-{m['key']}.webp",
                         "story": f"generated/kit/{m['card']}-story.png", "square": f"generated/kit/{m['card']}-square.png",
                         "page": f"generated/kit/activity-{m['key']}.html", "links": m["links"]}
                        for m in share_rows(url, f"kit-{COUPLE}")],
            "games": write_games(yaml.safe_load((ROOT / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))["activation_demo"]["games"]["list"],
                                 inviter="Aanya", invite_url=url, draft_id=f"kit-{COUPLE}", colourway=0, folder=OUT / "kit"),
            "watch": write_games(yaml.safe_load((ROOT / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))["activation_demo"]["watch"]["list"],
                                 inviter="Aanya", invite_url=url, draft_id=f"kit-{COUPLE}", colourway=0, folder=OUT / "kit", prefix="watch"),
            "sets": {**write_sets(DEMO_YAML["games"]["list"], DEMO_YAML["sets"], prefix="game", inviter="Aanya", folder=OUT / "kit"),
                     **write_sets(DEMO_YAML["watch"]["list"], DEMO_YAML["sets"], prefix="watch", inviter="Aanya", folder=OUT / "kit")}}


def sample_couple() -> dict:
    """A painted, made-up selfie of the two (Aanya and Rohan are fictional), for the face-sticker demo. No real face is used."""
    import random
    from PIL import Image, ImageDraw, ImageFilter
    folder = OUT / "studio"
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(7)
    w, h = 960, 720
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):                                   # a warm cafe wall
        t = y / h
        d.line([0, y, w, y], fill=(int(120 + 70 * t), int(80 + 40 * t), int(64 + 20 * t)))
    bokeh = Image.new("RGB", (w, h))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(36):
        x, y, r = rng.randint(0, w), rng.randint(0, 360), rng.randint(16, 46)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=rng.choice([(255, 210, 140), (255, 180, 120), (255, 236, 190)]))
    img = Image.blend(img, bokeh.filter(ImageFilter.GaussianBlur(14)), 0.4)
    d = ImageDraw.Draw(img)
    faces = []
    people = ((335, 330, 118, (214, 160, 122), (40, 26, 24), (138, 154, 114), True),     # Aanya: long hair, green top
              (625, 318, 124, (176, 118, 84), (28, 20, 18), (184, 103, 79), False))      # Rohan: short hair, terracotta top
    for cx, cy, r, skin, hair, top, long_hair in people:
        d.rounded_rectangle([cx - r * 1.5, cy + r * 0.95, cx + r * 1.5, h + 40], int(r * 0.7), fill=top)        # shoulders
        d.rectangle([cx - r * 0.32, cy + r * 0.7, cx + r * 0.32, cy + r * 1.1], fill=tuple(int(v * 0.9) for v in skin))   # neck
        if long_hair:
            d.rounded_rectangle([cx - r * 1.12, cy - r * 0.9, cx + r * 1.12, cy + r * 1.45], int(r * 0.8), fill=hair)
        d.ellipse([cx - r * 0.86, cy - r, cx + r * 0.86, cy + r], fill=skin)                                  # face
        d.ellipse([cx - r * 0.95, cy - r * 1.1, cx + r * 0.95, cy - r * 0.05], fill=hair)                     # hair on top
        d.ellipse([cx - r * 0.8, cy - r * 0.55, cx + r * 0.8, cy + r], fill=skin)
        for ex in (-0.34, 0.34):                                                                             # eyes, brows, blush
            d.ellipse([cx + ex * r - 10, cy - 6, cx + ex * r + 10, cy + 16], fill=(34, 24, 22))
            d.ellipse([cx + ex * r - 3, cy - 2, cx + ex * r + 3, cy + 4], fill=(255, 255, 255))
            d.line([cx + ex * r - 20, cy - 30, cx + ex * r + 18, cy - 34], fill=hair, width=7)
            d.ellipse([cx + ex * r * 1.45 - 22, cy + 28, cx + ex * r * 1.45 + 22, cy + 46], fill=(232, 130, 120))
        d.arc([cx - 36, cy + 20, cx + 36, cy + 66], 15, 165, fill=(120, 40, 40), width=8)                    # smile
        faces.append({"x": round(cx / w, 3), "y": round((cy + 4) / h, 3), "r": round(r * 1.02 / w, 3)})
    img.filter(ImageFilter.GaussianBlur(0.6)).save(folder / "sample-couple.jpg", quality=88)
    return {"src": "generated/studio/sample-couple.jpg", "faces": faces}


def sample_photos() -> list[str]:
    """Two made-up trip photos for the Studio demo, painted here so no real person's photo is used."""
    import random
    from PIL import Image, ImageDraw, ImageFilter
    folder = OUT / "studio"
    folder.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    w, h = 900, 900

    def blend(a, b, t):
        return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

    def couple(d, cx, foot, ink):                     # two silhouettes holding hands
        for dx, tall in ((-34, 210), (34, 190)):
            x = cx + dx
            d.ellipse([x - 22, foot - tall - 44, x + 22, foot - tall], fill=ink)
            d.rounded_rectangle([x - 30, foot - tall, x + 30, foot - 70], 22, fill=ink)
            d.rectangle([x - 22, foot - 80, x - 4, foot], fill=ink)
            d.rectangle([x + 4, foot - 80, x + 22, foot], fill=ink)
        d.line([cx - 8, foot - 120, cx + 8, foot - 120], fill=ink, width=16)

    beach = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(beach)
    for y in range(520):                               # a warm evening sky
        d.line([0, y, w, y], fill=blend((58, 66, 120), (250, 170, 110), y / 520) if y > 120 else blend((40, 44, 96), (58, 66, 120), y / 120))
    glow = Image.new("L", (w, h))
    ImageDraw.Draw(glow).ellipse([340, 330, 600, 590], fill=255)
    beach.paste((255, 226, 160), mask=glow.filter(ImageFilter.GaussianBlur(60)))
    d.ellipse([410, 400, 530, 520], fill=(255, 236, 190))
    for y in range(520, 680):                          # the sea, with light on it
        d.line([0, y, w, y], fill=blend((80, 92, 140), (40, 52, 96), (y - 520) / 160))
    for _ in range(260):
        y = rng.randint(522, 678)
        x = rng.gauss(470, 90 + (y - 520))
        d.line([x - 20, y, x + 20, y], fill=(255, 214, 150), width=2)
    for y in range(680, h):
        d.line([0, y, w, y], fill=blend((214, 170, 120), (170, 120, 84), (y - 680) / 220))
    couple(d, 470, 820, (34, 26, 30))
    beach = beach.filter(ImageFilter.GaussianBlur(1.2))
    beach.save(folder / "sample-beach.jpg", quality=86)

    city = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(city)
    for y in range(h):
        d.line([0, y, w, y], fill=blend((20, 22, 48), (70, 48, 80), y / h))
    for _ in range(30):                                # tall buildings with lit windows
        x, top = rng.randint(-40, w), rng.randint(220, 520)
        bw = rng.randint(60, 130)
        d.rectangle([x, top, x + bw, h], fill=blend((24, 26, 50), (44, 40, 70), rng.random()))
        for wy in range(top + 14, h - 160, 26):
            for wx in range(x + 10, x + bw - 10, 22):
                if rng.random() < 0.45:
                    d.rectangle([wx, wy, wx + 10, wy + 14], fill=(255, 210, 130))
    bokeh = Image.new("RGB", (w, h))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(40):
        x, y, r = rng.randint(0, w), rng.randint(380, 760), rng.randint(14, 40)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=rng.choice([(255, 190, 110), (240, 120, 100), (255, 230, 170)]))
    city = Image.blend(city, bokeh.filter(ImageFilter.GaussianBlur(10)), 0.35)
    d = ImageDraw.Draw(city)
    d.rectangle([0, 780, w, h], fill=(30, 26, 40))
    couple(d, 450, 860, (14, 12, 20))
    city.filter(ImageFilter.GaussianBlur(0.8)).save(folder / "sample-city.jpg", quality=86)
    return ["generated/studio/sample-beach.jpg", "generated/studio/sample-city.jpg"]


LOCK_SIZE = (1080, 2340)          # iPhone 17 Pro screen shape
LOCK_SEED = 7


def lock_wallpaper() -> None:
    """Rohan's lock screen: an original, soft-focus black-and-white of two figures dancing
    on a beach at dusk (drawn here, no photo used). A warmer copy is used for the morning."""
    import random
    from PIL import Image, ImageFilter, ImageOps
    W, H = LOCK_SIZE
    rnd = random.Random(LOCK_SEED)
    img = Image.new("L", (W, H))
    d = ImageDraw.Draw(img)
    horizon = int(H * 0.47)
    for y in range(horizon):                      # dusk sky: deep grey at the top, pale at the horizon
        t = y / horizon
        d.line([(0, y), (W, y)], fill=int(70 + 140 * t ** 1.3))
    shore = int(H * 0.70)
    for y in range(horizon, H):                   # sea, then wet sand that holds the sky's light
        if y < shore:
            t = (y - horizon) / (shore - horizon)
            v = 150 - 40 * t
        else:
            t = (y - shore) / (H - shore)
            v = 175 - 95 * t
        d.line([(0, y), (W, y)], fill=int(v))
    for _ in range(26):                           # breaking wave crests
        y = rnd.randint(horizon + 10, shore)
        x0 = rnd.randint(-200, W // 2)
        d.line([(x0, y), (x0 + rnd.randint(200, 600), y + rnd.randint(-6, 6))], fill=rnd.randint(170, 205), width=rnd.randint(8, 22))
    def limb(dr, pts, w0, w1):                    # a tapered limb through joints, rounded at each joint
        import math
        n = len(pts) - 1
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            a0 = w0 + (w1 - w0) * i / n
            a1 = w0 + (w1 - w0) * (i + 1) / n
            ang = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
            cx, cy = math.cos(ang), math.sin(ang)
            dr.polygon([(x0 + cx * a0 / 2, y0 + cy * a0 / 2), (x1 + cx * a1 / 2, y1 + cy * a1 / 2),
                        (x1 - cx * a1 / 2, y1 - cy * a1 / 2), (x0 - cx * a0 / 2, y0 - cy * a0 / 2)], fill=255)
            dr.ellipse([x1 - a1 / 2, y1 - a1 / 2, x1 + a1 / 2, y1 + a1 / 2], fill=255)
        dr.ellipse([pts[0][0] - w0 / 2, pts[0][1] - w0 / 2, pts[0][0] + w0 / 2, pts[0][1] + w0 / 2], fill=255)

    import math
    her = Image.new("L", (W, H)); h = ImageDraw.Draw(her)
    h.ellipse([328, 1238, 432, 1352], fill=255)                                   # head
    h.ellipse([296, 1232, 430, 1378], fill=255)                                   # hair, swinging back
    h.polygon([(300, 1300), (250, 1350), (275, 1380), (330, 1360)], fill=255)
    h.polygon([(362, 1340), (398, 1340), (402, 1392), (358, 1392)], fill=255)     # neck
    h.ellipse([334, 1380, 426, 1486], fill=255)                                   # shoulders and chest
    h.polygon([(338, 1420), (424, 1424), (412, 1566), (350, 1566)], fill=255)     # waist
    limb(h, [(414, 1402), (458, 1186), (520, 968)], 32, 18)                       # arm up, to his hand
    limb(h, [(342, 1408), (292, 1530), (258, 1640)], 27, 16)                      # other arm, out for balance
    hem = [(560 - 500 * t, 1990 + 26 * math.sin(t * 9.5) + 40 * t) for t in [i / 24 for i in range(25)]]
    h.polygon([(346, 1552), (416, 1552), (470, 1650), (560, 1820), (640, 1960)] + hem + [(70, 1905), (150, 1800), (250, 1680)], fill=255)  # skirt mid-twirl
    limb(h, [(372, 1980), (362, 2160)], 24, 15); limb(h, [(412, 1975), (446, 2150)], 24, 15)
    him = Image.new("L", (W, H)); m = ImageDraw.Draw(him)
    m.ellipse([650, 1148, 770, 1292], fill=255); m.ellipse([642, 1132, 778, 1226], fill=255)   # head, hair
    m.polygon([(688, 1280), (732, 1280), (738, 1336), (682, 1336)], fill=255)     # neck
    m.ellipse([586, 1318, 656, 1408], fill=255); m.ellipse([766, 1322, 836, 1412], fill=255)    # shoulders
    m.polygon([(604, 1336), (818, 1346), (812, 1600), (802, 1724), (626, 1724), (610, 1600)], fill=255)  # open jacket
    limb(m, [(622, 1352), (588, 1162), (540, 970)], 42, 22)                       # arm up, holding hers
    limb(m, [(808, 1362), (842, 1562), (856, 1762)], 37, 22)                      # other arm, relaxed
    m.ellipse([834, 1740, 880, 1800], fill=255)
    limb(m, [(672, 1712), (660, 1940), (652, 2160)], 84, 58); limb(m, [(758, 1712), (772, 1940), (784, 2160)], 84, 58)
    m.ellipse([520, 935, 562, 990], fill=255)                                     # their hands, joined
    her = her.filter(ImageFilter.GaussianBlur(20)).filter(ImageFilter.BoxBlur(6))  # she's moving: a little more blur
    him = him.filter(ImageFilter.GaussianBlur(15))
    from PIL import ImageChops
    mask = ImageChops.lighter(her, him)
    img = Image.composite(Image.new("L", (W, H), 16), img.filter(ImageFilter.GaussianBlur(22)), mask)
    vig = Image.new("L", (W, H), 0); ImageDraw.Draw(vig).ellipse([-W * .35, -H * .1, W * 1.35, H * 1.1], fill=255)
    img = Image.composite(img, img.point(lambda v: int(v * .72)), vig.filter(ImageFilter.GaussianBlur(160)))
    noise = Image.effect_noise((W, H), 26).filter(ImageFilter.GaussianBlur(0.5))
    img = Image.blend(img, noise, 0.08)
    img = ImageOps.autocontrast(img, cutoff=1)
    out = OUT
    img.convert("RGB").save(out / "lock_wall.jpg", quality=86)
    warm = ImageOps.colorize(ImageOps.autocontrast(img.point(lambda v: min(255, int(v * 1.08 + 12)))), "#2b1e1c", "#f6e3c4")
    warm.save(out / "lock_wall_morning.jpg", quality=86)


LOCAL = ROOT / "prototype" / "local"      # your own photos: never committed or exported


def local_wallpaper() -> None:
    """If you dropped your own photo at prototype/local/wallpaper.jpg, fit it to the phone and make
    a warm morning copy next to it. The page layers these over the drawn wallpaper."""
    from PIL import Image, ImageOps
    src = LOCAL / "wallpaper.jpg"
    if not src.exists():
        return
    photo = ImageOps.fit(Image.open(src).convert("RGB"), LOCK_SIZE, Image.LANCZOS, centering=(0.5, 0.5))
    photo.save(LOCAL / "lock_wall.jpg", quality=88)
    grey = ImageOps.grayscale(photo).point(lambda v: min(255, int(v * 1.06 + 14)))
    ImageOps.colorize(grey, "#2b1e1c", "#f6e3c4").save(LOCAL / "lock_wall_morning.jpg", quality=88)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "console" / "static" / "PixelifySans.ttf", OUT / "PixelifySans.ttf")
    room_pictures()
    app_rooms()
    lock_wallpaper()
    local_wallpaper()
    partner_pages()
    data = drafts()
    kit = invite_kit()
    (OUT / "data.js").write_text("window.GTM = " + json.dumps(data, indent=1, ensure_ascii=False) + ";\n"
                                 + "window.KIT = " + json.dumps(kit, ensure_ascii=False) + ";\n"
                                 + "window.ACT = " + json.dumps(activation(), ensure_ascii=False) + ";\n"
                                 + "window.APP = " + json.dumps(yaml.safe_load((ROOT / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8")),
                                                                ensure_ascii=False) + ";\n"
                                 + "window.STUDIO = " + json.dumps({**kit_copy()["studio"], "samples": sample_photos(), "couple": sample_couple(),
                                                                    "palette": brand()["palette"]}, ensure_ascii=False) + ";\n",
                                 encoding="utf-8")
    print(f"Wrote {OUT} ({len(data)} triggers)")


if __name__ == "__main__":
    main()
