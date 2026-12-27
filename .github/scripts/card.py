#!/usr/bin/env python3
"""Shared palette, SVG scaffolding and fetch helpers for the generated cards.

Every card in this repo is a plain SVG committed to the tree, because that is
the only thing that reliably renders in a GitHub README -- the third-party
image services this replaced were permanently over quota.
"""

import json
import urllib.request

# Palette, shared with nidhee.tech: chocolate sponge and strawberry cream.
PINK = "#FFB0CA"
LAVENDER = "#E9C7A8"  # Caramel. The name is kept because the other cards import it.

# Colour ramp for anything needing several distinguishable pastels (languages,
# platform rows). Ordered so neighbours stay distinguishable. The pastels carry
# enough chroma to read on both backgrounds, so the ramp is shared by themes.
RAMP = [PINK, "#E9C7A8", "#E0568C", "#C08A6C", "#FFF1EA", "#A8717F"]

# Each card is rendered once per theme and selected in the README with
# <picture> + prefers-color-scheme, because an SVG served through GitHub's
# image proxy cannot react to the reader's theme on its own.
THEMES = {
    "light": {
        "bg": "#34180F",
        "border": "#704638",
        "ink": "#FFF1EA",
        "text": "#DCB9AA",
        "pale": "#4D2A1F",
    },
    "dark": {
        "bg": "#120C0C",
        "border": "#4D3532",
        "ink": "#F8E9E6",
        "text": "#BFA39D",
        "pale": "#2A1A18",
        "accent": "#FF8FC0",
    },
}

UA = "Mozilla/5.0 (compatible; profile-readme-card/1.0; +https://github.com/nidheerakesh)"


def style(theme="light"):
    palette = THEMES[theme]
    ink, text = palette["ink"], palette["text"]
    return f"""    .t {{ font: 600 17px 'Segoe UI', Ubuntu, sans-serif; fill: {ink}; }}
    .s {{ font: 400 12px 'Segoe UI', Ubuntu, sans-serif; fill: {text};  }}
    .big {{ font: 700 38px 'Segoe UI', Ubuntu, sans-serif; fill: {ink}; }}
    .mid {{ font: 700 20px 'Segoe UI', Ubuntu, sans-serif; fill: {ink}; text-anchor: middle; }}
    .cap {{ font: 400 10px 'Segoe UI', Ubuntu, sans-serif; fill: {text};  letter-spacing: .8px; }}
    .capm {{ font: 400 10px 'Segoe UI', Ubuntu, sans-serif; fill: {text};  letter-spacing: .8px; text-anchor: middle; }}
    .lbl {{ font: 500 12px 'Segoe UI', Ubuntu, sans-serif; fill: {text}; }}
    .val {{ font: 600 12px 'Segoe UI', Ubuntu, sans-serif; fill: {ink}; text-anchor: end; }}
    .pill {{ font: 500 10px 'Segoe UI', Ubuntu, sans-serif; fill: {ink}; text-anchor: middle; }}"""


# A small slice of cake beside every title.
LAYERS = """  <rect x="34" y="24" width="22" height="6" rx="1.5" fill="#C08A6C"/>
  <rect x="34" y="31" width="22" height="3" rx="1.5" fill="#FFB0CA"/>
  <rect x="34" y="35" width="22" height="6" rx="1.5" fill="#7A4A3C"/>"""


def num(value):
    return "—" if value is None else f"{value:,}"


def dim(value):
    """Mute unknown values so a placeholder never reads as a broken render."""
    return ' opacity=".35"' if value is None else ""


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def truncate(text, limit):
    text = str(text)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def wrap(text, limit, lines):
    """Greedy word wrap into at most `lines` lines of roughly `limit` chars."""
    words = str(text).split()
    out, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:  # a word longer than `limit` must not emit a blank line
            out.append(current)
        current = truncate(word, limit)
        if len(out) == lines:
            break
    if current and len(out) < lines:
        out.append(current)
    if len(out) == lines and (len(" ".join(words)) > sum(len(o) + 1 for o in out)):
        out[-1] = truncate(out[-1] + "…", limit)
    return out


def frame(width, height, title, subtitle="", body="", theme="light"):
    """Open a card: rounded panel, soft border, a layer of cream between two of sponge, title."""
    palette = THEMES[theme]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">
  <style>
{style(theme)}
  </style>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="14" fill="{palette['bg']}" stroke="{palette['border']}" stroke-width="2"/>
{LAYERS}
  <text x="66" y="39" class="t">{esc(title)}</text>
  <text x="{width - 34}" y="39" class="s" text-anchor="end">{esc(subtitle)}</text>
{body}</svg>
"""


def write_themed(render, path):
    """Write `render(theme)` to path.svg and path-dark.svg.

    `path` is the light variant; the dark sibling gets a -dark suffix, which is
    what the README's <picture> blocks point at.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render("light"))
    dark = path.with_name(f"{path.stem}-dark{path.suffix}")
    dark.write_text(render("dark"))
    return path, dark


def http_json(url, data=None, headers=None, token=None, timeout=20):
    merged = {"User-Agent": UA, **(headers or {})}
    if token:
        merged["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=data, headers=merged)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", "replace"))


def graphql(query, variables, token, timeout=25):
    payload = json.dumps({"query": query, "variables": variables}).encode()
    result = http_json(
        "https://api.github.com/graphql",
        data=payload,
        headers={"Content-Type": "application/json"},
        token=token,
        timeout=timeout,
    )
    if "errors" in result:
        raise ValueError(f"GraphQL errors: {result['errors']}")
    if "data" not in result:
        raise ValueError(f"no data in response: {str(result)[:200]}")
    return result["data"]
