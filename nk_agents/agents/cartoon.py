"""Cartoon Animator — the zero-credit "old way" (Power Cut, The Report Card).

Draws flat 2D Kerala characters and props in code, animates them (talking mouths,
blinks, bobbing, walking, reactions, camera push-in), puts the Malayalam narration
line on screen and lays the Achird narration underneath. No Flow, no Veo, no credits.

Each scene in job.script["scenes"] carries a "cartoon" dict, and the story a "cast":

  story["cast"] = {"achan": {"type": "man", "shirt": "#3b6ea5", "lower": "mundu"}, ...}
  scene["cartoon"] = {
      "bg": "living_room", "time": "day",            # see BACKGROUNDS; time day|night|evening
      "chars": [{"who": "achan", "x": 0.30, "pose": "point", "face": "angry",
                 "anim": "nod", "to_x": 0.5, "flip": false, "talk": true, "scale": 1.0}],
      "props": [{"kind": "tin", "x": 0.6, "y": 0.70, "s": 1.0, "label": "BISCUIT"}],
      "fx": ["exclaim:appu", "lights_off"], "cam": "zoom_in"}

Render: python -m nk_agents cartoon <job_id>  ->  jobs/<id>/final.mp4
"""
from __future__ import annotations

import math
import random
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ..config import FONT_PATH
from ..job import Job

W, H, FPS, SR = 1080, 1920, 30, 44100
GROUND = 1700          # y of the characters' feet
SS = 2                 # supersampling for sprites
PAD_BEFORE, PAD_AFTER = 0.22, 0.38
TEMPO = 1.12          # narration a little faster for comic pace (pitch kept)

SKIN = {"man": "#8a5a3c", "boy": "#9a6644", "woman": "#a26a48", "girl": "#a8704c",
        "grandma": "#8f6146", "grandpa": "#7f5236"}
HAIR = "#161214"
INK = "#1d1411"


# ----------------------------------------------------------------------------- utils
def hexrgb(h: str, a: int = 255) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def shade(h: str, f: float) -> str:
    r, g, b, _ = hexrgb(h)
    c = lambda v: max(0, min(255, int(v * f)))
    return "#%02x%02x%02x" % (c(r), c(g), c(b))


def font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(FONT_PATH), size, layout_engine=ImageFont.Layout.RAQM)
    except Exception:
        return ImageFont.truetype(str(FONT_PATH), size)


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ----------------------------------------------------------------------------- backgrounds
def _floor(d, y0, col, line):
    d.rectangle([0, y0, W, H], fill=col)
    for i in range(0, W + 400, 180):
        d.line([(i, y0), (i - 260, H)], fill=line, width=3)


def _window(d, x, y, w, h, sky, frame="#6b4426", bars=True):
    d.rectangle([x - 14, y - 14, x + w + 14, y + h + 14], fill=frame)
    d.rectangle([x, y, x + w, y + h], fill=sky)
    if bars:
        for i in range(1, 5):
            bx = x + i * w // 5
            d.rectangle([bx - 4, y, bx + 4, y + h], fill=frame)
    d.rectangle([x - 24, y + h + 8, x + w + 24, y + h + 26], fill=shade(frame, 0.8))


