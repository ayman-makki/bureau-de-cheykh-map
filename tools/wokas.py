#!/usr/bin/env python3
"""Draws Islamic clothing layers for WorkAdventure Wokas into wokas/.

Each file is a 96x128 sheet (3 frames x 4 directions: down, left, right, up) drawn on the
silhouette of WorkAdventure's default body (tools/woka_body_mask.png), so the layers line up
with the built-in bodies and eyes. Upload them in the WorkAdventure admin:
clothes_* as "Clothes", hat_* as "Hats", beard_* as "Accessories".

The PRESETS are also written whole into wokas/complets/ (body + eyes + layers in one sheet),
to upload as "Woka": a ready-made character picked on the first screen. The bodies and eyes
in tools/woka_base/ are WorkAdventure's own default ones.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "wokas"
COMPLETE = OUT / "complets"
BASE = Path(__file__).parent / "woka_base"
MASK = np.array(Image.open(Path(__file__).parent / "woka_body_mask.png")) > 0

DOWN, LEFT, RIGHT, UP = range(4)


def frames():
    for r in range(4):
        for c in range(3):
            bob = 1 if c == 1 else 0           # the middle frame is drawn one pixel higher
            yield r, c, bob, MASK[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32]


def shade(rgb, k):
    return tuple(int(max(0, min(255, v * k))) for v in rgb) + (255,)


def paint(region: np.ndarray, base, *, pattern=None) -> np.ndarray:
    """Colour a region with a light left side, dark right side and a dark outline."""
    out = np.zeros((32, 32, 4), np.uint8)
    edge = region & ~ndimage.binary_erosion(region)
    ys, xs = np.nonzero(region)
    if len(xs) == 0:
        return out
    cx = (xs.min() + xs.max()) / 2
    for y, x in zip(ys, xs):
        k = 1.06 if x < cx - 2 else 0.9 if x > cx + 2 else 1.0
        c = pattern(x, y, base) if pattern else base
        out[y, x] = shade(c, k)
    for y, x in zip(*np.nonzero(edge)):
        out[y, x] = shade(base, 0.55)
    return out


def sheet(draw) -> Image.Image:
    img = np.zeros((128, 96, 4), np.uint8)
    for r, c, bob, m in frames():
        img[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] = draw(r, c, bob, m)
    return Image.fromarray(img, "RGBA")


# ------------------------------------------------------------------ clothes

def robe_region(m, bob, hem=30):
    """Torso and legs merged into one long garment down to the ankles."""
    region = m.copy()
    region[: 19 - bob] = False
    for y in range(28 - bob, 32):
        xs = np.nonzero(m[y])[0]
        if len(xs):
            region[y, xs.min():xs.max() + 1] = y <= hem - bob
    return region


def robe(base, *, stripes=False, hood=False, placket=True):
    def draw(r, c, bob, m):
        region = robe_region(m, bob)
        pattern = None
        if stripes:
            pattern = lambda x, y, b: shade(b, 0.86)[:3] if x % 4 == 0 else b  # noqa: E731
        out = paint(region, base, pattern=pattern)
        neck = 19 - bob
        if r == DOWN and placket:
            for y in range(neck, neck + 5):
                out[y, 16] = shade(base, 0.75)
        if hood and r == UP:      # djellaba hood lying on the back
            for i, y in enumerate(range(neck, neck + 5)):
                for x in range(13 + i // 2, 20 - i // 2):
                    out[y, x] = shade(base, 0.8)
            out[neck + 5, 16] = shade(base, 0.6)
        return out
    return draw


def bisht(thobe=(240, 240, 234), cloak=(28, 26, 30), trim=(214, 168, 64)):
    """White thobe under a black cloak with a gold border (for the Cheykh)."""
    def draw(r, c, bob, m):
        region = robe_region(m, bob)
        out = paint(region, thobe)
        cloak_mask = np.zeros_like(region)
        neck = 19 - bob
        for y in range(32):
            xs = np.nonzero(region[y])[0]
            if not len(xs):
                continue
            lo, hi = xs.min(), xs.max()
            if r == DOWN:
                inner = 5 if y > neck + 2 else 7
                cloak_mask[y, lo:lo + inner] = True
                cloak_mask[y, hi - inner + 1:hi + 1] = True
            elif r == UP:
                cloak_mask[y, lo:hi + 1] = True
            elif r == LEFT:
                cloak_mask[y, (lo + hi) // 2 - 1:hi + 1] = True
            else:
                cloak_mask[y, lo:(lo + hi) // 2 + 2] = True
        cloak_mask &= region
        cl = paint(cloak_mask, cloak)
        out[cloak_mask] = cl[cloak_mask]
        border = cloak_mask & ~ndimage.binary_erosion(cloak_mask, structure=np.ones((1, 3))) & region
        if r != UP:
            out[border & ~(ndimage.binary_erosion(region))] = out[border & ~ndimage.binary_erosion(region)]
            inner_edge = border & ndimage.binary_erosion(region, structure=np.ones((1, 3)))
            out[inner_edge] = shade(trim, 1)
        else:
            out[neck, :][region[neck]] = shade(trim, 1)
        return out
    return draw


# ------------------------------------------------------------------ head wear

def face_opening(r, bob, rx, ry, cy=15):
    yy, xx = np.mgrid[0:32, 0:32]
    cx = {DOWN: 16, LEFT: 11, RIGHT: 21, UP: None}[r]
    if cx is None:
        return np.zeros((32, 32), bool)
    return ((xx - cx) / rx) ** 2 + ((yy - (cy - bob)) / ry) ** 2 <= 1


def hijab(base):
    def draw(r, c, bob, m):
        head = m.copy()
        head[22 - bob:] = False
        region = ndimage.binary_dilation(head, iterations=1)
        region[: 3 - bob] = False
        region[22 - bob:] = False
        region &= ~face_opening(r, bob, 5.6 if r == DOWN else 4.2, 4.6)
        out = paint(region, base)
        # a fold line across the chest
        y = 20 - bob
        xs = np.nonzero(region[y])[0]
        for x in xs[1:-1]:
            out[y, x] = shade(base, 0.82)
        return out
    return draw


def kufi(base=(244, 244, 238)):
    def draw(r, c, bob, m):
        region = m.copy()
        region[:4 - bob] = False
        region[10 - bob:] = False
        out = paint(region, base, pattern=lambda x, y, b: shade(b, 0.88)[:3] if (x + y) % 3 == 0 else b)
        xs = np.nonzero(region[9 - bob])[0]
        for x in xs:
            out[9 - bob, x] = shade(base, 0.7)
        return out
    return draw


def imama(base=(246, 246, 240), tail=True):
    def draw(r, c, bob, m):
        head = m.copy()
        head[: 4 - bob] = False
        head[11 - bob:] = False
        region = ndimage.binary_dilation(head, iterations=1)
        region[: 2 - bob] = False
        region[11 - bob:] = False
        if r != DOWN:
            region[11 - bob:13 - bob] |= head[10 - bob]
        out = paint(region, base, pattern=lambda x, y, b: shade(b, 0.84)[:3] if (x - 2 * y) % 5 == 0 else b)
        if tail:                     # the 'adhaba hanging behind
            tx = {UP: 16, LEFT: 20, RIGHT: 12}.get(r)
            if tx is not None:
                for y in range(11 - bob, 20 - bob):
                    for x in (tx, tx + 1):
                        out[y, x] = shade(base, 0.9 if x == tx else 0.7)
        return out
    return draw


def fez(base=(176, 32, 40)):
    def draw(r, c, bob, m):
        out = np.zeros((32, 32, 4), np.uint8)
        x0, x1 = (12, 20) if r in (DOWN, UP) else (11, 19) if r == LEFT else (13, 21)
        region = np.zeros((32, 32), bool)
        for y in range(1 - bob if bob == 0 else 0, 8 - bob):
            narrow = 1 if y < 3 - bob else 0
            region[y, x0 + narrow:x1 + 1 - narrow] = True
        out[:] = paint(region, base)
        tx = x1 + 1 if r != LEFT else x0 - 1
        for y in range(2 - bob, 8 - bob):
            out[y, tx] = (20, 18, 18, 255)
        return out
    return draw


def shemagh(base=(240, 238, 232), check=(178, 34, 40), agal=(22, 20, 22)):
    def draw(r, c, bob, m):
        head = m.copy()
        head[22 - bob:] = False
        region = ndimage.binary_dilation(head, iterations=1)
        region[: 3 - bob] = False
        region[23 - bob:] = False
        region &= ~face_opening(r, bob, 6.4 if r == DOWN else 4.6, 5.2, cy=15)
        out = paint(region, base, pattern=lambda x, y, b: check if x % 3 == 0 or y % 3 == 0 else b)
        for y in (6 - bob, 7 - bob):
            xs = np.nonzero(region[y])[0]
            for x in xs:
                out[y, x] = (*agal, 255)
        return out
    return draw


def beard(base):
    def draw(r, c, bob, m):
        yy, xx = np.mgrid[0:32, 0:32]
        if r == UP:
            return np.zeros((32, 32, 4), np.uint8)
        cx, rx, cy = {DOWN: (16, 6.5, 15), LEFT: (11, 3.2, 17), RIGHT: (21, 3.2, 17)}[r]
        cy -= bob
        region = (((xx - cx) / rx) ** 2 + ((yy - cy) / 5.2) ** 2 <= 1) & (yy >= cy) & m
        region |= ((((xx - cx) / rx) ** 2 + ((yy - cy - 2) / 3.5) ** 2) <= 1) & (yy >= cy + 2)
        if r == DOWN:                 # leave the mouth visible
            region[cy + 1, 15:18] = False
        return paint(region, base)
    return draw


LAYERS = {
    # clothes
    "clothes_thobe_blanc": robe((242, 242, 236)),
    "clothes_thobe_beige": robe((214, 196, 160)),
    "clothes_thobe_gris": robe((150, 152, 156)),
    "clothes_bisht_noir_or": bisht(),
    "clothes_bisht_brun_or": bisht(cloak=(92, 58, 36)),
    "clothes_djellaba_beige": robe((206, 178, 130), stripes=True, hood=True, placket=False),
    "clothes_djellaba_brune": robe((112, 76, 50), stripes=True, hood=True, placket=False),
    "clothes_djellaba_blanche": robe((236, 232, 220), stripes=True, hood=True, placket=False),
    "clothes_abaya_noire": robe((32, 32, 38), placket=False),
    "clothes_abaya_marine": robe((30, 44, 84), placket=False),
    "clothes_abaya_verte": robe((28, 84, 56), placket=False),
    "clothes_abaya_bordeaux": robe((96, 28, 40), placket=False),
    # hats
    "hat_kufi_blanc": kufi(),
    "hat_kufi_noir": kufi((40, 40, 44)),
    "hat_imama_blanche": imama(),
    "hat_imama_verte": imama((40, 110, 70)),
    "hat_tarbouche_rouge": fez(),
    "hat_shemagh_rouge": shemagh(),
    "hat_shemagh_blanc": shemagh(check=(236, 234, 228)),
    "hat_hijab_noir": hijab((34, 34, 40)),
    "hat_hijab_marine": hijab((34, 48, 92)),
    "hat_hijab_beige": hijab((210, 188, 150)),
    "hat_hijab_vert": hijab((40, 104, 72)),
    "hat_hijab_bordeaux": hijab((110, 34, 48)),
    "hat_hijab_blanc": hijab((240, 238, 232)),
    # accessories
    "beard_noire": beard((40, 28, 22)),
    "beard_brune": beard((96, 62, 36)),
    "beard_blanche": beard((226, 226, 222)),
}

# Ready-made characters (body tone, layers): shown in the preview and written to wokas/complets/.
PRESETS = {
    "Le Cheykh": (4, ["clothes_bisht_noir_or", "beard_blanche", "hat_imama_blanche"]),
    "Talib": (7, ["clothes_thobe_blanc", "beard_noire", "hat_kufi_blanc"]),
    "Marocain": (9, ["clothes_djellaba_beige", "beard_brune", "hat_tarbouche_rouge"]),
    "Khaliji": (2, ["clothes_thobe_blanc", "beard_noire", "hat_shemagh_rouge"]),
    "Sœur (noir)": (8, ["clothes_abaya_noire", "hat_hijab_noir"]),
    "Sœur (marine)": (5, ["clothes_abaya_marine", "hat_hijab_beige"]),
    "Sœur (verte)": (3, ["clothes_abaya_verte", "hat_hijab_blanc"]),
    "Imam": (10, ["clothes_djellaba_blanche", "beard_noire", "hat_imama_verte"]),
}


def character(tone: int, layers: list[str]) -> Image.Image:
    """Full 96x128 Woka: WA body, WA eyes, then clothes, hat and beard (WorkAdventure's layer order)."""
    full = Image.new("RGBA", (96, 128))
    stack = [BASE / f"character_color{tone}.png", BASE / "character_eyes1.png"]
    stack += [OUT / f"{n}.png" for n in sorted(layers, key=lambda n: ("beard" in n, "hat" in n))]
    for path in stack:
        full.alpha_composite(Image.open(path).convert("RGBA"))
    return full


def slug(name: str) -> str:
    plain = name.lower().replace("œ", "oe").replace("(", "").replace(")", "")
    return "woka_" + "_".join(plain.split())


def preview():
    """Contact sheet: every preset walking down, left, right and up."""
    cell, scale = 32, 4
    cols = 4
    img = Image.new("RGBA", (len(PRESETS) * (cols * cell + 8) * scale, (cell + 10) * scale), (236, 228, 208, 255))
    d = ImageDraw.Draw(img)
    label = ImageFont.truetype(str(Path(__file__).parent / "fonts" / "DejaVuSansCondensed-Bold.ttf"), 22)
    for i, (name, (tone, layers)) in enumerate(PRESETS.items()):
        full = character(tone, layers)
        tile = Image.new("RGBA", (cols * cell, cell))
        for row in range(4):
            tile.alpha_composite(full.crop((32, row * 32, 64, row * 32 + 32)), (row * cell, 0))
        x0 = i * (cols * cell + 8) * scale
        img.alpha_composite(tile.resize((cols * cell * scale, cell * scale), Image.NEAREST), (x0 + 4 * scale, 0))
        d.text((x0 + 6 * scale, cell * scale + 2), name, fill=(40, 30, 20, 255), font=label)
    return img


def main():
    OUT.mkdir(exist_ok=True)
    for name, draw in LAYERS.items():
        sheet(draw).save(OUT / f"{name}.png")
    COMPLETE.mkdir(exist_ok=True)
    for name, (tone, layers) in PRESETS.items():
        character(tone, layers).save(COMPLETE / f"{slug(name)}.png")
    preview().save(OUT / "preview.png")
    print(f"{len(LAYERS)} layers written to {OUT}, {len(PRESETS)} complete Wokas to {COMPLETE}")


if __name__ == "__main__":
    main()
