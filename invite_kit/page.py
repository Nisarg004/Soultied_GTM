"""The inviter's WhatsApp invite kit: one self-contained HTML page beside its pictures.

The inviter sends everything from their own WhatsApp. The page makes no request of its own: "Send on
WhatsApp" opens WhatsApp's share link with the chosen message, and "Share" uses the phone's own share
sheet. Soultied never messages the partner.
"""
from __future__ import annotations

import base64
import html
from functools import lru_cache
from typing import Any
from urllib.parse import quote

from gtm.config import ROOT, brand, load_yaml, settings
from gtm.factory import clean_name
from gtm.links import safe_soultied_url, tag
from gtm.render.room_card import drawable


@lru_cache
def copy() -> dict[str, Any]:
    return load_yaml(ROOT / "invite_kit" / "copy.yaml")


def inviter_name(name: str | None) -> str:
    fallback = load_yaml(ROOT / "doorway" / "copy.yaml")["fallback_name"]
    cleaned = clean_name(name, fallback)
    return cleaned if drawable(cleaned) else fallback


def invite_link(url: str | None, draft_id: str) -> str:
    """The invite link, tagged so a kit invite can be counted. Anything off soultied.app falls back to home."""
    base = safe_soultied_url(url) or settings()["links"]["base"]
    return tag(base, settings()["invite_kit"]["link_src"], draft_id)


def message_with_link(text: str, link: str) -> str:
    return f"{text.rstrip()} {link}"


def whatsapp_url(text: str) -> str:
    """WhatsApp's own share link. It opens WhatsApp with the text filled in; the inviter picks the chat."""
    return settings()["invite_kit"]["share_base"] + "?text=" + quote(text, safe="")


@lru_cache
def _font_data_uri() -> str:
    return "data:font/ttf;base64," + base64.b64encode((ROOT / brand()["font"]).read_bytes()).decode()


