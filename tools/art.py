"""Tile art for the map: procedural floors and walls, generated sprites, signs.

Everything is drawn on a 32 px grid. Sprites come from art/raw/*.png (pixel art on a
flat magenta or white background); they are keyed, cropped and scaled into blocks of
whole tiles here.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageOps

T = 32
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "art" / "raw"
FONTS = Path(__file__).resolve().parent / "fonts"

# Palette
OUT = (43, 32, 28, 255)
CREAM = (241, 231, 211, 255)
PLASTER = (236, 223, 196, 255)
PLASTER_D = (214, 194, 160, 255)
PLASTER_DD = (186, 160, 120, 255)
BLUE = (30, 78, 150, 255)
BLUE_L = (74, 128, 190, 255)
TEAL = (28, 124, 118, 255)
GREEN = (40, 120, 72, 255)
GREEN_D = (24, 82, 50, 255)
TERRA = (176, 88, 60, 255)
TERRA_D = (138, 64, 44, 255)
TERRA_L = (200, 116, 82, 255)
GOLD = (214, 168, 64, 255)
GOLD_D = (150, 112, 40, 255)
WOOD = (150, 96, 58, 255)
WOOD_D = (98, 60, 38, 255)
WOOD_L = (184, 128, 80, 255)
RED = (140, 32, 38, 255)
RED_D = (104, 22, 30, 255)
CAP = (96, 66, 50, 255)
CAP_L = (128, 92, 70, 255)
CAP_D = (62, 42, 32, 255)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size, layout_engine=ImageFont.Layout.RAQM)


def new(w: int = 1, h: int = 1, color=(0, 0, 0, 0)) -> Image.Image:
    return Image.new("RGBA", (w * T, h * T), color)


def jitter(img: Image.Image, amount: int, seed: int) -> Image.Image:
    """Small per-pixel brightness noise so flat areas do not look plastic."""
    rng = np.random.default_rng(seed)
    a = np.array(img).astype(np.int16)
    n = rng.integers(-amount, amount + 1, size=a.shape[:2])
    for c in range(3):
        a[..., c] = np.clip(a[..., c] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- floors

def star_points(cx, cy, r_out, r_in, n=8, rot=0.0):
    pts = []
    for k in range(n * 2):
        r = r_out if k % 2 == 0 else r_in
        a = rot + math.pi * k / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def zellige(star=BLUE, inner=GOLD, corner=GREEN, base=CREAM, seed=1) -> Image.Image:
    img = new(color=base)
    d = ImageDraw.Draw(img)
    for cx in (0, 32):
        for cy in (0, 32):
            d.polygon([(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)], fill=corner)
            d.polygon([(cx, cy - 4), (cx + 4, cy), (cx, cy + 4), (cx - 4, cy)], fill=base)
    d.polygon(star_points(16, 16, 12, 7.5, rot=math.pi / 8), fill=star)
    d.polygon(star_points(16, 16, 6.5, 4.5, rot=math.pi / 8), fill=inner)
    d.ellipse((14, 14, 18, 18), fill=base)
    # grout
    for x in (0, 31):
        d.line((x, 0, x, 31), fill=(220, 206, 180, 255))
    for y in (0, 31):
        d.line((0, y, 31, y), fill=(220, 206, 180, 255))
    return jitter(img, 4, seed)


def bejmat(seed=2) -> Image.Image:
    img = new(color=(120, 70, 50, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for row in range(8):
        y = row * 4
        off = 0 if row % 2 == 0 else 6
        for x in range(-12, 32, 12):
            c = rng.choice([TERRA, TERRA_L, (186, 98, 66, 255), (166, 80, 56, 255)])
            d.rectangle((x + off, y, x + off + 10, y + 2), fill=c)
    return jitter(img, 5, seed)


def wood_floor(base=WOOD, seed=3) -> Image.Image:
    img = new(color=base)
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for row in range(4):
        y = row * 8
        shade = rng.choice([0, 8, -8, 14, -14])
        c = tuple(max(0, min(255, v + shade)) for v in base[:3]) + (255,)
        d.rectangle((0, y, 31, y + 7), fill=c)
        d.line((0, y + 7, 31, y + 7), fill=WOOD_D)
        joint = (row * 13 + 5) % 32
        d.line((joint, y, joint, y + 6), fill=WOOD_D)
        for _ in range(3):
            gx = rng.randrange(0, 30)
            d.line((gx, y + 2 + rng.randrange(0, 4), gx + rng.randrange(3, 8), y + 2 + rng.randrange(0, 4)),
                   fill=tuple(v - 18 for v in c[:3]) + (255,))
    return jitter(img, 3, seed)


def marble(seed=4) -> Image.Image:
    img = new(color=(238, 234, 224, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for _ in range(2):
        x, y = rng.randrange(0, 32), 0
        while y < 32:
            nx, ny = x + rng.randrange(-3, 4), y + rng.randrange(3, 7)
            d.line((x, y, nx, ny), fill=(200, 200, 190, 255))
            x, y = nx, ny
    for cx in (0, 32):
        for cy in (0, 32):
            d.polygon([(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], fill=GREEN_D)
    d.line((0, 0, 31, 0), fill=(214, 208, 194, 255))
    d.line((0, 0, 0, 31), fill=(214, 208, 194, 255))
    return jitter(img, 3, seed)


def tiles_blue(seed=5) -> Image.Image:
    img = new(color=(250, 250, 245, 255))
    d = ImageDraw.Draw(img)
    for i in range(4):
        for j in range(4):
            x, y = i * 8, j * 8
            if (i + j) % 2 == 0:
                d.rectangle((x, y, x + 7, y + 7), fill=BLUE_L)
                d.polygon([(x + 4, y + 1), (x + 7, y + 4), (x + 4, y + 7), (x + 1, y + 4)], fill=(250, 250, 245, 255))
            d.rectangle((x, y, x + 7, y + 7), outline=(205, 210, 215, 255))
    return jitter(img, 3, seed)


def grass(seed=6, flowers=False) -> Image.Image:
    img = new(color=(96, 152, 72, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for _ in range(40):
        x, y = rng.randrange(0, 32), rng.randrange(0, 32)
        c = rng.choice([(78, 132, 60, 255), (116, 170, 84, 255), (88, 142, 66, 255)])
        d.line((x, y, x, y - rng.randrange(1, 3)), fill=c)
    if flowers:
        for _ in range(3):
            x, y = rng.randrange(2, 30), rng.randrange(2, 30)
            c = rng.choice([(240, 230, 120, 255), (250, 250, 250, 255), (230, 120, 140, 255)])
            d.point([(x, y), (x + 1, y), (x, y + 1), (x - 1, y), (x, y - 1)], fill=c)
            d.point((x, y), fill=(250, 200, 60, 255))
    return img


def sand_path(seed=7) -> Image.Image:
    img = new(color=(222, 196, 152, 255))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for _ in range(14):
        x, y = rng.randrange(0, 31), rng.randrange(0, 31)
        c = rng.choice([(196, 170, 128, 255), (236, 214, 176, 255), (180, 156, 120, 255)])
        d.rectangle((x, y, x + 1, y + 1), fill=c)
    return jitter(img, 4, seed)


def water(frame: int) -> Image.Image:
    img = new(color=(52, 128, 186, 255))
    d = ImageDraw.Draw(img)
    for row in range(0, 32, 8):
        for x in range(32):
            y = row + 3 + round(1.5 * math.sin((x + frame * 4) * math.pi / 8))
            d.point((x, y), fill=(120, 186, 226, 255))
    return img


def carpet_plain(seed=8) -> Image.Image:
    img = new(color=RED)
    d = ImageDraw.Draw(img)
    for i in range(0, 32, 8):
        d.point([(i + 4, 4), (i + 4, 20), (i, 12), (i, 28)], fill=(176, 60, 60, 255))
    return jitter(img, 4, seed)


def saff(top: bool, seed=9) -> Image.Image:
    """Two tiles stacked make one prayer place: arch at the top, field below."""
    img = new(color=(30, 98, 64, 255))
    d = ImageDraw.Draw(img)
    d.line((1, 0, 1, 31), fill=GOLD_D)
    d.line((30, 0, 30, 31), fill=GOLD_D)
    if top:
        d.rectangle((0, 0, 31, 2), fill=GOLD)
        d.polygon([(6, 31), (6, 16), (16, 5), (26, 16), (26, 31)], outline=GOLD)
        d.polygon([(8, 31), (8, 17), (16, 8), (24, 17), (24, 31)], fill=(24, 84, 54, 255))
        d.point((16, 13), fill=GOLD)
        d.point([(15, 14), (17, 14), (16, 15)], fill=GOLD_D)
    else:
        d.line((6, 0, 6, 26), fill=GOLD)
        d.line((26, 0, 26, 26), fill=GOLD)
        d.line((6, 26, 26, 26), fill=GOLD)
        d.rectangle((8, 0, 24, 25), fill=(24, 84, 54, 255))
        d.rectangle((0, 29, 31, 31), fill=GOLD_D)
    return jitter(img, 3, seed)


def stage_floor(seed=10) -> Image.Image:
    return wood_floor(base=(110, 66, 42, 255), seed=seed)


def stage_front() -> Image.Image:
    img = wood_floor(base=(110, 66, 42, 255), seed=11)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 18, 31, 31), fill=(78, 46, 30, 255))
    d.line((0, 18, 31, 18), fill=GOLD_D)
    for x in range(2, 32, 8):
        d.polygon([(x + 2, 22), (x + 4, 24), (x + 2, 26), (x, 24)], fill=GOLD_D)
    return img


def threshold() -> Image.Image:
    img = new(color=(206, 190, 160, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 31, 31), outline=(170, 150, 118, 255))
    return jitter(img, 4, 12)


# ---------------------------------------------------------------- walls

def cap(mask: int) -> Image.Image:
    """Top of a wall. mask bits: 1=N 2=E 4=S 8=W neighbour is also a wall."""
    img = new(color=CAP)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 31, 31), fill=CAP)
    # rows of green glazed tile on top
    for y in range(4, 30, 6):
        for x in range(0, 32, 4):
            d.line((x, y, x + 2, y), fill=CAP_L)
    if not mask & 1:
        d.rectangle((0, 0, 31, 2), fill=CAP_D)
        d.line((0, 3, 31, 3), fill=CAP_L)
    if not mask & 4:
        d.rectangle((0, 29, 31, 31), fill=CAP_D)
    if not mask & 8:
        d.rectangle((0, 0, 2, 31), fill=CAP_D)
        d.line((3, 0, 3, 31), fill=CAP_L)
    if not mask & 2:
        d.rectangle((29, 0, 31, 31), fill=CAP_D)
    return jitter(img, 3, 20 + mask)


def face_upper(seed=30, exterior=False) -> Image.Image:
    base = (226, 196, 150, 255) if exterior else PLASTER
    img = new(color=base)
    d = ImageDraw.Draw(img)
    # carved stucco frieze: small arches
    d.rectangle((0, 0, 31, 7), fill=PLASTER_D)
    for x in range(0, 32, 8):
        d.arc((x, 2, x + 8, 12), 180, 360, fill=PLASTER_DD)
        d.point((x + 4, 4), fill=GOLD_D)
    d.line((0, 8, 31, 8), fill=PLASTER_DD)
    d.line((0, 0, 31, 0), fill=OUT)
    return jitter(img, 3, seed)


def face_lower(seed=31, exterior=False) -> Image.Image:
    base = (226, 196, 150, 255) if exterior else PLASTER
    img = new(color=base)
    d = ImageDraw.Draw(img)
    # zellige dado
    d.rectangle((0, 8, 31, 28), fill=(245, 240, 226, 255))
    for i in range(4):
        x = i * 8
        d.polygon([(x + 4, 9), (x + 8, 13), (x + 4, 17), (x, 13)], fill=TEAL if not exterior else GREEN)
        d.polygon([(x + 4, 19), (x + 8, 23), (x + 4, 27), (x, 23)], fill=BLUE)
        d.point((x + 4, 13), fill=GOLD)
        d.point((x + 4, 23), fill=GOLD)
    d.line((0, 7, 31, 7), fill=GOLD_D)
    d.line((0, 28, 31, 28), fill=GOLD_D)
    d.rectangle((0, 29, 31, 31), fill=(90, 60, 44, 255))
    return jitter(img, 3, seed)


# ---------------------------------------------------------------- sprites

def _key(name: str) -> Image.Image:
    im = Image.open(RAW / f"{name}.png").convert("RGBA")
    a = np.array(im).astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    corner = a[2, 2, :3]
    h, w = r.shape
    if corner[0] > 200 and corner[2] > 200 and corner[1] < 100:
        loose = (r - g > 70) & (b - g > 70)
        strict = (r > 190) & (b > 190) & (g < 90)
    else:  # light background: flood from the border by distance to the corner colour
        dist = np.abs(a[..., :3] - corner).sum(axis=2)
        loose = dist < 60
        strict = np.zeros_like(loose)
    # background = "loose" regions connected to the image border
    labels, _ = ndimage.label(loose)
    border = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    bg = np.isin(labels, border[border > 0]) | strict
    a[..., 3] = np.where(bg, 0, 255)
    out = Image.fromarray(a.astype(np.uint8), "RGBA")
    return out.crop(out.getbbox())


_cache: dict[str, Image.Image] = {}


def sprite(name: str, w: int, h: int, *, stretch=False, valign="bottom", scale=1.0, rotate=0) -> Image.Image:
    """Scale a keyed sprite into a w x h tile block (keeps aspect unless stretch)."""
    if name not in _cache:
        _cache[name] = _key(name)
    src = _cache[name]
    if rotate:
        src = src.rotate(rotate, expand=True)
    bw, bh = w * T, h * T
    if stretch:
        tw, th = bw, bh
    else:
        k = min(bw / src.width, bh / src.height) * scale
        tw, th = max(1, round(src.width * k)), max(1, round(src.height * k))
    small = src.convert("RGBa").resize((tw, th), Image.LANCZOS).convert("RGBA")
    arr = np.array(small)
    arr[..., 3] = np.where(arr[..., 3] >= 110, 255, 0)
    small = Image.fromarray(arr, "RGBA")
    small = ImageEnhance.Contrast(small).enhance(1.05)
    canvas = new(w, h)
    x = (bw - tw) // 2
    y = {"bottom": bh - th, "top": 0, "center": (bh - th) // 2}[valign]
    canvas.alpha_composite(small, (x, y))
    return canvas


def animate(block: Image.Image, frames: int, kind: str) -> list[Image.Image]:
    """Brightness animation of water or lantern glass inside a sprite block."""
    out = []
    base = np.array(block).astype(np.float32)
    r, g, b = base[..., 0], base[..., 1], base[..., 2]
    if kind == "water":
        sel = (g > 90) & (b > 130) & (b > r + 40) & (g > r + 20)
    else:
        sel = (r > 170) & (b < 110) & (r > b + 80)
    yy, xx = np.mgrid[0:base.shape[0], 0:base.shape[1]]
    for f in range(frames):
        a = base.copy()
        if kind == "water":
            k = 1 + 0.14 * np.sin(2 * math.pi * ((xx + yy * 0.6) / 14.0 + f / frames))
        else:
            k = np.full(xx.shape, [1.0, 1.18, 0.9][f % 3])
        for c in range(3):
            a[..., c] = np.where(sel, np.clip(a[..., c] * k, 0, 255), a[..., c])
        out.append(Image.fromarray(a.astype(np.uint8), "RGBA"))
    return out


def door_open(closed: Image.Image) -> Image.Image:
    """Open version of the carved door: the wooden leaves become the dark interior."""
    a = np.array(closed).astype(np.int32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h, w = r.shape
    wood = (r > g + 25) & (g > b) & (r < 215) & (a[..., 3] > 0)
    xs = np.arange(w)[None, :].repeat(h, 0)
    inner = (xs > w * 0.2) & (xs < w * 0.8)
    m = wood & inner
    a[..., 0] = np.where(m, 44, r)
    a[..., 1] = np.where(m, 30, g)
    a[..., 2] = np.where(m, 24, b)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- text panels

def _text(img, xy, text, fnt, fill, anchor="mm"):
    ImageDraw.Draw(img).text(xy, text, font=fnt, fill=fill, anchor=anchor)


def fit_font(name, text, max_w, start, min_size=6):
    size = start
    while size > min_size:
        f = font(name, size)
        if f.getlength(text) <= max_w:
            return f
        size -= 1
    return font(name, min_size)


def calligraphy_panel(text: str, w: int) -> Image.Image:
    img = new(w, 1)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 3, w * T - 3, 29), 3, fill=GREEN_D, outline=GOLD, width=2)
    f = fit_font("NotoNaskhArabic-Bold.ttf", text, w * T - 14, 16)
    _text(img, (w * T // 2, 15), text, f, GOLD)
    return img


def medallion(text: str) -> Image.Image:
    img = new()
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, 29, 29), fill=GREEN_D, outline=GOLD, width=2)
    f = fit_font("NotoNaskhArabic-Bold.ttf", text, 20, 12)
    _text(img, (16, 15), text, f, GOLD)
    return img


def sign(latin: str, arabic: str, w: int, style="green") -> Image.Image:
    """Bilingual room sign, w tiles wide."""
    img = new(w, 1)
    d = ImageDraw.Draw(img)
    if style == "brass":
        bg, border, ink = (214, 176, 92, 255), (120, 84, 30, 255), (52, 34, 16, 255)
    else:
        bg, border, ink = (24, 84, 54, 255), GOLD, (246, 236, 206, 255)
    d.rounded_rectangle((1, 2, w * T - 2, 29), 3, fill=bg, outline=border, width=1)
    inner = w * T - 8
    fl = fit_font("DejaVuSansCondensed-Bold.ttf", latin, inner, 9)
    fa = fit_font("NotoSansArabic-Bold.ttf", arabic, inner, 11)
    _text(img, (w * T // 2, 10), latin, fl, ink)
    _text(img, (w * T // 2, 21), arabic, fa, ink)
    return img


def plaque(title: str, title_ar: str, occupant: str, w: int = 3) -> Image.Image:
    """Brass office plate: number on top, occupant name below."""
    img = new(w, 1)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1, 1, w * T - 2, 30), 3, fill=(218, 182, 98, 255), outline=(112, 78, 28, 255), width=1)
    d.line((4, 15, w * T - 5, 15), fill=(160, 120, 50, 255))
    ink = (48, 30, 14, 255)
    head = f"{title}"
    fl = fit_font("DejaVuSansCondensed-Bold.ttf", head, w * T // 2 - 4, 8)
    fa = fit_font("NotoSansArabic-Bold.ttf", title_ar, w * T // 2 - 6, 9)
    _text(img, (5, 8), head, fl, ink, anchor="lm")
    _text(img, (w * T - 5, 8), title_ar, fa, ink, anchor="rm")
    name = occupant.strip() or "-"
    is_ar = any("\u0600" <= ch <= "\u06ff" for ch in name)
    fn = fit_font("NotoSansArabic-Bold.ttf" if is_ar else "DejaVuSansCondensed-Bold.ttf", name, w * T - 8, 10 if is_ar else 9)
    _text(img, (w * T // 2, 23), name, fn, ink)
    return img


# ---------------------------------------------------------------- tileset

class Tileset:
    def __init__(self, name: str, cols: int = 16):
        self.name, self.cols = name, cols
        self.tiles: list[Image.Image] = []
        self.index: dict[str, int] = {}
        self.props: dict[int, dict] = {}
        self.anims: dict[int, list[tuple[int, int]]] = {}
        self.blocks: dict[str, tuple[int, int]] = {}
        self.empty: set[int] = set()

    def add(self, key: str, img: Image.Image, collides=False) -> int:
        assert img.size == (T, T), (key, img.size)
        i = len(self.tiles)
        self.tiles.append(img)
        self.index[key] = i
        if collides:
            self.props.setdefault(i, {})["collides"] = True
        if img.getbbox() is None:
            self.empty.add(i)
        return i

    def add_block(self, key: str, img: Image.Image, collide="all", frames: list[Image.Image] | None = None,
                  duration=220) -> None:
        """collide: 'all', 'none', a set of row indices, or a set of (dx, dy)."""
        w, h = img.size[0] // T, img.size[1] // T
        self.blocks[key] = (w, h)
        frame_ids: dict[tuple[int, int], list[int]] = {}
        for dy in range(h):
            for dx in range(w):
                box = (dx * T, dy * T, dx * T + T, dy * T + T)
                tile = img.crop(box)
                if collide == "all":
                    c = True
                elif collide == "none":
                    c = False
                else:
                    c = dy in collide or (dx, dy) in collide
                c = c and tile.getbbox() is not None
                tid = self.add(f"{key}@{dx},{dy}", tile, c)
                if frames:
                    ids = [tid] + [self.add(f"{key}@{dx},{dy}#{n}", fr.crop(box), c) for n, fr in enumerate(frames[1:], 1)]
                    frame_ids[(dx, dy)] = ids
        for ids in frame_ids.values():
            self.anims[ids[0]] = [(t, duration) for t in ids]

    def add_anim(self, key: str, frames: list[Image.Image], duration=300, collides=False) -> None:
        ids = [self.add(key if n == 0 else f"{key}#{n}", f, collides) for n, f in enumerate(frames)]
        self.anims[ids[0]] = [(t, duration) for t in ids]

    def image(self) -> Image.Image:
        rows = math.ceil(len(self.tiles) / self.cols)
        sheet = Image.new("RGBA", (self.cols * T, rows * T), (0, 0, 0, 0))
        for i, t in enumerate(self.tiles):
            sheet.paste(t, ((i % self.cols) * T, (i // self.cols) * T))
        return sheet

    def tiled(self, firstgid: int, image_path: str, copyright: str) -> dict:
        sheet = self.image()
        tiles = []
        for i in sorted(set(self.props) | set(self.anims)):
            e: dict = {"id": i}
            if i in self.props:
                e["properties"] = [{"name": k, "type": "bool", "value": v} for k, v in self.props[i].items()]
            if i in self.anims:
                e["animation"] = [{"tileid": t, "duration": d} for t, d in self.anims[i]]
            tiles.append(e)
        return {
            "firstgid": firstgid, "name": self.name, "image": image_path,
            "imagewidth": sheet.width, "imageheight": sheet.height,
            "tilewidth": T, "tileheight": T, "tilecount": len(self.tiles), "columns": self.cols,
            "margin": 0, "spacing": 0,
            "properties": [{"name": "tilesetCopyright", "type": "string", "value": copyright}],
            "tiles": tiles,
        }


def build_main_tileset() -> Tileset:
    ts = Tileset("riad")
    ts.add("marker", new())
    # floors
    ts.add("zellige", zellige())
    ts.add("zellige2", zellige(star=GREEN, corner=BLUE, seed=41))
    ts.add("bejmat", bejmat())
    ts.add("wood", wood_floor())
    ts.add("wood_light", wood_floor(base=(176, 124, 80, 255), seed=13))
    ts.add("marble", marble())
    ts.add("tiles_blue", tiles_blue())
    ts.add("grass", grass())
    ts.add("grass2", grass(seed=16, flowers=True))
    ts.add("path", sand_path())
    ts.add("carpet", carpet_plain())
    ts.add("saff_top", saff(True))
    ts.add("saff_bottom", saff(False))
    ts.add("stage", stage_floor())
    ts.add("stage_front", stage_front())
    ts.add("threshold", threshold())
    ts.add_anim("water", [water(f) for f in range(3)], 350, collides=True)
    # walls
    for m in range(16):
        ts.add(f"cap{m}", cap(m), collides=True)
    ts.add("face_up", face_upper(), collides=True)
    ts.add("face_lo", face_lower(), collides=True)
    ts.add("face_up_ext", face_upper(seed=32, exterior=True), collides=True)
    ts.add("face_lo_ext", face_lower(seed=33, exterior=True), collides=True)
    # wall decor (drawn over faces, collision comes from the face)
    ts.add_block("window", sprite("window", 1, 2, valign="center", scale=0.92), collide="none")
    ts.add_block("mihrab", sprite("mihrab", 3, 4), collide={3})
    ts.add_block("bismillah", calligraphy_panel("بسم الله الرحمن الرحيم", 4), collide="none")
    ts.add_block("med_allah", medallion("الله"), collide="none")
    ts.add_block("med_muhammad", medallion("محمد"), collide="none")
    ts.add_block("screen", sprite("screen", 3, 2, valign="center"), collide="none")
    ts.add_block("screen_big", sprite("screen", 5, 2, valign="center"), collide="none")
    ts.add_block("whiteboard", sprite("whiteboard", 3, 2, valign="center"), collide="none")
    ts.add_block("wudu", sprite("wudu", 3, 2), collide="none")
    closed = sprite("door_closed", 2, 2, stretch=True)
    ts.add_block("door_closed", closed, collide="all")
    ts.add_block("door_open", door_open(closed), collide="none")
    # furniture
    fountain = sprite("fountain", 4, 4)
    ts.add_block("fountain", fountain, collide="all", frames=animate(fountain, 3, "water"))
    ts.add_block("minbar", sprite("minbar", 2, 3), collide={1, 2})
    ts.add_block("palm", sprite("palm", 3, 4), collide={(1, 3)})
    ts.add_block("orange_tree", sprite("orange_tree", 2, 3), collide={2})
    lantern = sprite("lantern", 1, 1, valign="top", scale=0.95)
    ts.add_block("lantern", lantern, collide="none", frames=animate(lantern, 3, "glass"), duration=400)
    ts.add_block("cheykh_desk", sprite("cheykh_desk", 4, 2), collide="all")
    ts.add_block("sofa", sprite("sofa", 4, 2), collide="none")
    ts.add_block("sofa3", sprite("sofa", 3, 2, stretch=True), collide="none")
    ts.add_block("bookshelf", sprite("bookshelf", 2, 3), collide={2})
    ts.add_block("rahla", sprite("rahla", 1, 1), collide="all")
    ts.add_block("tea_table", sprite("tea_table", 1, 1), collide="all")
    ts.add_block("tea_table_big", sprite("tea_table", 2, 2), collide="all")
    ts.add_block("plant", sprite("plant", 1, 2), collide={1})
    ts.add_block("gate", sprite("gate", 6, 6), collide="none")
    ts.add_block("shoe_rack", sprite("shoe_rack", 2, 1), collide="all")
    ts.add_block("office_desk", sprite("office_desk", 2, 2), collide="all")
    ts.add_block("monitor_desk", sprite("monitor_desk", 2, 2), collide="all")
    ts.add_block("lectern", sprite("lectern", 1, 2), collide={1})
    ts.add_block("tea_counter", sprite("tea_counter", 3, 2), collide="all")
    ts.add_block("rug", sprite("rug", 4, 3, stretch=True), collide="none")
    ts.add_block("rug_small", sprite("rug", 3, 2, stretch=True), collide="none")
    ts.add_block("rug_big", sprite("rug", 6, 4, stretch=True), collide="none")
    ts.add_block("conference_table", sprite("conference_table", 2, 5, stretch=True), collide="all")
    ts.add_block("conference_table_h", sprite("conference_table", 6, 2, stretch=True, rotate=90), collide="all")
    ts.add_block("koubba", sprite("koubba", 5, 5), collide="none")
    ts.add_block("bench", sprite("bench", 2, 1), collide="none")
    ts.add_block("cushion", sprite("cushion", 1, 1, scale=0.8, valign="center"), collide="none")
    ts.add_block("chair_front", sprite("chair_front", 1, 1, scale=0.9), collide="none")
    ts.add_block("chair_back", sprite("chair_back", 1, 1, scale=0.9), collide="none")
    ts.add_block("sajjada", sprite("sajjada", 1, 2, stretch=True), collide="none")
    side = sprite("chair_side", 1, 1, scale=0.9)
    ts.add_block("chair_r", side, collide="none")
    ts.add_block("chair_l", ImageOps.mirror(side), collide="none")
    return ts


ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def build_signs_tileset(rooms: dict[str, tuple[str, str, int]], offices: list[dict]) -> Tileset:
    """Room signs and office plates; regenerated from tools/offices.json."""
    ts = Tileset("signs")
    for key, (latin, arabic, w) in rooms.items():
        ts.add_block(key, sign(latin, arabic, w), collide="none")
    for o in offices:
        n = int(o["number"])
        ts.add_block(f"plate{n}", plaque(f"Bureau {n}", "مكتب " + str(n).translate(ARABIC_DIGITS), o.get("occupant", "")),
                     collide="none")
    return ts
