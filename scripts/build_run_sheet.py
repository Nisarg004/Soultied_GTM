"""Build docs/run_sheet.pdf (one A4 page) from RUN_SHEET.md. Needs Chrome, Chromium or Edge.

Understands only what RUN_SHEET.md uses: one heading, paragraphs, tables, numbered lists, **bold**, *italic*, `code`.
"""
from __future__ import annotations

import html
import re
import subprocess
from pathlib import Path

from gtm.config import ROOT, brand
from scripts.build_deck import CHROMES

STYLE = """
@font-face {{ font-family: 'Pixelify Sans'; src: url('{font}'); font-weight: 400 700; }}
@page {{ size: A4; margin: 12mm; }}
* {{ font-family: 'Pixelify Sans'; font-variant-ligatures: none; }}
body {{ color: {ink}; background: {paper_light}; font-size: 10.4px; line-height: 1.32; -webkit-print-color-adjust: exact; }}
h1 {{ font-size: 22px; margin: 0 0 4px; }}
p {{ margin: 4px 0; }}
table {{ border-collapse: collapse; width: 100%; margin: 4px 0; }}
th, td {{ border: 1.5px solid {ink}; padding: 2px 5px; text-align: left; vertical-align: top; }}
th {{ background: {ink}; color: {paper_light}; font-weight: 500; }}
ol {{ margin: 3px 0; padding-left: 18px; }}
code {{ background: {paper}; }}
"""


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def to_html(markdown: str) -> str:
    out, table, items = [], [], []

    def flush() -> None:
        if table:
            rows = [r for r in table if not re.fullmatch(r"\|[-| ]+\|", r)]
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            head = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in cells[1:])
            out.append(f"<table><tr>{head}</tr>{body}</table>")
            table.clear()
        if items:
            out.append("<ol>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ol>")
            items.clear()

    for line in markdown.splitlines():
        if line.startswith("|"):
            table.append(line)
            continue
        if re.match(r"\d+\. ", line):
            items.append(line.split(". ", 1)[1])
            continue
        flush()
        if line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    flush()
    return "".join(out)


def build() -> None:
    chrome = next((c for c in CHROMES if Path(c).exists()), None)
    if chrome is None:
        raise SystemExit("The run sheet needs Google Chrome or Edge to make the PDF.")
    style = STYLE.format(font=(ROOT / brand()["font"]).as_uri(), **brand()["palette"])
    source = ROOT / "docs" / "run_sheet.html"
    source.write_text(f"<!doctype html><meta charset=utf-8><style>{style}</style>"
                      f"{to_html((ROOT / 'RUN_SHEET.md').read_text(encoding='utf-8'))}", encoding="utf-8")
    target = ROOT / "docs" / "run_sheet.pdf"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    f"--print-to-pdf={target}", source.as_uri()], check=True, capture_output=True, timeout=120)
    source.unlink()
    print(f"Wrote {target}")


if __name__ == "__main__":
    build()