STYLE = """
@font-face { font-family: 'Pixelify Sans'; src: url(FONT) format('truetype'); font-weight: 400 700; }
* { box-sizing: border-box; border-radius: 0; font-family: inherit; }
h1, h2, h3, .eyebrow { font-family: 'Pixelify Sans'; font-variant-ligatures: none; }
body { font-family: BODY; -webkit-font-smoothing: antialiased; margin: 0; background: PAPER; color: INK; padding: 24px 16px 48px;
  text-rendering: optimizeLegibility; font-feature-settings: 'kern', 'liga'; font-kerning: normal; }
p, li { text-wrap: pretty; }
h1, h2 { text-wrap: balance; letter-spacing: .3px; }
strong, b { font-weight: 600; }
main { max-width: 760px; margin: 0 auto; }
.eyebrow { color: TERRACOTTA; font-size: 13px; letter-spacing: 3px; text-transform: uppercase; margin: 0 0 6px; }
h1 { font-size: 34px; line-height: 1.1; margin: 0 0 10px; }
h2 { font-size: 21px; margin: 0 0 4px; }
h3 { font-size: 17px; margin: 0 0 8px; }
p { font-size: 16px; line-height: 1.6; margin: 0 0 12px; }
.note { color: COCOA; font-size: 14px; margin: 0 0 14px; }
section { background: PAPER_LIGHT; border: 4px solid INK; box-shadow: 6px 6px 0 COCOA; padding: 18px 18px 16px; margin: 0 0 22px; }
.clip { display: block; width: 100%; image-rendering: pixelated; border: 3px solid INK; }
.choices { display: flex; gap: 8px; flex-wrap: wrap; margin: 0 0 10px; }
.choices label { border: 3px solid INK; background: PAPER; padding: 6px 12px; font-size: 15px; cursor: pointer; }
.choices input { position: absolute; opacity: 0; }
.choices input:checked + span { color: TERRACOTTA; font-weight: 700; }
.choices label:has(input:checked) { background: BUTTER; }
textarea { width: 100%; min-height: 96px; font-size: 16px; line-height: 1.5; padding: 10px 12px; border: 3px solid INK; background: PAPER; resize: vertical; }
.link { font-size: 13px; color: COCOA; word-break: break-all; margin: 6px 0 0; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); gap: 8px; }
.grid a { display: block; background: STARLIGHT; border: 3px solid INK; padding: 6px; text-align: center; color: PAPER_LIGHT; font-size: 12px; text-decoration: none; }
.grid img { width: 100%; image-rendering: pixelated; display: block; margin-bottom: 2px; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 16px; }
.card { background: PAPER; border: 3px solid INK; padding: 10px; display: flex; flex-direction: column; }
.card img { width: 100%; border: 2px solid INK; display: block; margin-bottom: 8px; }
.card .btn { font-size: 15px; padding: 9px 10px; margin: 6px 0 6px; }
.card .sizes { font-size: 13px; color: COCOA; }
.card .sizes a { color: INK; }
.send { position: sticky; bottom: 0; background: PAPER; padding: 12px 0 4px; }
.btn { display: block; width: 100%; text-align: center; text-decoration: none; background: TERRACOTTA; color: PAPER_LIGHT; font-size: 19px; font-weight: 600; letter-spacing: .3px; padding: 13px 14px; border: 3px solid INK; box-shadow: 4px 4px 0 INK; margin: 0 0 10px; cursor: pointer; }
.btn.ghost { background: PAPER_LIGHT; color: INK; font-size: 16px; }
.btn:active { box-shadow: none; transform: translate(4px, 4px); }
.btn:focus-visible, textarea:focus-visible, .choices label:focus-within { outline: 3px solid STARLIGHT; outline-offset: 3px; }
.small { font-size: 13px; color: COCOA; margin: 4px 0 0; }
.notes { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }
.note img { width: 100%; display: block; margin-bottom: 6px; }
.note .btn { font-size: 15px; padding: 9px 10px; }
.moments { display: grid; gap: 14px; }
.moment { display: grid; grid-template-columns: 120px 1fr; gap: 16px; align-items: center; background: PAPER; border: 3px solid INK; padding: 12px; }
.moment img { width: 100%; display: block; }
.moment h3 { margin: 0 0 2px; }
.moment .small { margin: 0 0 10px; }
.apps { display: flex; flex-wrap: wrap; gap: 8px; }
.app { border: 3px solid INK; background: PAPER_LIGHT; color: INK; font-size: 14px; font-weight: 600; padding: 7px 12px; cursor: pointer; box-shadow: 3px 3px 0 INK; }
.app:hover { background: BUTTER; }
.app:active { box-shadow: none; transform: translate(3px, 3px); }
.app:focus-visible { outline: 3px solid STARLIGHT; outline-offset: 2px; }
.toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); background: INK; color: PAPER_LIGHT; padding: 10px 16px; font-size: 14px; border: 3px solid PAPER_LIGHT; }
@media (min-width: 900px) {
  body { padding: 32px 48px 48px; }
  main { max-width: 1000px; }
  h1 { font-size: 30px; }
  h2 { font-size: 19px; }
  section { background: none; border: none; box-shadow: none; padding: 22px 0 8px; margin: 0; border-top: 2px solid INK; }
  .grid { grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); }
  .clip { max-width: 620px; }
  .btn { font-size: 16px; padding: 11px 14px; }
}
"""

SCRIPT = """
(function () {
  var box = document.getElementById('message'), send = document.getElementById('send');
  var link = box.getAttribute('data-link'), base = send.getAttribute('data-base');
  var hint = document.getElementById('save-hint');
  function waUrl(text) { return base + '?text=' + encodeURIComponent(text); }
  function update() { send.href = waUrl(box.value.replace(/\\s+$/, '') + ' ' + link); }
  document.querySelectorAll('input[name=pick]').forEach(function (r) {
    r.addEventListener('change', function () { box.value = r.value; update(); });
  });
  box.addEventListener('input', update);
  update();
  function files(names) {
    return Promise.all(names.map(function (n) {
      return fetch(n).then(function (r) { return r.blob(); }).then(function (b) { return new File([b], n, { type: b.type }); });
    }));
  }
  // Share pictures through the phone's own share sheet; where that can't carry files, send the words.
  function share(names, text) {
    return files(names).then(function (list) {
      if (navigator.canShare && navigator.canShare({ files: list })) { return navigator.share({ files: list, text: text }); }
      throw new Error('no file sharing');
    }).catch(function () { hint.hidden = false; window.open(waUrl(text), '_blank', 'noopener'); });
  }
  document.getElementById('share').addEventListener('click', function (e) {
    share(e.currentTarget.getAttribute('data-files').split(','), box.value + ' ' + link);
  });
  // Share a moment: WhatsApp gets the words; Snapchat and Instagram get the tall card and hook sticker,
  // with the link copied, ready to paste into the app's own link sticker.
  var toast = document.getElementById('toast');
  function say(words) { toast.textContent = words; toast.hidden = false; setTimeout(function () { toast.hidden = true; }, 2600); }
  document.querySelectorAll('[data-app]').forEach(function (b) {
    b.addEventListener('click', function () {
      var app = b.getAttribute('data-app'), url = b.getAttribute('data-link');
      if (app === 'whatsapp') { window.open(waUrl(b.getAttribute('data-text')), '_blank', 'noopener'); return; }
      if (navigator.clipboard) { navigator.clipboard.writeText(url).then(function () { say(toast.getAttribute('data-copied')); }); }
      if (app === 'copy') { return; }
      files(b.getAttribute('data-files').split(',')).then(function (list) {
        if (navigator.canShare && navigator.canShare({ files: list })) { return navigator.share({ files: list }); }
        say(b.getAttribute('data-how'));
      }).catch(function () { say(b.getAttribute('data-how')); });
    });
  });
  document.querySelectorAll('[data-card]').forEach(function (b) {
    b.addEventListener('click', function () { share([b.getAttribute('data-card')], b.getAttribute('data-text')); });
  });
})();
"""


