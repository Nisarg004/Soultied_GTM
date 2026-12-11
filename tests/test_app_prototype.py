"""The clickable app prototype has every tab, labels the couple as fictional, and runs from local files only."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1] / "prototype"
APP = yaml.safe_load((HERE / "soultied_app.yaml").read_text(encoding="utf-8"))
TABS = ("home", "letters", "watch", "play", "us")


def test_every_tab_has_a_nav_label_a_screen_and_a_note() -> None:
    for tab in TABS:
        assert APP["nav"][tab] and APP[tab]["title"] and APP["page"]["notes"][tab]


def test_the_couple_is_labelled_fictional() -> None:
    assert "made-up" in APP["page"]["fictional"]
    assert "fictional" in (HERE / "soultied.html").read_text(encoding="utf-8")


def test_the_empty_seat_leads_to_the_invite_flow() -> None:
    js = (HERE / "soultied.js").read_text(encoding="utf-8")
    assert 'href="index.html#4"' in js and APP["home"]["invite"]


def test_the_app_page_loads_only_local_files() -> None:
    html = (HERE / "soultied.html").read_text(encoding="utf-8")
    assert not re.search(r'(src|href)="https?://', html)
    js = (HERE / "soultied.js").read_text(encoding="utf-8")
    assert "fetch(" not in js and "XMLHttpRequest" not in js


DEMO = APP["activation_demo"]


def test_activation_demo_has_five_steps_and_a_hint_for_every_state() -> None:
    assert len(DEMO["steps"]) == 5
    js = (HERE / "activation.js").read_text(encoding="utf-8")
    for state in re.findall(r"'(\w+)'", js.split("var STATES = [")[1].split("]")[0]):
        assert state in DEMO["hints"] or state in ("day2open", "answered", "end", "first") , state


def test_every_moment_has_a_first_shared_moment() -> None:
    for key in ("movie", "letter", "game", "seat", "night"):
        assert {"title", "invite", "button", "end", "next"} <= set(DEMO["first"][key])


def test_the_comeback_nudge_is_founder_approved_and_only_after_he_joined() -> None:
    assert "approved" in DEMO["day2"]["push_note"]
    js = (HERE / "activation.js").read_text(encoding="utf-8")
    assert js.index("'joining'") < js.index("'day2'")          # the nudge state comes after he joins


def test_custom_invites_are_made_on_the_phone() -> None:
    assert "uploaded" in DEMO["sheet"]["privacy"]
    js = (HERE / "activation.js").read_text(encoding="utf-8")
    assert "fetch(" not in js and "XMLHttpRequest" not in js


def test_activation_copy_passes_the_brand_guard() -> None:
    from gtm.guard import lint_text

    def strings(node):
        if isinstance(node, str):
            yield node
        elif isinstance(node, dict):
            for v in node.values():
                yield from strings(v)
        elif isinstance(node, list):
            for v in node:
                yield from strings(v)
    bad = {t: lint_text(t) for t in strings(DEMO) if lint_text(t.replace("{pick}", "x").replace("{his}", "x").replace("{hers}", "x"))}
    assert bad == {}


def test_the_sweet_library_has_a_tab_for_every_kind_and_copy_for_it() -> None:
    lib = DEMO["library"]
    assert set(lib["tabs"]) == {"feelings", "gifs", "stickers", "notes", "cards", "game", "watch", "yours"}
    assert "{n}" in lib["count"]
    js = (HERE / "activation.js").read_text(encoding="utf-8")
    assert "data-libtab" in js and "data-go=\"lib\"" in js


def test_the_desktop_version_runs_the_same_journey_with_desktop_words() -> None:
    page = (HERE / "desktop.html").read_text(encoding="utf-8")
    assert 'class="appdemo actdemo desk"' in page and "activation.js" in page and "studio.js" in page
    assert "activation.html" in page                                   # a way back to the phone version
    assert "desktop.html" in (HERE / "activation.html").read_text(encoding="utf-8")
    desk = DEMO["desktop"]
    for key in ("alone", "sent", "chat", "landing", "together", "day2"):
        assert "phone" not in desk["hints"][key].lower(), key       # no phone words on the laptop page
    assert set(desk["what"]) >= {"web", "idle", "landing", "whatsapp", "snapchat", "instagram", "copy"}
    js = (HERE / "activation.js").read_text(encoding="utf-8")
    assert "fetch(" not in js and "XMLHttpRequest" not in js            # still nothing leaves the page


# ---------- games as invites ----------

def _games() -> dict:
    import yaml
    return yaml.safe_load((Path(__file__).resolve().parents[1] / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))["activation_demo"]["games"]


def test_every_game_in_the_app_is_an_invite_with_a_drawing() -> None:
    import yaml
    from prototype.games import DRAW, art
    app = yaml.safe_load((Path(__file__).resolve().parents[1] / "prototype" / "soultied_app.yaml").read_text(encoding="utf-8"))
    names = {g[0] for g in app["play"]["games_live"] + app["play"]["games_anytime"]}
    games = _games()["list"]
    assert {g["name"] for g in games} == names                       # the Play tab and the invites list the same games
    for g in games:
        assert g["key"] in DRAW and g["mode"] in ("live", "anytime")
        assert art(g["key"]).getbbox() is not None                   # something is drawn


def test_game_copy_passes_the_brand_guard() -> None:
    from gtm.guard import lint_text
    texts: list[str] = []

    def walk(v) -> None:
        if isinstance(v, str):
            texts.append(v.replace("{inviter}", "Aanya").replace("{game}", "Fireflies"))
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(_games())
    assert [t for t in texts if lint_text(t)] == []


def test_game_links_carry_the_game_and_the_app() -> None:
    from invite_kit.activation import channels
    from prototype.games import game_link
    for ch, src in channels().items():
        url = game_link("https://soultied.app/join/demo-x", "tug", ch, "kit-x")
        assert "act=game-tug" in url and f"src={src}" in url and "d=kit-x-game-tug-" + ch in url
    assert game_link("https://evil.example/x", "tug", "whatsapp", "d").startswith("https://soultied.app")


def test_game_stickers_are_drawn_and_pass_the_brand_guard():
    from gtm.guard import lint_text
    from prototype.games import STICKER_DRAW
    from invite_kit.render import ART
    stickers = DEMO["games"]["stickers"]
    assert len(stickers) >= 10
    assert len({s["key"] for s in stickers}) == len(stickers)
    for s in stickers:
        assert s["art"] in STICKER_DRAW or s["art"] in ART, s["art"]
        assert not lint_text(s["caption"]), s["caption"]


def test_watch_invites_have_drawings_links_and_stickers():
    from gtm.guard import lint_text
    from prototype.games import STICKER_DRAW, WATCH_DRAW, game_link
    from invite_kit.render import ART
    watch = DEMO["watch"]
    assert {w["key"] for w in watch["list"]} <= set(WATCH_DRAW)
    assert {w["name"] for w in watch["list"]} >= set(APP["watch"]["list"])     # the app's Up next list opens as invites
    for w in watch["list"]:
        for text in (w["hook"], w["note"], w["heading"], w["line"], w["button"]):
            assert not lint_text(text.replace("{inviter}", "Aanya")), text
    for s in watch["stickers"]:
        assert s["art"] in STICKER_DRAW or s["art"] in ART
        assert not lint_text(s["caption"]), s["caption"]
    link = game_link("https://soultied.app/join/x", "match", "whatsapp", "kit-x", prefix="watch")
    assert "act=watch-match" in link


def test_every_game_and_watch_pick_has_its_own_feeling_set():
    from gtm.guard import lint_text
    from prototype.games import OVERLAY, _mascot
    sets = DEMO["sets"]
    assert set(sets["feelings"]) == set(OVERLAY)
    for kind, items in (("game", DEMO["games"]["list"]), ("watch", DEMO["watch"]["list"])):
        for item in items:
            own = sets[kind][item["key"]]
            assert len(own["stickers"]) == len(sets["feelings"]) and len(own["cards"]) == 5, item["key"]
            for text in own["stickers"] + [t for c in own["cards"] for t in c]:
                assert not lint_text(text), text
    for feeling in sets["feelings"]:
        assert _mascot(feeling, 0).getbbox()                       # every feeling has a face
    assert all(sets["feel_words"][f] for f in ("love", "miss", "sorry", "win"))


def test_every_game_has_its_own_page_and_share_set():
    from gtm.guard import lint_text
    sets = DEMO["sets"]["game"]
    for g in DEMO["games"]["list"]:
        own = sets[g["key"]]                                            # the game's page and share screen
        assert own["about"] and len(own["how"]) == 3
        assert len(own["messages"]) == 5 and len(own["cards"]) == 5 and len(own["stickers"]) == 5
        assert own["messages"][0] == g["note"]
        for text in [own["about"], *own["how"], *own["messages"]]:
            assert not lint_text(text), text


def test_watch_room_and_face_stickers_copy_is_on_brand():
    from gtm.guard import lint_text
    w, faces = DEMO["watch"], DEMO["sheet"]["faces"]
    assert w["services"] == ["YouTube", "Netflix", "Prime Video"]           # named in words, the way the app does
    room = w["room"]
    assert len(room["lines"]) >= 6
    for text in [w["not_moved"], w["invite_cta"], w["invite_note"], *room["lines"], room["hint_rohan"], room["hint_aanya"], room["hint_done"]]:
        assert not lint_text(text), text
    assert len(faces["pack"]) == 8 and "fictional" in faces["sample"]
    for item in faces["pack"]:
        assert item["feel"] in DEMO["sets"]["feelings"] and not lint_text(item["caption"]), item