def _photo(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill="#5a3a22")
    d.rectangle([x + 12, y + 12, x + w - 12, y + h - 12], fill="#d9c7a1")
    d.ellipse([x + w // 2 - 28, y + 40, x + w // 2 + 28, y + 96], fill="#7a5a44")
    d.rectangle([x + w // 2 - 40, y + 100, x + w // 2 + 40, y + h - 20], fill="#6c7f99")


def _calendar(d, x, y):
    d.rectangle([x, y, x + 110, y + 150], fill="#f3efe4")
    d.rectangle([x, y, x + 110, y + 40], fill="#c0392b")
    for r in range(3):
        for c in range(4):
            d.rectangle([x + 10 + c * 25, y + 55 + r * 28, x + 25 + c * 25, y + 70 + r * 28], fill="#9a9a9a")


def bg_living_room(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#e9d9b4")
    d.rectangle([0, GROUND - 120, W, GROUND - 60], fill="#c9b58e")
    _window(d, 600, 800, 340, 420, "#1d2a4a" if night else "#9fd3f0")
    _photo(d, 150, 780, 200, 250)
    _calendar(d, 420, 840)
    _floor(d, GROUND - 60, "#b5583f", "#a14d37")


def bg_kitchen(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#d7e6dc")
    for y in range(980, GROUND - 60, 70):
        for x in range(0, W, 70):
            d.rectangle([x + 2, y + 2, x + 68, y + 68], outline="#bccfc2", width=3)
    d.rectangle([60, 760, 1020, 800], fill="#7b4f2c")          # shelf
    for i, c in enumerate(["#c0392b", "#e1b12c", "#7f8c8d", "#2e86de", "#e67e22", "#16a085"]):
        x = 110 + i * 150
        d.rounded_rectangle([x, 660, x + 90, 760], 12, fill=c)
        d.rectangle([x + 10, 645, x + 80, 665], fill=shade(c, 0.7))
    d.rectangle([0, GROUND - 260, W, GROUND - 230], fill="#555c60")  # counter top
    d.rectangle([0, GROUND - 230, W, GROUND - 60], fill="#8d6e52")
    _window(d, 760, 860, 220, 160, "#1d2a4a" if night else "#a8dcf2", bars=False)
    _floor(d, GROUND - 60, "#9b9a8f", "#8a897f")


def bg_bedroom(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#c9d7ea")
    _window(d, 120, 780, 300, 380, "#121a33" if night else "#9fd3f0")
    d.rectangle([560, 1340, 1080, 1580], fill="#6b4426")       # bed
    d.rectangle([560, 1280, 1080, 1380], fill="#f1f1f1")
    d.rounded_rectangle([600, 1250, 760, 1320], 30, fill="#ffffff")
    d.rectangle([560, 1210, 590, 1580], fill="#5a3820")
    _floor(d, GROUND - 60, "#a8845c", "#987552")


def bg_veranda(d, night):
    d.rectangle([0, 0, W, H], fill="#0f1730" if night else "#8fd0f2")
    d.ellipse([780, 620, 900, 740], fill="#fdf5c9" if night else "#ffe066")
    d.polygon([(40, 960), (W // 2, 700), (W - 40, 960)], fill="#b2472f")
    d.rectangle([100, 960, W - 100, GROUND - 40], fill="#f2ead7")
    d.rectangle([W // 2 - 90, 1200, W // 2 + 90, GROUND - 40], fill="#6b4426")
    _window(d, 170, 1080, 200, 200, "#2c3e50", bars=True)
    _window(d, W - 370, 1080, 200, 200, "#2c3e50", bars=True)
    for x in (130, W - 150):
        d.rectangle([x, 960, x + 20, GROUND - 40], fill="#e0d4b8")
    d.rectangle([0, GROUND - 40, W, H], fill="#c89b62")
    for i in range(6):
        x = 60 + i * 180
        d.ellipse([x, GROUND + 80, x + 70, GROUND + 110], fill="#b8895a")


def bg_classroom(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#efe3c2")
    d.rectangle([140, 720, 940, 1150], fill="#6b4426")
    d.rectangle([160, 740, 920, 1130], fill="#2e4a3a")
    d.line([(220, 810), (520, 810)], fill="#e8e8e8", width=6)
    d.line([(220, 870), (700, 870)], fill="#e8e8e8", width=6)
    _floor(d, GROUND - 60, "#a35a3c", "#924f35")


def bg_hall(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#f6e1d3")
    for i in range(12):
        x = i * 100
        d.arc([x - 40, 600, x + 140, 780], 0, 180, fill="#e74c3c", width=10)
        d.ellipse([x + 40, 730, x + 70, 760], fill="#f1c40f")
    d.rectangle([0, 1340, W, 1400], fill="#c0392b")
    for i in range(5):
        x = 80 + i * 200
        d.rounded_rectangle([x, 1400, x + 120, 1580], 12, fill="#7f3b2b")
    _floor(d, GROUND - 60, "#b8a47e", "#a8946f")


def bg_shop(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#f0d58c")
    d.rectangle([0, 600, W, 680], fill="#c0392b")
    for i in range(0, W, 90):
        d.polygon([(i, 680), (i + 90, 680), (i + 45, 740)], fill="#c0392b")
    for r in range(3):
        d.rectangle([60, 860 + r * 190, 1020, 880 + r * 190], fill="#7b4f2c")
        for c in range(8):
            col = ["#e74c3c", "#27ae60", "#f39c12", "#2980b9"][(c + r) % 4]
            d.rectangle([80 + c * 118, 780 + r * 190, 160 + c * 118, 860 + r * 190], fill=col)
    d.rectangle([0, GROUND - 300, W, GROUND - 60], fill="#8d6e52")
    _floor(d, GROUND - 60, "#9b9a8f", "#8a897f")


def bg_dining(d, night):
    bg_living_room(d, night)
    d.rectangle([140, 1390, 940, 1430], fill="#7b4f2c")
    for x in (180, 880):
        d.rectangle([x, 1430, x + 30, GROUND - 40], fill="#5a3820")


def bg_ground(d, night):
    d.rectangle([0, 0, W, H], fill="#7ec8e3" if not night else "#0f1730")
    for i in range(5):
        x = i * 260 - 40
        d.ellipse([x, 900, x + 320, 1200], fill="#3d8b37")
        d.rectangle([x + 150, 1100, x + 175, GROUND - 120], fill="#6b4426")
    d.ellipse([140, 760, 270, 830], fill="#ffffff")
    d.ellipse([200, 740, 330, 820], fill="#ffffff")
    d.rectangle([0, GROUND - 160, W, H], fill="#c9a26b")
    d.rectangle([0, GROUND - 160, W, GROUND - 130], fill="#b38b55")


def bg_bus(d, night):
    d.rectangle([0, 0, W, H], fill="#f5d76e")
    for i in range(3):
        x = 70 + i * 330
        d.rounded_rectangle([x, 720, x + 280, 1020], 26, fill="#2c3e50")
        d.rounded_rectangle([x + 14, 734, x + 266, 1006], 20, fill="#9fd3f0" if not night else "#1d2a4a")
        d.rectangle([x + 50, 860, x + 160, 900], fill="#6ab04c")
    d.line([(0, 1060), (W, 1060)], fill="#7f8c8d", width=14)
    d.rectangle([0, GROUND - 60, W, H], fill="#535c68")
    for i in range(0, W, 120):
        d.rectangle([i, GROUND - 40, i + 60, GROUND - 30], fill="#6c7a89")


def bg_barber(d, night):
    d.rectangle([0, 0, W, GROUND - 60], fill="#dff9fb")
    for i in range(0, W, 60):
        d.rectangle([i, 660, i + 30, 700], fill="#e74c3c")
    d.rounded_rectangle([180, 760, 900, 1250], 30, fill="#6b4426")
    d.rounded_rectangle([210, 790, 870, 1220], 20, fill="#c7ecee")
    d.line([(260, 860), (400, 800)], fill="white", width=14)
    d.rectangle([140, 1250, 940, 1290], fill="#95a5a6")
    _floor(d, GROUND - 60, "#f5f6fa", "#dcdde1")


def bg_yard(d, night):
    d.rectangle([0, 0, W, H], fill="#9be7ff" if not night else "#0f1730")
    d.rectangle([0, 980, W, GROUND - 100], fill="#f2ead7")
    d.polygon([(0, 980), (W, 980), (W, 900), (0, 900)], fill="#b2472f")
    for i in range(4):
        x = 140 + i * 240
        d.rectangle([x, 1060, x + 140, 1260], fill="#2c3e50")
    d.ellipse([60, 700, 300, 860], fill="#3d8b37")
    d.rectangle([170, 840, 190, 980], fill="#6b4426")
    d.rectangle([0, GROUND - 100, W, H], fill="#a1887f")


BACKGROUNDS = {"living_room": bg_living_room, "kitchen": bg_kitchen, "bedroom": bg_bedroom,
               "veranda": bg_veranda, "outside": bg_veranda, "classroom": bg_classroom,
               "hall": bg_hall, "wedding_hall": bg_hall, "shop": bg_shop, "dining": bg_dining,
               "ground": bg_ground, "bus": bg_bus, "barber": bg_barber, "yard": bg_yard}


@lru_cache(maxsize=32)
def background(name: str, time: str) -> Image.Image:
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    BACKGROUNDS.get(name, bg_living_room)(d, time == "night")
    # soft vignette + time of day tint
    if time in ("night", "evening"):
        tint = Image.new("RGBA", (W, H), (20, 26, 70, 120) if time == "night" else (255, 140, 60, 50))
        im = Image.alpha_composite(im, tint)
    vg = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vg).ellipse([-300, -200, W + 300, H + 200], fill=255)
    vg = vg.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGBA", (W, H), (0, 0, 0, 90))
    im = Image.composite(im, Image.alpha_composite(im, dark), vg)
    return im


# ----------------------------------------------------------------------------- characters
BODY = {   # height of the whole figure in px (before SS), head radius
    "man": (900, 76), "grandpa": (860, 74), "woman": (850, 72), "grandma": (810, 70),
    "boy": (640, 70), "girl": (620, 68),
}


def _arm(d, sx, sy, ex, ey, hx, hy, sleeve, skin, w):
    d.line([(sx, sy), (ex, ey)], fill=sleeve, width=w)
    d.line([(ex, ey), (hx, hy)], fill=skin, width=int(w * 0.8))
    d.ellipse([hx - w * 0.55, hy - w * 0.55, hx + w * 0.55, hy + w * 0.55], fill=skin)
    d.ellipse([sx - w / 2, sy - w / 2, sx + w / 2, sy + w / 2], fill=sleeve)


ARM_POSES = {  # (elbow dx, dy, hand dx, dy) as fractions of torso height, left arm; right mirrors
    "stand":   ((-0.18, 0.45), (-0.20, 0.90), (0.18, 0.45), (0.20, 0.90)),
    "arms_up": ((-0.35, -0.25), (-0.40, -0.75), (0.35, -0.25), (0.40, -0.75)),
    "hips":    ((-0.45, 0.30), (-0.18, 0.55), (0.45, 0.30), (0.18, 0.55)),
    "point":   ((-0.18, 0.45), (-0.20, 0.90), (0.50, 0.05), (0.95, -0.05)),
    "hold":    ((-0.25, 0.45), (0.05, 0.55), (0.25, 0.45), (-0.05, 0.55)),
    "shock":   ((-0.40, 0.05), (-0.18, -0.38), (0.40, 0.05), (0.18, -0.38)),
    "shrug":   ((-0.38, 0.25), (-0.55, 0.05), (0.38, 0.25), (0.55, 0.05)),
    "wave":    ((-0.18, 0.45), (-0.20, 0.90), (0.40, -0.10), (0.45, -0.60)),
    "think":   ((-0.18, 0.45), (-0.20, 0.90), (0.30, 0.40), (0.06, -0.12)),
    "sneak":   ((-0.30, 0.25), (-0.50, 0.40), (0.30, 0.25), (0.15, 0.50)),
}


def _face(d, cx, cy, r, kind, face, eyes_open, mouth_open, look):
    e = r * 0.36
    ex = r * 0.38
    lx = look * r * 0.10
    brow_up = face in ("shock", "happy")
    for s in (-1, 1):
        x = cx + s * ex + lx
        y = cy - r * 0.05
        if face == "sleep" or not eyes_open:
            d.arc([x - e * 0.7, y - e * 0.4, x + e * 0.7, y + e * 0.5], 10, 170, fill=INK, width=int(r * 0.08))
        else:
            big = 1.25 if face == "shock" else 1.0
            d.ellipse([x - e * 0.55 * big, y - e * 0.6 * big, x + e * 0.55 * big, y + e * 0.6 * big], fill="white")
            pr = e * (0.28 if face == "shock" else 0.33)
            px = x + lx * 0.8
            d.ellipse([px - pr, y - pr * 0.9, px + pr, y + pr * 1.1], fill=INK)
            if face == "sly":
                d.rectangle([x - e * 0.6, y - e * 0.7, x + e * 0.6, y - e * 0.05], fill=SKIN.get(kind, "#8a5a3c"))
        by = cy - r * (0.62 if brow_up else 0.48)
        tilt = {"angry": 0.16, "sad": -0.14, "sly": 0.08}.get(face, 0.0) * r
        inner_x, outer_x = x - s * e * 0.6, x + s * e * 0.6     # inner end is towards the nose
        d.line([(inner_x, by + tilt), (outer_x, by - tilt)], fill=INK, width=int(r * 0.09))
    my = cy + r * 0.50
    if kind in ("man", "grandpa"):
        mc = "#e8e4dc" if kind == "grandpa" else INK
        d.chord([cx - r * 0.45, my - r * 0.42, cx + r * 0.45, my + r * 0.12], 180, 360, fill=mc)
        my += r * 0.08
    if mouth_open > 0.05 or face == "shock":
        mo = max(mouth_open, 0.8 if face == "shock" else 0)
        w2 = r * (0.18 if face == "shock" else 0.22)
        d.ellipse([cx - w2, my - r * 0.06, cx + w2, my + r * (0.06 + 0.26 * mo)], fill="#6b1f1a")
        d.ellipse([cx - w2 * 0.6, my + r * (0.02 + 0.16 * mo), cx + w2 * 0.6, my + r * (0.06 + 0.26 * mo)],
                  fill="#d65a5a")
    elif face in ("happy", "sly"):
        d.arc([cx - r * 0.28, my - r * 0.22, cx + r * (0.28 if face == "happy" else 0.10), my + r * 0.12],
              10, 170, fill=INK, width=int(r * 0.08))
    elif face in ("sad", "angry"):
        d.arc([cx - r * 0.22, my, cx + r * 0.22, my + r * 0.26], 200, 340, fill=INK, width=int(r * 0.08))
    else:
        d.line([(cx - r * 0.16, my + r * 0.04), (cx + r * 0.16, my + r * 0.04)], fill=INK, width=int(r * 0.08))
    if kind in ("woman", "girl", "grandma"):
        d.ellipse([cx - r * 0.06, cy - r * 0.50, cx + r * 0.06, cy - r * 0.38], fill="#c0392b")


def _hair(d, cx, cy, r, kind, behind):
    if kind == "man":
        if not behind:
            d.chord([cx - r * 1.02, cy - r * 1.08, cx + r * 1.02, cy + r * 0.25], 180, 360, fill=HAIR)
    elif kind == "boy":
        if not behind:
            d.chord([cx - r * 1.04, cy - r * 1.10, cx + r * 1.04, cy + r * 0.20], 180, 360, fill=HAIR)
            for i in range(6):
                a = math.pi + i * math.pi / 5
                x, y = cx + math.cos(a) * r * 0.95, cy - r * 0.35 + math.sin(a) * r * 0.75
                d.ellipse([x - r * 0.28, y - r * 0.28, x + r * 0.28, y + r * 0.28], fill=HAIR)
    elif kind in ("woman", "girl"):
        if behind:
            d.ellipse([cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 0.95], fill=HAIR)
            if kind == "woman":
                d.ellipse([cx + r * 0.65, cy - r * 0.5, cx + r * 1.45, cy + r * 0.3], fill=HAIR)
            else:
                for s in (-1, 1):
                    d.rounded_rectangle([cx + s * r * 1.05 - r * 0.25, cy, cx + s * r * 1.05 + r * 0.25,
                                         cy + r * 1.5], int(r * 0.25), fill=HAIR)
        else:
            d.chord([cx - r * 1.04, cy - r * 1.08, cx + r * 1.04, cy + r * 0.05], 180, 360, fill=HAIR)
    elif kind == "grandma":
        if behind:
            d.ellipse([cx - r * 1.08, cy - r * 1.10, cx + r * 1.08, cy + r * 0.8], fill="#d9d9d9")
            d.ellipse([cx - r * 0.45, cy - r * 1.55, cx + r * 0.45, cy - r * 0.75], fill="#d9d9d9")
        else:
            d.chord([cx - r * 1.04, cy - r * 1.06, cx + r * 1.04, cy + r * 0.0], 180, 360, fill="#e3e3e3")
    elif kind == "grandpa" and not behind:
        for s in (-1, 1):
            d.ellipse([cx + s * r * 0.95 - r * 0.3, cy - r * 0.45, cx + s * r * 0.95 + r * 0.3, cy + r * 0.2],
                      fill="#e3e3e3")


@lru_cache(maxsize=4096)
def sprite(kind: str, shirt: str, lower: str, pose: str, face: str, eyes_open: bool,
           mouth: int, look: int, scale: float, hair: str = "") -> Image.Image:
    """One character frame as an RGBA sprite, feet at the bottom centre."""
    hgt, r = BODY.get(kind, BODY["man"])
    hgt, r = hgt * scale, r * scale
    S = SS
    cw, ch = int(hgt * 1.4 * S), int(hgt * 1.35 * S)
    im = Image.new("RGBA", (cw, ch))
    d = ImageDraw.Draw(im)
    skin = SKIN.get(kind, "#8a5a3c")
    cx = cw / 2
    feet = ch - 4 * S
    R = r * S
    head_cy = feet - hgt * S + R
    neck = head_cy + R * 0.95
    torso_h = hgt * S * (0.36 if kind in ("boy", "girl") else 0.40)
    hip = neck + torso_h
    tw = R * (1.55 if kind in ("man", "grandpa") else 1.35)
    aw = int(R * 0.42)
    # legs / lower garment
    if lower in ("mundu", "lungi", "checked") and kind in ("man", "grandpa"):
        col = {"mundu": "#f4f1ea", "lungi": "#2f6f4f", "checked": "#3b5f9a"}[lower]
        d.polygon([(cx - tw * 0.95, hip - 6), (cx + tw * 0.95, hip - 6), (cx + tw * 1.05, feet - R * 0.45),
                   (cx - tw * 1.05, feet - R * 0.45)], fill=col)
        if lower == "checked":
            for i in range(1, 6):
                y = hip + (feet - hip) * i / 6
                d.line([(cx - tw, y), (cx + tw, y)], fill="#c9d3e6", width=3 * S)
        d.rectangle([cx - tw * 1.0, hip - 10, cx + tw * 1.0, hip + 8], fill=shade(col, 0.85))
        for s in (-1, 1):
            d.ellipse([cx + s * tw * 0.5 - R * 0.35, feet - R * 0.5, cx + s * tw * 0.5 + R * 0.35, feet], fill=skin)
    elif kind in ("woman", "grandma"):
        col = shirt if lower in ("saree", "", None) else lower
        d.polygon([(cx - tw * 0.85, hip - torso_h * 0.3), (cx + tw * 0.85, hip - torso_h * 0.3),
                   (cx + tw * 1.15, feet - R * 0.3), (cx - tw * 1.15, feet - R * 0.3)], fill=col)
        d.line([(cx - tw * 1.1, feet - R * 0.55), (cx + tw * 1.1, feet - R * 0.55)], fill=shade(col, 0.7),
               width=int(R * 0.18))
        for s in (-1, 1):
            d.ellipse([cx + s * tw * 0.45 - R * 0.33, feet - R * 0.45, cx + s * tw * 0.45 + R * 0.33, feet],
                      fill=skin)
    elif kind == "girl":
        d.polygon([(cx - tw * 0.7, hip - torso_h * 0.4), (cx + tw * 0.7, hip - torso_h * 0.4),
                   (cx + tw * 1.25, hip + torso_h * 0.75), (cx - tw * 1.25, hip + torso_h * 0.75)], fill=shirt)
        for s in (-1, 1):
            x = cx + s * tw * 0.4
            d.line([(x, hip + torso_h * 0.7), (x, feet - R * 0.2)], fill=skin, width=int(R * 0.38))
            d.ellipse([x - R * 0.32, feet - R * 0.35, x + R * 0.38, feet], fill="#333")
    else:   # boy / trousers
        col = lower if (lower or "").startswith("#") else "#34495e"
        d.rectangle([cx - tw * 0.85, hip - 8, cx + tw * 0.85, hip + torso_h * 0.55], fill=col)
        for s in (-1, 1):
            x = cx + s * tw * 0.45
            d.line([(x, hip + torso_h * 0.5), (x, feet - R * 0.25)], fill=skin, width=int(R * 0.42))
            d.ellipse([x - R * 0.35, feet - R * 0.38, x + R * 0.42, feet], fill="#333")
    # torso
    if kind not in ("girl",):
        d.rounded_rectangle([cx - tw, neck, cx + tw, hip + 6], int(R * 0.45), fill=shirt)
    else:
        d.rounded_rectangle([cx - tw * 0.75, neck, cx + tw * 0.75, hip], int(R * 0.35), fill=shirt)
    if kind in ("woman", "grandma"):  # saree pallu
        d.polygon([(cx - tw * 0.2, neck), (cx + tw * 0.95, neck + 10), (cx + tw * 0.5, hip + torso_h * 0.6),
                   (cx - tw * 0.6, hip)], fill=shade(shirt, 0.82))
    if lower in ("banyan",) and kind in ("man", "grandpa"):
        d.rounded_rectangle([cx - tw * 0.7, neck, cx + tw * 0.7, hip + 6], int(R * 0.3), fill="#f7f7f2")
    d.rectangle([cx - R * 0.28, neck - R * 0.3, cx + R * 0.28, neck + R * 0.12], fill=skin)
    # arms
    (le, lh, re_, rh) = ARM_POSES.get(pose, ARM_POSES["stand"])
    th = torso_h
    sh_y = neck + R * 0.35
    sleeve = shirt if kind != "girl" else skin
    for (edx, edy), (hdx, hdy), sx in ((le, lh, cx - tw * 0.92), (re_, rh, cx + tw * 0.92)):
        ex, ey = sx + edx * th, sh_y + edy * th
        hx, hy = sx + hdx * th, sh_y + hdy * th
        _arm(d, sx, sh_y, ex, ey, hx, hy, sleeve, skin, aw)
    # head
    hk = hair or kind
    _hair(d, cx, head_cy, R, hk, behind=True)
    for s in (-1, 1):
        d.ellipse([cx + s * R * 0.98 - R * 0.18, head_cy - R * 0.15, cx + s * R * 0.98 + R * 0.18,
                   head_cy + R * 0.25], fill=shade(skin, 0.92))
    d.ellipse([cx - R, head_cy - R * 1.02, cx + R, head_cy + R * 1.02], fill=skin)
    _hair(d, cx, head_cy, R, hk, behind=False)
    _face(d, cx, head_cy, R, kind, face, eyes_open, mouth / 3.0, look)
    if pose == "think":
        pass
    im = im.resize((cw // S, ch // S), Image.LANCZOS)
    return im


# ----------------------------------------------------------------------------- props
def draw_prop(kind: str, s: float, label: str = "", t: float = 0.0) -> Image.Image:
    S = SS
    sz = int(420 * s * S)
    im = Image.new("RGBA", (sz, sz))
    d = ImageDraw.Draw(im)
    c = sz / 2
    u = sz / 420
    if kind == "tv":
        d.rounded_rectangle([40 * u, 80 * u, 380 * u, 330 * u], int(24 * u), fill="#6b4426")
        d.rounded_rectangle([70 * u, 110 * u, 300 * u, 300 * u], int(30 * u), fill="#9cc9e8" if label != "off" else "#202020")
        for i in range(2):
            d.ellipse([325 * u, (140 + i * 60) * u, 355 * u, (170 + i * 60) * u], fill="#d8d8d8")
        d.line([(170 * u, 80 * u), (110 * u, 10 * u)], fill="#555", width=int(6 * u))
        d.line([(210 * u, 80 * u), (280 * u, 10 * u)], fill="#555", width=int(6 * u))
        d.rectangle([90 * u, 330 * u, 330 * u, 360 * u], fill="#4a2f1a")
    elif kind == "remote":
        d.rounded_rectangle([170 * u, 60 * u, 250 * u, 360 * u], int(30 * u), fill="#2c2c2c")
        for r_ in range(5):
            for q in range(2):
                d.ellipse([(185 + q * 30) * u, (100 + r_ * 45) * u, (205 + q * 30) * u, (120 + r_ * 45) * u],
                          fill="#c0392b" if r_ == 0 else "#aaaaaa")
        if label == "cover":
            d.rounded_rectangle([160 * u, 50 * u, 260 * u, 370 * u], int(34 * u), outline=(255, 255, 255, 170),
                                width=int(8 * u))
    elif kind in ("tin", "biscuit_tin"):
        d.ellipse([80 * u, 260 * u, 340 * u, 330 * u], fill="#1f4e8c")
        d.rectangle([80 * u, 150 * u, 340 * u, 295 * u], fill="#2a64b0")
        d.ellipse([80 * u, 110 * u, 340 * u, 190 * u], fill="#3b7dd8")
        d.ellipse([120 * u, 125 * u, 300 * u, 175 * u], outline="#f1c40f", width=int(6 * u))
        for i in range(5):
            d.ellipse([(110 + i * 45) * u, 210 * u, (140 + i * 45) * u, 240 * u], fill="#f1c40f")
    elif kind in ("bag", "carry_bag"):
        col = "#f2f2f2" if not label.startswith("#") else label
        d.polygon([(110 * u, 140 * u), (310 * u, 140 * u), (340 * u, 380 * u), (80 * u, 380 * u)], fill=col)
        d.arc([140 * u, 60 * u, 200 * u, 200 * u], 180, 360, fill=col, width=int(16 * u))
        d.arc([220 * u, 60 * u, 280 * u, 200 * u], 180, 360, fill=col, width=int(16 * u))
        d.line([(130 * u, 200 * u), (300 * u, 200 * u)], fill="#d0d0d0", width=int(4 * u))
    elif kind == "bag_stack":
        for i in range(6):
            col = ["#f2f2f2", "#e74c3c", "#3498db", "#f1c40f", "#2ecc71", "#ecf0f1"][i]
            d.polygon([((60 + i * 18)) * u, (380 - i * 40) * u, (360 - i * 10) * u, (380 - i * 40) * u,
                       (320 - i * 8) * u, (330 - i * 40) * u, (100 + i * 14) * u, (330 - i * 40) * u], fill=col)
    elif kind == "gift":
        d.rectangle([90 * u, 170 * u, 330 * u, 360 * u], fill="#e84393")
        d.rectangle([75 * u, 140 * u, 345 * u, 190 * u], fill="#fd79a8")
        d.rectangle([195 * u, 140 * u, 225 * u, 360 * u], fill="#ffeaa7")
        d.ellipse([150 * u, 90 * u, 210 * u, 150 * u], outline="#ffeaa7", width=int(14 * u))
        d.ellipse([210 * u, 90 * u, 270 * u, 150 * u], outline="#ffeaa7", width=int(14 * u))
        for i in range(8):
            x, y = (110 + (i * 37) % 200) * u, (200 + (i * 53) % 140) * u
            d.ellipse([x, y, x + 14 * u, y + 14 * u], fill="#fff3")
    elif kind == "wrapper":
        d.polygon([(60 * u, 180 * u), (360 * u, 150 * u), (380 * u, 300 * u), (80 * u, 330 * u)], fill="#e84393")
        for i in range(10):
            x, y = (90 + (i * 31) % 260) * u, (190 + (i * 47) % 120) * u
            d.ellipse([x, y, x + 16 * u, y + 16 * u], fill="#ffeaa7")
    elif kind == "card":
        d.rectangle([110 * u, 120 * u, 310 * u, 320 * u], fill="#fdf6e3", outline="#e17055", width=int(8 * u))
        d.text((135 * u, 170 * u), "HAPPY", font=ImageFont.load_default(int(38 * u)) if hasattr(ImageFont, "load_default") else None,
               fill="#d63031")
        d.text((120 * u, 225 * u), "B'DAY", font=ImageFont.load_default(int(42 * u)), fill="#0984e3")
    elif kind == "ac":
        d.rounded_rectangle([30 * u, 140 * u, 390 * u, 260 * u], int(24 * u), fill="#f5f6fa")
        d.line([(60 * u, 230 * u), (360 * u, 230 * u)], fill="#bdc3c7", width=int(6 * u))
        d.ellipse([340 * u, 165 * u, 360 * u, 185 * u], fill="#2ecc71" if label != "off" else "#7f8c8d")
        if label != "off":
            for i in range(3):
                y = (285 + i * 30) * u
                d.arc([(90 + i * 40) * u, y - 20 * u, (330 - i * 40) * u, y + 20 * u], 20, 160, fill="#81ecec",
                      width=int(6 * u))
    elif kind == "fan":
        d.line([(c, 0), (c, 120 * u)], fill="#555", width=int(10 * u))
        a0 = t * 12
        for i in range(3):
            a = a0 + i * 2 * math.pi / 3
            x, y = c + math.cos(a) * 190 * u, 140 * u + math.sin(a) * 26 * u
            d.line([(c, 140 * u), (x, y)], fill="#8e7f6a", width=int(26 * u))
        d.ellipse([c - 30 * u, 115 * u, c + 30 * u, 165 * u], fill="#6b5b4b")
    elif kind == "fridge":
        d.rounded_rectangle([110 * u, 10 * u, 310 * u, 410 * u], int(20 * u), fill="#dfe6e9")
        d.line([(110 * u, 150 * u), (310 * u, 150 * u)], fill="#b2bec3", width=int(5 * u))
        d.rectangle([280 * u, 60 * u, 292 * u, 120 * u], fill="#636e72")
        d.rectangle([280 * u, 190 * u, 292 * u, 280 * u], fill="#636e72")
    elif kind in ("box", "icecream_box"):
        d.rounded_rectangle([90 * u, 170 * u, 330 * u, 340 * u], int(18 * u), fill="#fdfdfd")
        d.rounded_rectangle([80 * u, 145 * u, 340 * u, 185 * u], int(14 * u), fill="#e17055")
        d.ellipse([170 * u, 220 * u, 250 * u, 300 * u], fill="#fab1a0")
    elif kind == "phone":
        d.rounded_rectangle([160 * u, 80 * u, 260 * u, 340 * u], int(20 * u), fill="#2d3436")
        d.rectangle([172 * u, 110 * u, 248 * u, 300 * u], fill="#74b9ff")
    elif kind == "cup":
        d.polygon([(150 * u, 200 * u), (270 * u, 200 * u), (255 * u, 330 * u), (165 * u, 330 * u)], fill="#fdfdfd")
        d.arc([250 * u, 220 * u, 310 * u, 290 * u], 270, 90, fill="#fdfdfd", width=int(12 * u))
        d.ellipse([140 * u, 320 * u, 280 * u, 345 * u], fill="#dfe6e9")
        d.line([(160 * u, 240 * u), (260 * u, 240 * u)], fill="#d4a017", width=int(6 * u))
    elif kind == "newspaper":
        d.rectangle([90 * u, 120 * u, 330 * u, 320 * u], fill="#ecf0f1")
        for i in range(7):
            d.line([(110 * u, (150 + i * 22) * u), (310 * u, (150 + i * 22) * u)], fill="#95a5a6", width=int(5 * u))
    elif kind == "plate":
        d.ellipse([70 * u, 220 * u, 350 * u, 320 * u], fill="#f5f6fa")
        d.ellipse([110 * u, 235 * u, 310 * u, 305 * u], fill="#ffeaa7")
    elif kind == "table":
        d.rectangle([20 * u, 220 * u, 400 * u, 250 * u], fill="#7b4f2c")
        d.rectangle([50 * u, 250 * u, 75 * u, 410 * u], fill="#5a3820")
        d.rectangle([345 * u, 250 * u, 370 * u, 410 * u], fill="#5a3820")
    elif kind == "almirah":
        d.rectangle([60 * u, 0, 360 * u, 410 * u], fill="#6b4426")
        d.line([(210 * u, 0), (210 * u, 410 * u)], fill="#4a2f1a", width=int(6 * u))
        for x in (190, 230):
            d.ellipse([x * u, 200 * u, (x + 12) * u, 212 * u], fill="#f1c40f")
    elif kind == "shoes":
        for i in range(2):
            x = (110 + i * 110) * u
            d.chord([x, 260 * u, x + 120 * u, 360 * u], 180, 360, fill="#6d4c41")
            d.ellipse([x + 20 * u, 300 * u, x + 50 * u, 330 * u], fill="#8d6e63")
    elif kind == "sign":
        f = font(int(56 * u))
        tw_ = f.getlength(label) if label else 200 * u
        d.rounded_rectangle([c - tw_ / 2 - 30 * u, 150 * u, c + tw_ / 2 + 30 * u, 260 * u], int(18 * u),
                            fill="#fdf6e3", outline="#2d3436", width=int(6 * u))
        if label:
            d.text((c - tw_ / 2, 165 * u), label, font=f, fill="#2d3436")
    elif kind in ("book", "notebook"):
        d.polygon([(70 * u, 170 * u), (210 * u, 200 * u), (210 * u, 350 * u), (70 * u, 320 * u)], fill="#fdf6e3")
        d.polygon([(350 * u, 170 * u), (210 * u, 200 * u), (210 * u, 350 * u), (350 * u, 320 * u)], fill="#f5ecd5")
        for i in range(5):
            y = (215 + i * 22) * u
            d.line([(90 * u, y), (195 * u, y + 20 * u)], fill="#7f8fa6", width=int(4 * u))
            d.line([(225 * u, y + 20 * u), (330 * u, y)], fill="#7f8fa6", width=int(4 * u))
        d.line([(210 * u, 200 * u), (210 * u, 350 * u)], fill="#c23616", width=int(6 * u))
    elif kind == "book_stack":
        for i, col in enumerate(["#c0392b", "#2980b9", "#27ae60", "#8e44ad", "#d35400"]):
            d.rectangle([(90 + i * 6) * u, (330 - i * 45) * u, (330 - i * 6) * u, (370 - i * 45) * u], fill=col)
            d.rectangle([(300 - i * 6) * u, (334 - i * 45) * u, (326 - i * 6) * u, (366 - i * 45) * u], fill="#f5ecd5")
    elif kind == "bat":
        d.rounded_rectangle([185 * u, 20 * u, 235 * u, 140 * u], int(14 * u), fill="#2d3436")
        d.rounded_rectangle([165 * u, 130 * u, 255 * u, 400 * u], int(26 * u), fill="#f0c27b")
        d.line([(210 * u, 150 * u), (210 * u, 380 * u)], fill="#d9a85b", width=int(5 * u))
    elif kind == "ball":
        d.ellipse([170 * u, 170 * u, 250 * u, 250 * u], fill="#e84118" if label != "tennis" else "#c4e538")
        d.arc([180 * u, 175 * u, 240 * u, 245 * u], 300, 60, fill="#f5f6fa", width=int(4 * u))
    elif kind == "stumps":
        for i in range(3):
            x = (160 + i * 45) * u
            d.rectangle([x, 120 * u, x + 18 * u, 400 * u], fill="#f5f6fa", outline="#b2bec3", width=int(3 * u))
        d.rectangle([155 * u, 110 * u, 270 * u, 124 * u], fill="#e1b12c")
    elif kind == "landline":
        d.rounded_rectangle([100 * u, 220 * u, 320 * u, 340 * u], int(30 * u), fill="#2d3436" if not label else label)
        d.rounded_rectangle([90 * u, 170 * u, 330 * u, 225 * u], int(26 * u), fill="#353b48")
        d.ellipse([160 * u, 240 * u, 260 * u, 330 * u], fill="#dcdde1")
        for i in range(8):
            a = i * math.pi / 4
            d.ellipse([210 * u + math.cos(a) * 32 * u - 7 * u, 285 * u + math.sin(a) * 32 * u - 7 * u,
                       210 * u + math.cos(a) * 32 * u + 7 * u, 285 * u + math.sin(a) * 32 * u + 7 * u], fill="#2f3640")
    elif kind == "suitcase":
        d.rounded_rectangle([60 * u, 150 * u, 360 * u, 380 * u], int(22 * u), fill="#8e44ad" if not label.startswith("#") else label)
        d.rounded_rectangle([170 * u, 105 * u, 250 * u, 160 * u], int(14 * u), outline="#2d3436", width=int(12 * u))
        d.line([(60 * u, 265 * u), (360 * u, 265 * u)], fill="#6c3483", width=int(8 * u))
        for x in (110, 300):
            d.rectangle([x * u, 140 * u, (x + 14) * u, 390 * u], fill="#f1c40f")
    elif kind == "kerchief":
        d.polygon([(90 * u, 260 * u), (330 * u, 240 * u), (350 * u, 330 * u), (100 * u, 340 * u)], fill="#ecf0f1")
        for i in range(4):
            d.line([((110 + i * 60) * u, 255 * u), ((115 + i * 60) * u, 335 * u)], fill="#3498db", width=int(5 * u))
    elif kind in ("glass", "steel_glass"):
        d.polygon([(150 * u, 140 * u), (270 * u, 140 * u), (255 * u, 340 * u), (165 * u, 340 * u)], fill="#d7dde3")
        d.polygon([(160 * u, 150 * u), (185 * u, 150 * u), (180 * u, 330 * u), (170 * u, 330 * u)], fill="#f5f6fa")
        d.ellipse([150 * u, 128 * u, 270 * u, 152 * u], fill="#b8c2cc")
    elif kind == "cassette":
        d.rounded_rectangle([60 * u, 140 * u, 360 * u, 330 * u], int(16 * u), fill="#2d3436")
        d.rectangle([100 * u, 165 * u, 320 * u, 220 * u], fill="#f5f6fa")
        for x in (140, 280):
            d.ellipse([(x - 30) * u, 235 * u, (x + 30) * u, 295 * u], fill="#dcdde1")
            d.ellipse([(x - 12) * u, 253 * u, (x + 12) * u, 277 * u], fill="#2d3436")
    elif kind == "fish_plate":
        d.ellipse([60 * u, 230 * u, 360 * u, 330 * u], fill="#f5f6fa")
        d.ellipse([120 * u, 245 * u, 290 * u, 300 * u], fill="#e17055")
        d.polygon([(285 * u, 272 * u), (330 * u, 245 * u), (330 * u, 300 * u)], fill="#e17055")
        d.ellipse([140 * u, 260 * u, 155 * u, 275 * u], fill="#2d3436")
    elif kind == "cat":
        col = label if label.startswith("#") else "#e67e22"
        d.ellipse([120 * u, 230 * u, 320 * u, 370 * u], fill=col)
        d.ellipse([90 * u, 150 * u, 210 * u, 270 * u], fill=col)
        d.polygon([(95 * u, 175 * u), (105 * u, 110 * u), (140 * u, 160 * u)], fill=col)
        d.polygon([(160 * u, 160 * u), (195 * u, 110 * u), (205 * u, 175 * u)], fill=col)
        d.ellipse([118 * u, 195 * u, 138 * u, 215 * u], fill="#2d3436")
        d.ellipse([162 * u, 195 * u, 182 * u, 215 * u], fill="#2d3436")
        d.arc([300 * u, 180 * u, 380 * u, 330 * u], 200, 90, fill=col, width=int(18 * u))
        for sx in (1, -1):
            d.line([(150 * u, 230 * u), ((150 + sx * 60) * u, 220 * u)], fill="#2d3436", width=int(3 * u))
    elif kind in ("bottle", "jar"):
        d.rounded_rectangle([140 * u, 150 * u, 280 * u, 380 * u], int(30 * u), fill=label if label.startswith("#") else "#f6e58d")
        d.rectangle([165 * u, 110 * u, 255 * u, 155 * u], fill="#c0392b")
        d.rectangle([150 * u, 230 * u, 270 * u, 300 * u], fill="#fdf6e3")
    elif kind == "radio":
        d.rounded_rectangle([50 * u, 170 * u, 370 * u, 360 * u], int(24 * u), fill="#a0522d")
        d.ellipse([80 * u, 200 * u, 220 * u, 340 * u], fill="#3d2b1f")
        for i in range(5):
            d.line([(240 * u, (215 + i * 22) * u), (345 * u, (215 + i * 22) * u)], fill="#f5deb3", width=int(6 * u))
        d.line([(300 * u, 170 * u), (360 * u, 40 * u)], fill="#95a5a6", width=int(6 * u))
    elif kind == "cylinder":
        d.rounded_rectangle([120 * u, 100 * u, 300 * u, 400 * u], int(70 * u), fill="#c0392b")
        d.rectangle([180 * u, 60 * u, 240 * u, 110 * u], fill="#7f8c8d")
        d.ellipse([165 * u, 40 * u, 255 * u, 75 * u], outline="#7f8c8d", width=int(10 * u))
        d.rectangle([120 * u, 330 * u, 300 * u, 345 * u], fill="#962d22")
    elif kind == "mosquito_bat":
        d.ellipse([110 * u, 40 * u, 310 * u, 250 * u], outline="#f1c40f", width=int(14 * u))
        for i in range(1, 6):
            x = (110 + i * 33) * u
            d.line([(x, 50 * u), (x, 240 * u)], fill=(200, 200, 200, 160), width=int(2 * u))
        d.rounded_rectangle([190 * u, 245 * u, 230 * u, 400 * u], int(12 * u), fill="#e67e22")
    elif kind == "mirror":
        d.rounded_rectangle([60 * u, 20 * u, 360 * u, 400 * u], int(30 * u), fill="#6b4426")
        d.rounded_rectangle([85 * u, 45 * u, 335 * u, 375 * u], int(20 * u), fill="#bfe3f2")
        d.line([(120 * u, 100 * u), (190 * u, 60 * u)], fill="white", width=int(10 * u))
    elif kind == "scissors":
        d.line([(120 * u, 300 * u), (300 * u, 140 * u)], fill="#95a5a6", width=int(16 * u))
        d.line([(120 * u, 140 * u), (300 * u, 300 * u)], fill="#7f8c8d", width=int(16 * u))
        d.ellipse([80 * u, 280 * u, 140 * u, 340 * u], outline="#e74c3c", width=int(12 * u))
        d.ellipse([80 * u, 100 * u, 140 * u, 160 * u], outline="#e74c3c", width=int(12 * u))
    elif kind == "tap":
        d.rectangle([60 * u, 120 * u, 240 * u, 160 * u], fill="#95a5a6")
        d.rectangle([210 * u, 120 * u, 250 * u, 220 * u], fill="#95a5a6")
        d.rectangle([130 * u, 80 * u, 170 * u, 125 * u], fill="#c0392b")
        if label == "on":
            d.rectangle([218 * u, 220 * u, 242 * u, 400 * u], fill="#74b9ff")
    elif kind == "chair":
        d.rectangle([110 * u, 40 * u, 140 * u, 400 * u], fill="#6b4426")
        d.rectangle([110 * u, 220 * u, 320 * u, 250 * u], fill="#7b4f2c")
        d.rectangle([290 * u, 220 * u, 320 * u, 400 * u], fill="#6b4426")
        d.rectangle([110 * u, 60 * u, 140 * u, 220 * u], fill="#7b4f2c")
    elif kind == "lamp":
        d.ellipse([150 * u, 300 * u, 270 * u, 370 * u], fill="#b8860b")
        d.polygon([(170 * u, 160 * u), (250 * u, 160 * u), (240 * u, 320 * u), (180 * u, 320 * u)], fill=(220, 240, 255, 170))
        d.ellipse([195 * u, 190 * u, 225 * u, 250 * u], fill="#f9ca24")
    elif kind == "envelope":
        d.rectangle([80 * u, 160 * u, 340 * u, 320 * u], fill="#fdf6e3", outline="#b2bec3", width=int(4 * u))
        d.polygon([(80 * u, 160 * u), (210 * u, 250 * u), (340 * u, 160 * u)], fill="#f5ecd5", outline="#b2bec3")
    elif kind == "perfume":
        d.rounded_rectangle([150 * u, 170 * u, 270 * u, 360 * u], int(26 * u), fill=(155, 89, 182, 220))
        d.rectangle([185 * u, 120 * u, 235 * u, 172 * u], fill="#f1c40f")
    elif kind == "watch":
        d.rectangle([185 * u, 80 * u, 235 * u, 340 * u], fill="#c0c0c0")
        d.ellipse([150 * u, 150 * u, 270 * u, 270 * u], fill="#f1c40f")
        d.ellipse([165 * u, 165 * u, 255 * u, 255 * u], fill="#fdfdfd")
        d.line([(210 * u, 210 * u), (210 * u, 180 * u)], fill="#2d3436", width=int(5 * u))
        d.line([(210 * u, 210 * u), (235 * u, 210 * u)], fill="#2d3436", width=int(5 * u))
    elif kind == "pen":
        d.line([(120 * u, 320 * u), (300 * u, 120 * u)], fill="#2980b9", width=int(18 * u))
        d.polygon([(120 * u, 320 * u), (100 * u, 345 * u), (132 * u, 334 * u)], fill="#2d3436")
    elif kind == "bus_seat":
        d.rounded_rectangle([40 * u, 120 * u, 380 * u, 260 * u], int(20 * u), fill="#16a085")
        d.rounded_rectangle([40 * u, 240 * u, 380 * u, 320 * u], int(20 * u), fill="#138d75")
        d.rectangle([60 * u, 320 * u, 80 * u, 410 * u], fill="#7f8c8d")
        d.rectangle([340 * u, 320 * u, 360 * u, 410 * u], fill="#7f8c8d")
    elif kind == "emergency_light":   # rechargeable LED light; label "on" glows
        on = label == "on"
        if on:
            d.ellipse([10 * u, 60 * u, 410 * u, 400 * u], fill=(255, 244, 179, 90))
        d.rounded_rectangle([70 * u, 150 * u, 350 * u, 330 * u], int(26 * u), fill="#ecf0f1", outline="#95a5a6", width=int(5 * u))
        d.rounded_rectangle([95 * u, 175 * u, 325 * u, 270 * u], int(14 * u), fill="#fff7c2" if on else "#bdc3c7")
        for i in range(6):
            for j in range(2):
                d.ellipse([(112 + i * 35) * u, (190 + j * 40) * u, (132 + i * 35) * u, (210 + j * 40) * u],
                          fill="#ffffff" if on else "#95a5a6")
        d.rounded_rectangle([150 * u, 100 * u, 270 * u, 160 * u], int(20 * u), outline="#95a5a6", width=int(12 * u))
        d.ellipse([290 * u, 290 * u, 315 * u, 315 * u], fill="#2ecc71" if on else "#e74c3c")
    elif kind == "candle":
        d.rectangle([185 * u, 200 * u, 235 * u, 380 * u], fill="#fdfdfd", outline="#dfe6e9", width=int(3 * u))
        fl = 1 + 0.12 * math.sin(t * 20)
        d.ellipse([195 * u, (200 - 70 * fl) * u, 225 * u, 205 * u], fill="#f9ca24")
        d.ellipse([202 * u, (200 - 40 * fl) * u, 218 * u, 200 * u], fill="#e67e22")
    elif kind == "torch":
        d.rounded_rectangle([100 * u, 180 * u, 300 * u, 250 * u], int(20 * u), fill="#2c3e50")
        d.polygon([(300 * u, 165 * u), (360 * u, 140 * u), (360 * u, 290 * u), (300 * u, 265 * u)], fill="#7f8c8d")
        d.ellipse([340 * u, 150 * u, 375 * u, 280 * u], fill="#f9ca24" if label == "on" else "#4a4a4a")
    elif kind == "appam_pan":   # label "stuck" = broken appam, "good" = lacy appam
        d.ellipse([40 * u, 170 * u, 380 * u, 330 * u], fill="#2d3436")
        d.rectangle([0, 235 * u, 50 * u, 260 * u], fill="#2d3436")
        d.rectangle([370 * u, 235 * u, 420 * u, 260 * u], fill="#2d3436")
        d.ellipse([70 * u, 185 * u, 350 * u, 310 * u], fill="#3d4448" if label != "nonstick" else "#c0392b")
        if label in ("good", "nonstick"):
            d.ellipse([90 * u, 195 * u, 330 * u, 300 * u], fill="#fdf6e3")
            d.ellipse([160 * u, 220 * u, 260 * u, 275 * u], fill="#f5deb3")
        elif label == "stuck":
            for i in range(6):
                x0 = (100 + i * 38) * u
                d.polygon([(x0, 230 * u), (x0 + 30 * u, 215 * u), (x0 + 25 * u, 270 * u)], fill="#e1d5b5")
    elif kind == "chirava":   # traditional coconut scraper stool
        d.rectangle([60 * u, 280 * u, 330 * u, 320 * u], fill="#8b5a2b")
        d.rectangle([80 * u, 320 * u, 110 * u, 400 * u], fill="#6b4426")
        d.rectangle([280 * u, 320 * u, 310 * u, 400 * u], fill="#6b4426")
        d.polygon([(300 * u, 285 * u), (360 * u, 200 * u), (380 * u, 210 * u), (325 * u, 290 * u)], fill="#95a5a6")
        for i in range(5):
            d.line([(355 * u + i * 4 * u, 205 * u + i * 2 * u), (375 * u, 195 * u + i * 6 * u)], fill="#636e72", width=int(3 * u))
    elif kind == "scraper_machine":   # electric coconut scraper
        d.rounded_rectangle([90 * u, 220 * u, 330 * u, 380 * u], int(30 * u), fill="#fdfdfd", outline="#b2bec3", width=int(5 * u))
        d.ellipse([140 * u, 120 * u, 280 * u, 240 * u], fill="#dfe6e9")
        d.ellipse([175 * u, 150 * u, 245 * u, 210 * u], fill="#95a5a6")
        d.ellipse([120 * u, 290 * u, 300 * u, 360 * u], fill="#fdfdfd", outline="#dfe6e9", width=int(4 * u))
        for i in range(9):
            d.ellipse([(140 + i * 17) * u, 305 * u, (152 + i * 17) * u, 317 * u], fill="#ffffff", outline="#ecf0f1")
        d.ellipse([280 * u, 240 * u, 305 * u, 265 * u], fill="#e74c3c")
    elif kind == "onion":
        d.ellipse([130 * u, 170 * u, 290 * u, 340 * u], fill="#8e44ad")
        d.polygon([(195 * u, 175 * u), (210 * u, 110 * u), (225 * u, 175 * u)], fill="#27ae60")
        d.arc([150 * u, 180 * u, 270 * u, 330 * u], 120, 240, fill="#c39bd3", width=int(5 * u))
    elif kind == "chopper":   # pull-cord vegetable chopper
        d.rounded_rectangle([110 * u, 190 * u, 310 * u, 370 * u], int(36 * u), fill=(220, 240, 255, 200), outline="#74b9ff", width=int(5 * u))
        d.rounded_rectangle([100 * u, 150 * u, 320 * u, 200 * u], int(20 * u), fill="#27ae60")
        d.line([(320 * u, 175 * u), (380 * u, 150 * u)], fill="#2d3436", width=int(5 * u))
        d.ellipse([370 * u, 135 * u, 405 * u, 165 * u], fill="#27ae60")
        for i in range(10):
            x, y = (135 + (i * 37) % 150) * u, (280 + (i * 23) % 70) * u
            d.rectangle([x, y, x + 18 * u, y + 14 * u], fill="#a569bd" if i % 2 else "#e74c3c")
    elif kind == "cooker":   # pressure cooker; label "whistle" shows steam
        d.ellipse([80 * u, 330 * u, 320 * u, 380 * u], fill="#95a5a6")
        d.rectangle([80 * u, 200 * u, 320 * u, 355 * u], fill="#bdc3c7")
        d.ellipse([75 * u, 175 * u, 325 * u, 230 * u], fill="#d5dbdb")
        d.rounded_rectangle([300 * u, 190 * u, 410 * u, 215 * u], int(10 * u), fill="#2d3436")
        d.rectangle([190 * u, 140 * u, 230 * u, 185 * u], fill="#2d3436")
        if label == "whistle":
            for i in range(3):
                d.ellipse([(170 + i * 25) * u, (40 + i * 30) * u, (250 + i * 25) * u, (100 + i * 30) * u], fill=(255, 255, 255, 170))
    elif kind == "tiffin":   # 3-tier steel tiffin carrier
        for i in range(3):
            y = 170 + i * 65
            d.rounded_rectangle([130 * u, y * u, 290 * u, (y + 60) * u], int(12 * u), fill="#c9d1d6" if i % 2 == 0 else "#b2bec3")
        d.rectangle([115 * u, 160 * u, 135 * u, 360 * u], fill="#95a5a6")
        d.rectangle([285 * u, 160 * u, 305 * u, 360 * u], fill="#95a5a6")
        d.arc([150 * u, 90 * u, 270 * u, 200 * u], 180, 360, fill="#636e72", width=int(10 * u))
    elif kind == "lunchbox":   # insulated lunch box; label "hot" shows steam
        d.rounded_rectangle([90 * u, 200 * u, 330 * u, 360 * u], int(30 * u), fill="#0984e3")
        d.rounded_rectangle([90 * u, 180 * u, 330 * u, 230 * u], int(20 * u), fill="#74b9ff")
        d.rectangle([180 * u, 205 * u, 240 * u, 255 * u], fill="#dfe6e9")
        if label == "hot":
            for i in range(3):
                x = (150 + i * 55) * u
                d.arc([x, 80 * u, x + 40 * u, 170 * u], 90, 270, fill=(255, 255, 255, 200), width=int(8 * u))
    elif kind == "idiyappam":   # idiyappam press
        d.rounded_rectangle([160 * u, 150 * u, 260 * u, 330 * u], int(14 * u), fill="#c9d1d6")
        d.rectangle([140 * u, 140 * u, 280 * u, 160 * u], fill="#95a5a6")
        d.rectangle([200 * u, 40 * u, 220 * u, 145 * u], fill="#636e72")
        d.rounded_rectangle([130 * u, 30 * u, 290 * u, 55 * u], int(10 * u), fill="#e67e22" if label == "easy" else "#636e72")
        for i in range(6):
            d.line([((172 + i * 15) * u, 330 * u), ((168 + i * 15) * u, 400 * u)], fill="#fdfdfd", width=int(4 * u))
    elif kind == "powerbank":
        d.rounded_rectangle([140 * u, 110 * u, 280 * u, 360 * u], int(22 * u), fill="#2d3436")
        for i in range(4):
            d.ellipse([(165 + i * 25) * u, 320 * u, (180 + i * 25) * u, 335 * u], fill="#00b894")
        d.rectangle([195 * u, 95 * u, 225 * u, 112 * u], fill="#636e72")
    elif kind == "specs":
        for x0 in (90, 230):
            d.ellipse([x0 * u, 180 * u, (x0 + 100) * u, 260 * u], outline="#2d3436", width=int(10 * u), fill=(200, 230, 255, 120))
        d.arc([185 * u, 195 * u, 235 * u, 235 * u], 200, 340, fill="#2d3436", width=int(8 * u))
        if label == "chain":
            d.arc([60 * u, 150 * u, 360 * u, 420 * u], 20, 160, fill="#f1c40f", width=int(5 * u))
    elif kind == "alarm_clock":
        sh = math.sin(t * 40) * 8 * u if label == "ring" else 0
        d.ellipse([(100 * u + sh), 140 * u, (320 * u + sh), 360 * u], fill="#e74c3c")
        d.ellipse([(125 * u + sh), 165 * u, (295 * u + sh), 335 * u], fill="#fdfdfd")
        d.ellipse([(95 * u + sh), 100 * u, (165 * u + sh), 160 * u], fill="#f1c40f")
        d.ellipse([(255 * u + sh), 100 * u, (325 * u + sh), 160 * u], fill="#f1c40f")
        d.line([(210 * u + sh, 250 * u), (210 * u + sh, 190 * u)], fill="#2d3436", width=int(7 * u))
        d.line([(210 * u + sh, 250 * u), (255 * u + sh, 250 * u)], fill="#2d3436", width=int(7 * u))
        d.line([(140 * u, 360 * u), (120 * u, 395 * u)], fill="#2d3436", width=int(8 * u))
        d.line([(280 * u, 360 * u), (300 * u, 395 * u)], fill="#2d3436", width=int(8 * u))
    elif kind == "kettle":
        d.rounded_rectangle([110 * u, 340 * u, 310 * u, 380 * u], int(10 * u), fill="#2d3436")
        d.polygon([(130 * u, 340 * u), (290 * u, 340 * u), (270 * u, 150 * u), (150 * u, 150 * u)], fill="#fdfdfd", outline="#b2bec3")
        d.ellipse([150 * u, 130 * u, 270 * u, 170 * u], fill="#dfe6e9")
        d.polygon([(140 * u, 170 * u), (90 * u, 140 * u), (100 * u, 190 * u)], fill="#fdfdfd", outline="#b2bec3")
        d.arc([250 * u, 170 * u, 340 * u, 320 * u], 270, 90, fill="#2d3436", width=int(16 * u))
        d.ellipse([200 * u, 300 * u, 220 * u, 320 * u], fill="#0984e3" if label == "on" else "#b2bec3")
    elif kind == "noodles":
        d.rounded_rectangle([110 * u, 150 * u, 310 * u, 350 * u], int(10 * u), fill="#f1c40f")
        d.rectangle([110 * u, 230 * u, 310 * u, 280 * u], fill="#e74c3c")
        for i in range(4):
            d.arc([(130 + i * 40) * u, 170 * u, (170 + i * 40) * u, 220 * u], 0, 180, fill="#d35400", width=int(5 * u))
    elif kind == "bottle_leak":   # school water bottle; label "leak" drips
        d.rounded_rectangle([150 * u, 130 * u, 270 * u, 380 * u], int(30 * u), fill="#00cec9")
        d.rounded_rectangle([165 * u, 90 * u, 255 * u, 135 * u], int(10 * u), fill="#e17055")
        d.rectangle([150 * u, 220 * u, 270 * u, 260 * u], fill="#81ecec")
        if label == "leak":
            for i in range(3):
                y = (300 + ((t * 300 + i * 60) % 120)) * u
                d.ellipse([(180 + i * 25) * u, y, (196 + i * 25) * u, y + 24 * u], fill="#74b9ff")
    elif kind == "diary":
        d.rounded_rectangle([110 * u, 90 * u, 310 * u, 380 * u], int(12 * u), fill="#6c2a1a")
        d.rectangle([110 * u, 90 * u, 135 * u, 380 * u], fill="#4a1c11")
        f = font(int(56 * u))
        tl = label or "2027"
        d.text((222 * u - f.getlength(tl) / 2, 200 * u), tl, font=f, fill="#f1c40f")
        return im.resize((sz // S, sz // S), Image.LANCZOS)
    elif kind == "board":   # card with a title bar and text lines: label "TITLE|line 1|line 2"
        parts = (label or "").split("|")
        d.rounded_rectangle([20 * u, 30 * u, 400 * u, 400 * u], int(16 * u), fill="#fdfdfd", outline="#b2bec3",
                            width=int(4 * u))
        d.rectangle([20 * u, 30 * u, 400 * u, 100 * u], fill="#2e6fd8")
        ft, fl = font(int(36 * u)), font(int(40 * u))
        if parts and parts[0]:
            d.text((210 * u - ft.getlength(parts[0]) / 2, 42 * u), parts[0], font=ft, fill="white")
        for i, ln in enumerate(parts[1:5]):
            y = (130 + i * 66) * u
            col = "#d63031" if any(ch.isdigit() for ch in ln) else "#2d3436"
            d.text((50 * u, y), ln, font=fl, fill=col)
            d.line([(50 * u, y + 56 * u), (370 * u, y + 56 * u)], fill="#dfe6e9", width=int(3 * u))
        return im.resize((sz // S, sz // S), Image.LANCZOS)
    else:  # unknown -> small parcel
        d.rounded_rectangle([120 * u, 180 * u, 300 * u, 340 * u], int(14 * u), fill="#d4a373")
    if label and not label.startswith("#") and label not in ("on", "off", "tennis", "good", "stuck", "nonstick", "whistle", "hot", "easy", "chain", "ring", "leak") and kind not in ("sign", "tv", "ac", "remote", "bag", "carry_bag"):
        f = font(int(44 * u))
        tw_ = f.getlength(label)
        d.text((c - tw_ / 2, 360 * u), label, font=f, fill="white", stroke_width=int(5 * u), stroke_fill="#222")
    return im.resize((sz // S, sz // S), Image.LANCZOS)


# ----------------------------------------------------------------------------- effects
def fx_mark(d, x, y, kind, t):
    bob = math.sin(t * 9) * 8
    if kind == "exclaim":
        for i, dx in enumerate((-22, 22)):
            d.rounded_rectangle([x + dx - 12, y - 110 + bob, x + dx + 12, y - 30 + bob], 10, fill="#e74c3c")
            d.ellipse([x + dx - 12, y - 16 + bob, x + dx + 12, y + 8 + bob], fill="#e74c3c")
    elif kind == "question":
        f = font(120)
        d.text((x - 30, y - 140 + bob), "?", font=f, fill="#f1c40f", stroke_width=6, stroke_fill="#222")
    elif kind == "sweat":
        d.ellipse([x + 60, y + 40 + (t * 120) % 60, x + 90, y + 85 + (t * 120) % 60], fill="#74b9ff")
    elif kind == "hearts":
        for i in range(3):
            yy = y - 60 - ((t * 90 + i * 40) % 140)
            xx = x - 60 + i * 60
            d.ellipse([xx - 18, yy - 14, xx, yy + 4], fill="#e84393")
            d.ellipse([xx - 2, yy - 14, xx + 16, yy + 4], fill="#e84393")
            d.polygon([(xx - 18, yy - 2), (xx + 16, yy - 2), (xx - 1, yy + 22)], fill="#e84393")
    elif kind == "zzz":
        f = font(60)
        for i in range(3):
            yy = y - 40 - ((t * 60 + i * 45) % 135)
            d.text((x + 40 + i * 25, yy), "z", font=f, fill="white", stroke_width=4, stroke_fill="#333")
    elif kind == "sparkle":
        for i in range(5):
            a = t * 3 + i * 1.3
            xx, yy = x + math.cos(a) * 140, y - 60 + math.sin(a * 1.3) * 80
            r = 10 + 6 * math.sin(t * 8 + i)
            d.polygon([(xx, yy - r * 2), (xx + r * 0.5, yy), (xx, yy + r * 2), (xx - r * 0.5, yy)], fill="#ffeaa7")
            d.polygon([(xx - r * 2, yy), (xx, yy + r * 0.5), (xx + r * 2, yy), (xx, yy - r * 0.5)], fill="#ffeaa7")
    elif kind == "lines":   # speed / shock lines
        for i in range(10):
            a = i * math.pi / 5 + t
            d.line([(x + math.cos(a) * 170, y - 80 + math.sin(a) * 170),
                    (x + math.cos(a) * 230, y - 80 + math.sin(a) * 230)], fill="#2d3436", width=6)


# ----------------------------------------------------------------------------- scene renderer
def _talk_level(env: np.ndarray, t: float) -> int:
    i = int(t * 50)
    if i < 0 or i >= len(env):
        return 0
    v = env[i]
    return 0 if v < 0.06 else (1 if v < 0.2 else (2 if v < 0.4 else 3))


def _wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    if sr != SR:
        a = np.interp(np.arange(0, len(a) * SR / sr) * sr / SR, np.arange(len(a)), a)
    return a


def _env(a: np.ndarray) -> np.ndarray:
    hop = SR // 50
    n = len(a) // hop
    e = np.array([np.sqrt(np.mean(a[i * hop:(i + 1) * hop] ** 2)) for i in range(n)]) if n else np.zeros(1)
    return e / (e.max() + 1e-9)


def clean(text: str) -> str:
    """Drop emoji and symbols the Malayalam font cannot draw."""
    import re
    return re.sub(r"[^\u0d00-\u0d7f\u0020-\u007e\u2018-\u201d\u2026\u200c\u200d]", "", text or "").strip()


def _text_png(text: str, size: int = 62, col=(255, 255, 255), stroke=(0, 0, 0)) -> Image.Image:
    text = clean(text)
    f = font(size)
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if f.getlength(t) > W - 150 and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines += [cur] if cur else []
    lh = int(size * 1.5)
    im = Image.new("RGBA", (W, lh * len(lines) + 40))
    sh = Image.new("RGBA", im.size)
    d, ds = ImageDraw.Draw(im), ImageDraw.Draw(sh)
    for i, l in enumerate(lines):
        x = (W - f.getlength(l)) / 2
        ds.text((x + 4, 24 + i * lh), l, font=f, fill=(0, 0, 0, 200), stroke_width=8, stroke_fill=(0, 0, 0, 200))
        d.text((x, 20 + i * lh), l, font=f, fill=col + (255,), stroke_width=3, stroke_fill=stroke + (255,))
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), im)


def _band() -> Image.Image:
    a = np.zeros((H, W), dtype=np.uint8)
    for y in range(0, 760):
        v = 150 if y < 560 else int(150 * (1 - (y - 560) / 200))
        a[y, :] = v
    im = Image.new("RGBA", (W, H), (12, 10, 20, 0))
    im.putalpha(Image.fromarray(a))
    return im


TEXT_BAND = _band()


def _pop_png(p: dict) -> Image.Image:
    text = clean(p.get("text", ""))
    if p.get("style") == "label":
        f = font(int(p.get("size", 54)))
        w_ = int(f.getlength(text)) + 60
        im = Image.new("RGBA", (w_, int(f.size * 1.7)))
        d = ImageDraw.Draw(im)
        d.text((30, 8), text, font=f, fill="white", stroke_width=6, stroke_fill="#222")
        return im
    f = font(int(p.get("size", 118)))
    col = {"yellow": (255, 214, 0), "red": (235, 59, 59), "white": (255, 255, 255),
           "green": (46, 204, 113), "blue": (52, 152, 219)}.get(p.get("col", "yellow"), (255, 214, 0))
    w_ = int(f.getlength(text)) + 80
    im = Image.new("RGBA", (w_, int(f.size * 1.9)))
    d = ImageDraw.Draw(im)
    d.text((44, 18), text, font=f, fill=(0, 0, 0, 255), stroke_width=16, stroke_fill=(0, 0, 0, 255))
    d.text((36, 10), text, font=f, fill=col + (255,), stroke_width=9, stroke_fill=(25, 15, 10, 255))
    return im


def _tag_png(text: str) -> Image.Image:
    f = font(40)
    w_ = int(f.getlength(text)) + 70
    im = Image.new("RGBA", (w_, 74))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w_ - 1, 73], 36, fill=(255, 214, 0, 240))
    d.text((35, 10), text, font=f, fill="#1d1411")
    return im


def _end_card_png(text: str) -> Image.Image:
    body = _text_png(text, 64, (255, 255, 255))
    f = font(72)
    head = "കമന്റ് ചെയ്യൂ 👇".replace("👇", "").strip()
    im = Image.new("RGBA", (W, body.height + 170))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([110, 0, W - 110, 120], 60, fill=(255, 214, 0, 255))
    d.text(((W - f.getlength(head)) / 2, 12), head, font=f, fill="#1d1411")
    im.alpha_composite(body, (0, 150))
    return im


class Scene:
    def __init__(self, spec: dict, cast: dict, line: str, env: np.ndarray, dur: float, speaker: str | None,
                 hook: str | None, end_card: str | None = None, talk_end: float = 0.0):
        self.spec, self.cast, self.env, self.dur = spec, cast, env, dur
        self.talk_end = talk_end
        self.end_card = _end_card_png(end_card) if end_card else None
        self.pops = [(p, _pop_png(p)) for p in spec.get("pop", [])]
        self.tag = _tag_png(spec["tag"]) if spec.get("tag") else None
        self.speaker = speaker
        self.bg = background(spec.get("bg", "living_room"), spec.get("time", "day")).copy()
        self.props = []
        for p in spec.get("props", []):
            im = draw_prop(p.get("kind", "box"), float(p.get("s", 1.0)), p.get("label", ""))
            self.props.append((p, im))
        self.text = _text_png(line) if line else None
        self.hook = _text_png(hook, 84, (255, 221, 0)) if hook else None
        rnd = random.Random(hash(line) & 0xffff)
        self.blinks = {c.get("who"): [rnd.uniform(0.4, 3.0) + k * rnd.uniform(2.2, 3.6) for k in range(8)]
                       for c in spec.get("chars", [])}

    def frame(self, t: float) -> Image.Image:
        sp = self.spec
        im = self.bg.copy()
        d = ImageDraw.Draw(im)
        fx = sp.get("fx", [])
        # props behind characters (y < 0.62) first
        def put_prop(p, pim, tt):
            x = float(p.get("x", 0.5)) * W - pim.width / 2
            y = float(p.get("y", 0.7)) * H - pim.height / 2
            if p.get("anim") == "float":
                y += math.sin(tt * 3) * 12
            if p.get("anim") == "shake":
                x += math.sin(tt * 40) * 6
            if p.get("kind") == "fan":
                pim = draw_prop("fan", float(p.get("s", 1.0)), "", tt)
            im.alpha_composite(pim, (int(x), int(y)))
        for p, pim in self.props:
            if not p.get("front") and not p.get("hold"):
                put_prop(p, pim, t)
        # characters
        chars = sorted(sp.get("chars", []), key=lambda c: float(c.get("scale", 1.0)))
        self.char_pos = {}
        for c in chars:
            who = c.get("who", "")
            info = self.cast.get(who, {"type": "man", "shirt": "#3b6ea5", "lower": "mundu"})
            kind = info.get("type", "man")
            x0 = float(c.get("x", 0.5))
            x1 = float(c.get("to_x", x0))
            k = ease(t / max(0.1, self.dur * float(c.get("move_frac", 0.8))))
            x = (x0 + (x1 - x0) * k) * W
            y = GROUND + float(c.get("dy", 0)) * H
            anim = c.get("anim", "idle")
            walking = abs(x1 - x0) > 0.01 and k < 1
            if walking or anim in ("bounce", "jump", "tiptoe"):
                amp = {"jump": 60, "tiptoe": 10}.get(anim, 18)
                spd = {"jump": 5, "tiptoe": 14}.get(anim, 11)
                y -= abs(math.sin(t * spd)) * amp
            else:
                y -= math.sin(t * 2.2 + x0 * 7) * 4          # breathing
            if anim == "tremble":
                x += math.sin(t * 50) * 5
            if anim == "shake":
                x += math.sin(t * 14) * 10
            talk = c.get("talk", who == self.speaker)
            mouth = _talk_level(self.env, t - PAD_BEFORE) if talk else 0
            blink = any(0 <= t - b < 0.12 for b in self.blinks.get(who, []))
            look = 1 if c.get("flip") else -1 if c.get("look_left") else 0
            if c.get("look") in ("left", "right"):
                look = -1 if c["look"] == "left" else 1
            pose = c.get("pose", "stand")
            if anim == "wave" and int(t * 4) % 2:
                pose = "wave"
            if c.get("pose2") and int(t * 2.2) % 2:
                pose = c["pose2"]
            elif talk and mouth and pose == "stand" and int(t * 1.6) % 3 == 1:
                pose = "shrug"   # little talking gesture
            spr = sprite(kind, info.get("shirt", "#3b6ea5"), info.get("lower", "mundu"), pose,
                         c.get("face", "neutral"), not blink, mouth, look, float(c.get("scale", 1.0)),
                         c.get("hair", info.get("hair", "")))
            if c.get("flip"):
                spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
            if anim == "nod" or (talk and mouth):
                spr = spr.rotate(math.sin(t * (6 if anim == "nod" else 9)) * (3 if anim == "nod" else 1.6),
                                 resample=Image.BICUBIC, center=(spr.width / 2, spr.height))
            if anim == "squash" and t < 0.5:
                k2 = 1 + 0.18 * math.sin(t * 2 * math.pi * 2) * (1 - t / 0.5)
                spr = spr.resize((int(spr.width * k2), max(1, int(spr.height / k2))), Image.BILINEAR)
            if anim == "sit":
                y += 0.06 * H
            im.alpha_composite(spr, (int(x - spr.width / 2), int(y - spr.height)))
            self.char_pos[who] = (x, y, BODY.get(kind, BODY["man"])[0] * float(c.get("scale", 1.0)))
            for f in fx:
                if ":" in f:
                    kindfx, target = f.split(":", 1)
                    if target == who:
                        hgt = BODY.get(kind, BODY["man"])[0] * float(c.get("scale", 1.0))
                        fx_mark(d, x, y - hgt, kindfx, t)
        for p, pim in self.props:
            if p.get("front") and not p.get("hold"):
                put_prop(p, pim, t)
        for p, pim in self.props:
            who = p.get("hold")
            if who and who in self.char_pos:
                cx_, cy_, hgt_ = self.char_pos[who]
                q = dict(p, x=cx_ / W + float(p.get("dx", 0)), y=(cy_ - hgt_ * float(p.get("at", 0.42))) / H)
                put_prop(q, pim, t)
        for f in fx:
            if f in ("sparkle", "hearts", "question", "exclaim", "lines") and ":" not in f:
                fx_mark(d, W / 2, H * 0.45, f, t)
        if "flood" in fx:
            lvl = int(GROUND - 40 - 120 * ease(t / 1.2))
            wave_ = Image.new("RGBA", (W, H))
            wd = ImageDraw.Draw(wave_)
            wd.rectangle([0, lvl, W, H], fill=(80, 160, 230, 150))
            for i in range(0, W, 120):
                yy = lvl + math.sin(t * 4 + i) * 8
                wd.arc([i, yy - 15, i + 120, yy + 15], 0, 180, fill=(220, 240, 255, 200), width=5)
            im = Image.alpha_composite(im, wave_)
        if "lights_off" in fx:
            a = int(170 * ease((t - 0.4) / 0.5))
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (5, 8, 25, a)))
        if "flash" in fx and t < 0.35:
            im = Image.alpha_composite(im, Image.new("RGBA", (W, H), (255, 255, 255, int(220 * (1 - t / 0.35)))))
        # camera
        cam = sp.get("cam", "zoom_in")
        z = 1.0
        if cam == "zoom_in":
            z = 1.0 + 0.07 * ease(t / self.dur)
        elif cam == "zoom_out":
            z = 1.07 - 0.07 * ease(t / self.dur)
        elif cam == "punch":
            z = 1.0 + 0.12 * ease(min(1, t / 0.35))
        ox = oy = 0
        if cam == "shake" or "shake" in fx:
            ox, oy = math.sin(t * 37) * 10, math.cos(t * 29) * 8
        if z != 1.0 or ox or oy:
            fy = float(sp.get("focus_y", 0.62))
            fxp = float(sp.get("focus_x", 0.5))
            nw, nh = int(W * z), int(H * z)
            big = im.resize((nw, nh), Image.BILINEAR)
            left = int((nw - W) * fxp + ox)
            top = int((nh - H) * fy + oy)
            left = max(0, min(nw - W, left)); top = max(0, min(nh - H, top))
            im = big.crop((left, top, left + W, top + H))
        # comic pop words (ടക്ക്!!, ഹ ഹ!, ?!) and name labels
        for p, pim in self.pops:
            at = float(p.get("at", 0.15))
            if t < at:
                continue
            k = t - at
            sc_ = 1.0 if p.get("style") == "label" else (0.3 + 1.0 * ease(k / 0.12) - 0.18 * ease((k - 0.12) / 0.12))
            sc_ = max(0.05, sc_)
            q = pim.resize((max(1, int(pim.width * sc_)), max(1, int(pim.height * sc_))), Image.BILINEAR)
            if p.get("style") != "label":
                q = q.rotate(math.sin(k * 7) * 4 + float(p.get("tilt", -6)), resample=Image.BICUBIC, expand=True)
            px = float(p.get("x", 0.5)) * W - q.width / 2
            py = float(p.get("y", 0.42)) * H - q.height / 2
            px = max(8, min(W - q.width - 8, px)) if q.width < W - 16 else (W - q.width) / 2
            im.alpha_composite(q, (int(px), int(py)))
        # text band (keeps the Malayalam readable on busy walls)
        im.alpha_composite(TEXT_BAND, (0, 0))
        if self.tag is not None:
            im.alpha_composite(self.tag, ((W - self.tag.width) // 2, 64))
        # text
        if self.hook is not None and t < 3.2:
            a = 1.0 - ease((t - 2.8) / 0.4)
            h = self.hook.copy()
            if a < 1:
                h.putalpha(h.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(h, (0, 150))
            if self.text is not None and t >= 0:
                pass
        elif self.text is not None:
            a = ease(t / 0.25)
            tx = self.text.copy()
            if a < 1:
                tx.putalpha(tx.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(tx, (0, 170))
        if self.end_card is not None and t > self.talk_end + 0.3:
            a = ease((t - self.talk_end - 0.3) / 0.35)
            ec = self.end_card.copy()
            ec.putalpha(ec.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(120 * a))))
            im.alpha_composite(ec, (0, int(H * 0.36)))
        return im


# ----------------------------------------------------------------------------- audio
def _sfx_whoosh(n: int) -> np.ndarray:
    rng = np.random.default_rng(1)
    x = rng.standard_normal(n)
    k = 60
    x = np.convolve(x, np.ones(k) / k, "same")
    env = np.sin(np.linspace(0, np.pi, n)) ** 2
    return x * env * 0.5


def _sfx_ding(n: int, f0: float = 1320) -> np.ndarray:
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t)) * np.exp(-t * 6) * 0.25


def _t(sec: float) -> np.ndarray:
    return np.arange(int(sec * SR)) / SR


def sfx_sound(name: str) -> np.ndarray:
    """Small synthesized comic sounds (original, no samples)."""
    rng = np.random.default_rng(abs(hash(name)) % 1000)
    if name == "boing":
        t = _t(0.6); f = 180 + 120 * np.exp(-t * 6) * np.sin(2 * np.pi * 14 * t)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4) * 0.6
    if name in ("slide_up", "slide_down"):
        t = _t(0.55); f = np.linspace(400, 1400, len(t)) if name == "slide_up" else np.linspace(1400, 350, len(t))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) * 0.45
    if name == "pop":
        t = _t(0.12); f = np.linspace(900, 300, len(t))
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * 0.8
    if name == "crash":
        t = _t(1.0); n = rng.standard_normal(len(t))
        tones = sum(np.sin(2 * np.pi * f0 * t) for f0 in (2350, 3120, 4410, 5230)) * 0.15
        return (n * 0.6 + tones) * np.exp(-t * 5) * 0.7
    if name == "rimshot":   # ba-dum-tss
        out = np.zeros(int(1.2 * SR))
        for st, f0 in ((0.0, 140), (0.18, 110)):
            t = _t(0.25); drum = np.sin(2 * np.pi * f0 * t) * np.exp(-t * 18)
            j = int(st * SR); out[j:j + len(t)] += drum
        t = _t(0.8); cym = rng.standard_normal(len(t)) * np.exp(-t * 4) * 0.35
        j = int(0.38 * SR); out[j:j + len(t)] += cym
        return out * 0.8
    if name == "scratch":
        t = _t(0.45); n = rng.standard_normal(len(t))
        n = np.convolve(n, np.ones(8) / 8, "same")
        return n * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) * np.sin(np.pi * t / t[-1]) * 0.9
    if name == "drumroll":
        t = _t(1.4); n = rng.standard_normal(len(t))
        return n * (0.55 + 0.45 * np.sin(2 * np.pi * 22 * t)) * np.minimum(1, t * 2) * 0.35
    if name == "tick":
        out = np.zeros(int(1.0 * SR))
        for k in range(4):
            t = _t(0.03); j = int(k * 0.25 * SR); out[j:j + len(t)] += np.sin(2 * np.pi * 2500 * t) * 0.5
        return out
    if name == "ring":
        t = _t(1.2); r = np.sin(2 * np.pi * 1100 * t) + np.sin(2 * np.pi * 1350 * t)
        return r * (np.sin(2 * np.pi * 20 * t) > 0) * (t % 0.6 < 0.4) * 0.25
    if name == "splash":
        t = _t(0.8); n = rng.standard_normal(len(t))
        n = np.convolve(n, np.ones(20) / 20, "same")
        return n * np.exp(-t * 4) * 1.4
    if name == "zip":
        t = _t(0.25); f = np.linspace(300, 2000, len(t))
        return np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 6) * 0.2
    if name == "tada":
        out = np.zeros(int(1.2 * SR))
        for st, f0 in ((0, 523), (0.12, 659), (0.24, 784), (0.36, 1047)):
            t = _t(0.7); j = int(st * SR)
            out[j:j + len(t)] += (np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(4 * np.pi * f0 * t)) * np.exp(-t * 4) * 0.3
        return out
    if name == "sad_trombone":
        out = np.zeros(int(2.6 * SR))
        for k, f0 in enumerate((392, 370, 349, 330)):
            t = _t(0.6 if k < 3 else 1.0); j = int(k * 0.45 * SR)
            f = f0 * (1 + 0.01 * np.sin(2 * np.pi * 6 * t)) if k == 3 else np.full(len(t), f0)
            out[j:j + len(t)] += np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.12 * np.minimum(1, t * 20) * np.exp(-t * 1.5)
        return np.convolve(out, np.ones(6) / 6, "same")
    return _sfx_ding(int(0.8 * SR), 1568)


def _music_bed(total: float, seed: int) -> np.ndarray:
    """Light, original plucky loop (no copyrighted music): I-vi-IV-V in C, soft."""
    N = int(total * SR)
    out = np.zeros(N)
    bpm = 104
    beat = 60 / bpm
    chords = [[261.6, 329.6, 392.0], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7]]
    rng = random.Random(seed)
    t = 0.0
    i = 0
    while t < total:
        ch = chords[(i // 4) % 4]
        f = ch[[0, 1, 2, 1][i % 4]] * (2 if rng.random() < 0.25 else 1)
        n = int(beat * 0.9 * SR)
        tt = np.arange(n) / SR
        note = (np.sin(2 * np.pi * f * tt) * 0.6 + np.sin(2 * np.pi * f * 2 * tt) * 0.2) * np.exp(-tt * 5)
        j = int(t * SR)
        m = min(n, N - j)
        if m > 0:
            out[j:j + m] += note[:m]
        if i % 2 == 0:   # soft bass
            fb = ch[0] / 2
            nb = int(beat * 1.8 * SR)
            tb = np.arange(nb) / SR
            bass = np.sin(2 * np.pi * fb * tb) * np.exp(-tb * 2.5) * 0.5
            mb = min(nb, N - j)
            if mb > 0:
                out[j:j + mb] += bass[:mb]
        t += beat
        i += 1
    return out / (np.abs(out).max() + 1e-9)


# ----------------------------------------------------------------------------- main
def render(job: Job, out: Path | None = None, preview_every: int = 0) -> Path:
    sc_list = job.script["scenes"]
    cast = job.story.get("cast", {})
    hook = job.script.get("hook_text", "")
    scenes, starts, t = [], [], 0.0
    voice_arrays = []
    for i, sc in enumerate(sc_list):
        v = job.voice.get(sc["id"], {})
        p = job.dir / v["file"] if v.get("file") else None
        tempo = float(job.script.get("tempo", TEMPO))
        if p and p.exists() and abs(tempo - 1) > 0.01:
            fast = job.path("tmp", f"fast_{sc['id']}.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-filter:a", f"atempo={tempo}", str(fast)], check=True)
            p = fast
        a = _wav(p) if p and p.exists() else np.zeros(int(SR * 2.5))
        voice_arrays.append(a)
        spec = sc.get("cartoon", {})
        dur = len(a) / SR + PAD_BEFORE + float(spec.get("hold", PAD_AFTER))
        if i == 0:
            dur = max(dur, 3.4)
        last = i == len(sc_list) - 1
        q = job.script.get("question_ml", "") if last else ""
        talk_end = len(a) / SR + PAD_BEFORE + 0.6
        if q:
            dur = talk_end + 3.2
        scenes.append(Scene(spec, cast, sc.get("line_ml", ""), _env(a), dur, spec.get("speaker"),
                            hook if i == 0 else None, q or None, talk_end))
        starts.append(t)
        t += dur
    total = t
    # audio
    N = int(total * SR) + SR
    vo = np.zeros(N)
    sfx = np.zeros(N)
    for i, a in enumerate(voice_arrays):
        j = int((starts[i] + PAD_BEFORE) * SR)
        vo[j:j + len(a)] += a[:max(0, N - j)]
        if i > 0:
            w = _sfx_whoosh(int(0.35 * SR)); k = int((starts[i] - 0.15) * SR)
            sfx[k:k + len(w)] += w[:max(0, N - k)] * 0.35
        sp_ = scenes[i].spec
        fx = sp_.get("fx", [])
        sounds = list(sp_.get("sounds", []))
        for p in sp_.get("pop", []):
            if p.get("style") != "label":
                sounds.append(f"{p.get('sound', 'pop')}@{p.get('at', 0.15)}")
        if not sounds and any(f.startswith(("exclaim", "lines", "flash")) for f in fx):
            sounds.append("ding@0.1")
        for snd in sounds:
            name, _, at = snd.partition("@")
            at = scenes[i].dur - 1.2 if at == "end" else float(at or 0)
            a2 = sfx_sound(name); k = int((starts[i] + at) * SR)
            if 0 <= k < N:
                sfx[k:k + len(a2)] += a2[:max(0, N - k)] * float(sp_.get("sfx_gain", 0.55))
    vo = vo / (np.abs(vo).max() + 1e-9) * 0.9
    music = _music_bed(total + 1, hash(job.job_id) & 0xffff)[:N]
    music = np.pad(music, (0, max(0, N - len(music))))
    k = int(0.3 * SR)
    duck = 1 - 0.6 * np.clip(np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(k) / k, "same") * 3, 0, 1)
    T = np.arange(N) / SR
    fade = np.clip(np.minimum(T / 0.05, (total - T) / 0.6), 0, 1)
    mix = (vo + music * 0.10 * duck + sfx) * fade
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.95
    tmp = job.dir / "tmp"; tmp.mkdir(parents=True, exist_ok=True)
    wav = tmp / "cartoon_mix.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
    # video
    out = out or job.path("final.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "1100k", "-bufsize", "2200k", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-t", f"{total:.2f}", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nframes = int(total * FPS)
    XF = 0.25
    prev_last = None
    for fi in range(nframes):
        tt = fi / FPS
        i = max(j for j in range(len(starts)) if starts[j] <= tt + 1e-6)
        im = scenes[i].frame(tt - starts[i])
        if i > 0 and tt - starts[i] < XF and prev_last is not None:
            im = Image.blend(prev_last, im, (tt - starts[i]) / XF)
        if i + 1 < len(starts) and starts[i + 1] - tt <= 1 / FPS + 1e-6:
            prev_last = im
        rgb = im.convert("RGB")
        if preview_every and fi % preview_every == 0:
            rgb.save(tmp / f"preview_{fi:05d}.jpg", quality=80)
        proc.stdin.write(rgb.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed while encoding the cartoon")
    return out