def card_list(draft_id: str, invite_url: str | None) -> list[dict]:
    """Every card with its own message and its own tagged link, so the team can see which card brings people in."""
    return [{**card, "link": invite_link(invite_url, f"{draft_id}-{card['key']}")} for card in copy()["cards"]]


def render(*, name: str | None, invite_url: str | None, draft_id: str, files: dict[str, str]) -> str:
    """The kit page. `files` maps clip, clip_video, sticker-<kind>(-png), moving-<kind>(-gif) and
    card-<key>-square / card-<key>-story to file names beside the page."""
    words, esc = copy(), html.escape
    page = words["page"]
    steps = page["steps"]
    inviter = inviter_name(name)
    link = invite_link(invite_url, draft_id)
    first = words["messages"][0]["text"]

    def section(key: str, inner: str) -> str:
        return f'<section><h2>{esc(steps[key])}</h2><p class="note">{esc(steps[key + "_note"])}</p>{inner}</section>'

    choices = "".join(
        f'<label><input type="radio" name="pick" value="{esc(m["text"], quote=True)}"{" checked" if i == 0 else ""}>'
        f'<span>{esc(m["label"])}</span></label>' for i, m in enumerate(words["messages"]))
    stills = "".join(
        f'<a href="{esc(files["sticker-" + kind], quote=True)}" download>'
        f'<img alt="Sticker: {esc(caption, quote=True)}" src="{esc(files["sticker-" + kind + "-png"], quote=True)}">'
        f'{esc(page["save"])}</a>' for kind, caption in words["stickers"].items())
    moving = "".join(
        f'<a href="{esc(files["moving-" + kind], quote=True)}" download>'
        f'<img alt="Moving sticker: {esc(caption, quote=True)}" src="{esc(files["moving-" + kind + "-gif"], quote=True)}">'
        f'{esc(page["save"])}</a>' for kind, caption in words["moving"].items())
    feelings = "".join(
        f'<a href="{esc(files["feel-" + kind], quote=True)}" download>'
        f'<img alt="Sticker: {esc(caption, quote=True)}" src="{esc(files["feel-" + kind + "-png"], quote=True)}">'
        f'{esc(page["save"])}</a>' for kind, caption in words["feelings"].items())
    feelings += "".join(
        f'<a href="{esc(files["feelmove-" + kind], quote=True)}" download>'
        f'<img alt="Moving sticker: {esc(caption, quote=True)}" src="{esc(files["feelmove-" + kind + "-gif"], quote=True)}">'
        f'{esc(page["save"])}</a>' for kind, caption in words["feelings_moving"].items())
    notes = "".join(
        f'<div class="note"><img alt="{esc(n["label"], quote=True)}: {esc(n["line"], quote=True)}" src="{esc(files["note-" + n["key"]], quote=True)}">'
        f'<button class="btn" type="button" data-card="{esc(files["note-" + n["key"]], quote=True)}" '
        f'data-text="{esc(message_with_link(n["line"], link), quote=True)}">{esc(page["send_card"])}</button></div>'
        for n in words["notes"])
    cards = []
    for card in card_list(draft_id, invite_url):
        square, story = files[f"card-{card['key']}-square"], files[f"card-{card['key']}-story"]
        text = message_with_link(card["share_text"], card["link"])
        cards.append(
            f'<div class="card"><h3>{esc(card["label"])}</h3>'
            f'<img alt="{esc(card["label"], quote=True)} card from {esc(inviter, quote=True)}" src="{esc(square, quote=True)}">'
            f'<p class="small">{esc(card["share_text"])}</p>'
            f'<button class="btn" type="button" data-card="{esc(square, quote=True)}" data-text="{esc(text, quote=True)}">'
            f'{esc(page["send_card"])}</button>'
            f'<p class="sizes">{esc(page["save"])}: <a href="{esc(square, quote=True)}" download>{esc(page["square"])}</a> · '
            f'<a href="{esc(story, quote=True)}" download>{esc(page["story"])}</a></p></div>')
    shared = [files.get("clip_video") or files["clip"], files["card-room-square"]]
    body = [
        f'<p class="eyebrow">{esc(page["eyebrow"])}</p><h1>{esc(page["heading"])}</h1><p>{esc(page["lead"])}</p>',
        section("clip", f'<img class="clip" alt="{esc(words["clip_alt"], quote=True)}" src="{esc(files["clip"], quote=True)}">'),
        section("message", f'<div class="choices">{choices}</div>'
                f'<textarea id="message" aria-label="Your message" data-link="{esc(link, quote=True)}">{esc(first)}</textarea>'
                f'<p class="link">{esc(link)}</p>'),
        section("stickers", f'<div class="grid">{stills}</div>'),
        section("feelings", f'<div class="grid">{feelings}</div>'),
        section("notes", f'<div class="notes">{notes}</div>'),
        section("moving", f'<div class="grid">{moving}</div>'),
        section("cards", f'<div class="cards">{"".join(cards)}</div>'),
        _moments(invite_url, draft_id, files),
        f'<div class="send"><a class="btn" id="send" target="_blank" rel="noopener" '
        f'data-base="{esc(settings()["invite_kit"]["share_base"], quote=True)}" '
        f'href="{esc(whatsapp_url(message_with_link(first, link)), quote=True)}">{esc(page["send"])}</a>'
        f'<button class="btn ghost" id="share" type="button" data-files="{esc(",".join(shared), quote=True)}">'
        f'{esc(page["share_files"])}</button>'
        f'<p class="small" id="save-hint" hidden>{esc(page["share_hint"])}</p>'
        f'<p class="small">{esc(page["trust"])}</p></div>',
    ]
    palette = brand()["palette"]
    style = STYLE.replace("FONT", _font_data_uri()).replace("BODY", brand()["body_font"])
    for key in sorted(palette, key=len, reverse=True):     # PAPER_LIGHT before PAPER
        style = style.replace(key.upper(), palette[key])
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(page["heading"])}</title><style>{style}</style></head>'
            f'<body><main>{"".join(body)}</main>'
            f'<p class="toast" id="toast" hidden role="status" data-copied="{esc(words["activation"]["copied"], quote=True)}"></p>'
            f'<script>{SCRIPT}</script></body></html>')


