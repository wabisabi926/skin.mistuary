#!/usr/bin/env python3
"""Generate the 32x32 watched-status icons used at the end of View 50 list rows.

Three white-RGB / alpha-shape icons so the skin can tint each state via
colordiffuse differently on focused (light) vs unfocused (dark) rows:
  - check_circle.png    played (Playcount > 0)
  - play_circle.png     currently playing (ListItem.IsPlaying)
  - unwatched_circle.png unwatched (unconditional fallback)

Drawn at 4x supersampling then downscaled with LANCZOS for clean edges.
RGB stays pure white so colordiffuse controls the final colour on both themes.
"""

import os
import sys
from PIL import Image, ImageDraw

S = 4
SIZE = 32 * S
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "media", "icons", "liststatus")
WHITE = (255, 255, 255, 255)
CLEAR = (255, 255, 255, 0)


def canvas():
    return Image.new("RGBA", (SIZE, SIZE), CLEAR)


def ring(draw, cx, cy, outer, inner):
    draw.ellipse([cx - outer, cy - outer, cx + outer, cy + outer], fill=WHITE)
    draw.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill=CLEAR)


def finish(img, name):
    small = img.resize((32, 32), Image.LANCZOS)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    small.save(path)
    return path


def check_circle():
    img = canvas()
    d = ImageDraw.Draw(img)
    c = SIZE / 2
    ring(d, c, c, 13 * S, 10.5 * S)
    pts = [(10 * S, 16.2 * S), (14.1 * S, 20.3 * S), (22.2 * S, 11.8 * S)]
    d.line(pts, fill=WHITE, width=int(2.6 * S), joint="curve")
    r = 1.3 * S
    for x, y in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE)
    return finish(img, "check_circle.png")


def play_circle():
    img = canvas()
    d = ImageDraw.Draw(img)
    c = SIZE / 2
    ring(d, c, c, 13 * S, 10.5 * S)
    d.polygon([(13 * S, 10.5 * S), (13 * S, 21.5 * S), (22.5 * S, 16 * S)], fill=WHITE)
    return finish(img, "play_circle.png")


def unwatched_circle():
    img = canvas()
    d = ImageDraw.Draw(img)
    c = SIZE / 2
    ring(d, c, c, 12 * S, 10 * S)
    return finish(img, "unwatched_circle.png")


def main():
    paths = [check_circle(), play_circle(), unwatched_circle()]
    for p in paths:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