def _moments(invite_url: str | None, draft_id: str, files: dict[str, str]) -> str:
    """Section 6: one row per moment, with its hook sticker and a button per app, each with its own link."""
    from invite_kit.activation import share_rows       # imported here: activation builds on this module
    words, esc = copy()["activation"], html.escape
    rows = []
    for item in share_rows(invite_url, draft_id):
        shared = ",".join([files[f"{item['card']}-story"], files[f"hook-{item['key']}"]])
        buttons = []
        for app, info in words["channels"].items():
            link = item["links"].get(app, item["links"]["whatsapp"])
            buttons.append(
                f'<button class="app" type="button" data-app="{esc(app, quote=True)}" data-link="{esc(link, quote=True)}" '
                f'data-text="{esc(message_with_link(item["note"], link), quote=True)}" data-files="{esc(shared, quote=True)}" '
                f'data-how="{esc(info["how"], quote=True)}" title="{esc(info["how"], quote=True)}">{esc(info["label"])}</button>')
        rows.append(
            f'<div class="moment"><img alt="Hook sticker: {esc(item["hook"], quote=True)}" src="{esc(files["hook-" + item["key"] + "-gif"], quote=True)}">'
            f'<div><h3>{esc(item["label"])}</h3><p class="small">{esc(item["note"])}</p>'
            f'<div class="apps">{"".join(buttons)}</div></div></div>')
    return (f'<section><h2>{esc(words["section"])}</h2><p class="note">{esc(words["section_note"])}</p>'
            f'<div class="moments">{"".join(rows)}</div></section>')
