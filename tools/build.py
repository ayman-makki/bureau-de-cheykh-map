#!/usr/bin/env python3
"""Generates the tilesets and the two maps of the office.

    python3 tools/build.py           tilesets, bureau.tmj, jardin.tmj, thumbnails
    python3 tools/build.py --signs   only tilesets/signs.png (after editing tools/offices.json)

The maps are generated: edit this file (or the maps in Tiled afterwards, but then do not
rerun the full build, which would overwrite them; --signs is always safe).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import art  # noqa: E402
from art import T  # noqa: E402

ROOT = art.ROOT
MAP_NAME = "Hatim Al Maliki"
MAP_NAME_AR = "حاتم المالكي"
CITY, COUNTRY = "Kenitra", "Morocco"
DOOR_CODE = "1447"
COPYRIGHT = ("Map and tiles created for the office of Hatim Al Maliki. "
             "Fonts: Noto (SIL OFL 1.1), DejaVu (Bitstream Vera license).")

ROOMS = {
    "sign_conference": ("Salle de conférence", "قاعة الاجتماعات", 4),
    "sign_cheykh": ("Bureau du Cheykh", "مكتب الشيخ", 4),
    "sign_tea": ("Espace thé", "ركن الشاي", 3),
    "sign_name": (MAP_NAME, MAP_NAME_AR, 6),
    "sign_welcome": ("Bienvenue", "مرحبا بكم", 6),
}

BELOW = ["floor", "floor2", "walls", "walldecor", "walldecor2", "furniture", "furniture2", "furniture3"]
ABOVE = ["above", "above2", "above3"]
GROUPS = {
    "floor": ["floor"], "floor2": ["floor2"], "walls": ["walls"],
    "walldecor": ["walldecor", "walldecor2"],
    "furniture": ["furniture", "furniture2", "furniture3"],
    "above": ABOVE,
}


def prop(name, value):
    t = "bool" if isinstance(value, bool) else "int" if isinstance(value, int) else \
        "float" if isinstance(value, float) else "string"
    return {"name": name, "type": t, "value": value}


class Builder:
    def __init__(self, w: int, h: int, ts: art.Tileset, signs: art.Tileset):
        self.W, self.H = w, h
        self.sets = {"riad": ts, "signs": signs}
        self.grid = {n: [[None] * w for _ in range(h)] for n in BELOW + ABOVE}
        self.extra: dict[str, dict] = {}  # special tile layers
        self.wall = np.zeros((h, w), dtype=bool)
        self.doors: list[tuple[int, int]] = []
        self.objects: list[dict] = []

    # --- tiles
    def ref(self, key, tileset="riad"):
        return (tileset, self.sets[tileset].index[key])

    def set(self, layer, x, y, key, tileset="riad"):
        if 0 <= x < self.W and 0 <= y < self.H:
            self.grid[layer][y][x] = self.ref(key, tileset)

    def fill(self, layer, x0, y0, x1, y1, key):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                k = key(x, y) if callable(key) else key
                self.set(layer, x, y, k)

    def put(self, key, x, y, group="furniture", tileset="riad", top_rows=0):
        """Place a block. With top_rows, the first rows go to the 'above' layers."""
        ts = self.sets[tileset]
        w, h = ts.blocks[key]
        parts = {}
        for dy in range(h):
            for dx in range(w):
                idx = ts.index[f"{key}@{dx},{dy}"]
                if idx in ts.empty:
                    continue
                g = "above" if dy < top_rows else group
                parts.setdefault(g, []).append((x + dx, y + dy, idx))
        for g, cells in parts.items():
            for layer in GROUPS[g]:
                if all(self.grid[layer][cy][cx] is None for cx, cy, _ in cells):
                    for cx, cy, idx in cells:
                        self.grid[layer][cy][cx] = (tileset, idx)
                    break
            else:
                raise ValueError(f"no free layer for {key} at {x},{y}")

    def special(self, name, cells, key="marker", props=None, visible=True, tileset="riad"):
        data = {}
        for (x, y) in cells:
            data[(x, y)] = self.ref(key, tileset)
        self.extra[name] = {"data": data, "props": props or {}, "visible": visible}

    def special_block(self, name, key, x, y, props=None, visible=True):
        ts = self.sets["riad"]
        w, h = ts.blocks[key]
        data = {}
        for dy in range(h):
            for dx in range(w):
                data[(x + dx, y + dy)] = ("riad", ts.index[f"{key}@{dx},{dy}"])
        self.extra[name] = {"data": data, "props": props or {}, "visible": visible}

    # --- walls
    def hwall(self, y, x0, x1):
        self.wall[y, x0:x1 + 1] = True

    def vwall(self, x, y0, y1):
        self.wall[y0:y1 + 1, x] = True

    def gap(self, x0, y0, x1, y1, door=True):
        self.wall[y0:y1 + 1, x0:x1 + 1] = False
        if door:
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    self.doors.append((x, y))

    def finish_walls(self, exterior):
        W, H, wall = self.W, self.H, self.wall
        for (x, y) in self.doors:
            self.set("floor", x, y, "threshold")
        for y in range(H):
            for x in range(W):
                if not wall[y, x]:
                    continue
                m = 0
                if y > 0 and wall[y - 1, x]: m |= 1
                if x < W - 1 and wall[y, x + 1]: m |= 2
                if y < H - 1 and wall[y + 1, x]: m |= 4
                if x > 0 and wall[y, x - 1]: m |= 8
                self.set("walls", x, y, f"cap{m}")
                horizontal = m & 2 or m & 8
                if horizontal and y + 1 < H and not wall[y + 1, x]:
                    ext = "_ext" if exterior(x, y + 1) else ""
                    self.set("walls", x, y + 1, "face_up" + ext)
                    if y + 2 < H and not wall[y + 2, x]:
                        self.set("walls", x, y + 2, "face_lo" + ext)

    # --- objects
    def _obj(self, **o):
        o.setdefault("rotation", 0)
        o.setdefault("visible", True)
        o["id"] = len(self.objects) + 1
        self.objects.append(o)
        return o

    def area(self, name, x0, y0, x1, y1, **props):
        return self._obj(name=name, type="area", x=x0 * T, y=y0 * T, width=(x1 - x0 + 1) * T,
                         height=(y1 - y0 + 1) * T, properties=[prop(k, v) for k, v in props.items()])

    def variable(self, name, px, py, **props):
        return self._obj(name=name, type="variable", x=px, y=py, width=0, height=0, point=True,
                         properties=[prop(k, v) for k, v in props.items()])

    def rect(self, name, px, py, w, h):
        return self._obj(name=name, type="", x=px, y=py, width=w, height=h)

    def website(self, name, x0, y0, w, h, url, allow_api=False):
        return self._obj(name=name, type="website", x=x0 * T, y=y0 * T, width=w * T, height=h * T,
                         properties=[prop("url", url), prop("allowApi", allow_api)])

    # --- export
    def export(self, path: Path, props: dict):
        riad, signs = self.sets["riad"], self.sets["signs"]
        first = {"riad": 1, "signs": 1 + len(riad.tiles)}
        lid = 0
        layers = []

        def tile_layer(name, cell, extra_props=None, visible=True):
            nonlocal lid
            lid += 1
            data = []
            for y in range(self.H):
                for x in range(self.W):
                    r = cell(x, y)
                    data.append(0 if r is None else first[r[0]] + r[1])
            layer = {"id": lid, "name": name, "type": "tilelayer", "width": self.W, "height": self.H,
                     "x": 0, "y": 0, "opacity": 1, "visible": visible, "data": data}
            if extra_props:
                layer["properties"] = [prop(k, v) for k, v in extra_props.items()]
            return layer

        start = self.extra.pop("start")
        layers.append(tile_layer("start", lambda x, y: start["data"].get((x, y))))
        for n in BELOW:
            if any(c is not None for row in self.grid[n] for c in row):
                layers.append(tile_layer(n, lambda x, y, n=n: self.grid[n][y][x]))
        for n, sp in self.extra.items():
            layers.append(tile_layer(n, lambda x, y, sp=sp: sp["data"].get((x, y)), sp["props"], sp["visible"]))
        lid += 1
        layers.append({"id": lid, "name": "floorLayer", "type": "objectgroup", "draworder": "topdown",
                       "objects": self.objects, "opacity": 1, "visible": True, "x": 0, "y": 0})
        for n in ABOVE:
            if any(c is not None for row in self.grid[n] for c in row):
                layers.append(tile_layer(n, lambda x, y, n=n: self.grid[n][y][x]))
        self.extra["start"] = start

        m = {
            "compressionlevel": -1, "type": "map", "version": "1.10", "tiledversion": "1.11.2",
            "orientation": "orthogonal", "renderorder": "right-down", "infinite": False,
            "width": self.W, "height": self.H, "tilewidth": T, "tileheight": T,
            "nextlayerid": lid + 1, "nextobjectid": len(self.objects) + 1,
            "properties": [prop(k, v) for k, v in props.items()],
            "tilesets": [riad.tiled(1, "tilesets/riad.png", COPYRIGHT),
                         signs.tiled(first["signs"], "tilesets/signs.png", COPYRIGHT)],
            "layers": layers,
        }
        path.write_text(json.dumps(m, ensure_ascii=False, indent=1))

    def render(self) -> Image.Image:
        img = Image.new("RGBA", (self.W * T, self.H * T), (0, 0, 0, 255))
        tiles = {k: v.tiles for k, v in self.sets.items()}
        order = [self.grid[n] for n in BELOW]
        for name, sp in self.extra.items():
            if sp["visible"] and name != "start" and not name.startswith("doorstep"):
                order.append([[sp["data"].get((x, y)) for x in range(self.W)] for y in range(self.H)])
        order += [self.grid[n] for n in ABOVE]
        for g in order:
            for y in range(self.H):
                for x in range(self.W):
                    r = g[y][x]
                    if r is not None:
                        img.alpha_composite(tiles[r[0]][r[1]], (x * T, y * T))
        return img


# =====================================================================================
# Bureau (main map)
# =====================================================================================

def build_bureau(ts, signs) -> Builder:
    """Compact office for about ten people.

    North row: offices 1-3, the Cheykh's office, offices 4-6. Middle: the courtyard (riad) everyone
    passes through. South row: offices 7-8, tea corner, entrance passage, conference room.
    Offices are 4 x 4 walkable tiles, about the size of a conversation bubble.
    """
    W, H = 47, 31
    b = Builder(W, H, ts, signs)
    rng = random.Random(7)
    top = [3, 8, 13, 30, 35, 40]          # x of the first interior column, offices 1-6
    bottom = [3, 8]                       # offices 7-8

    # ---------------- floors
    b.fill("floor", 0, 0, W - 1, H - 1, lambda x, y: "grass2" if rng.random() < 0.12 else "grass")
    b.fill("floor", 3, 3, 43, 24, "bejmat")
    for x0 in top:
        b.fill("floor", x0, 3, x0 + 3, 8, "wood")
    for x0 in bottom:
        b.fill("floor", x0, 19, x0 + 3, 24, "wood")
    b.fill("floor", 18, 3, 28, 8, "marble")                                    # Cheykh
    b.fill("floor", 3, 10, 43, 17, lambda x, y: "zellige" if (x + y) % 2 == 0 else "zellige2")  # riad
    b.fill("floor", 13, 19, 19, 24, "carpet")                                  # tea corner
    b.fill("floor", 26, 19, 43, 24, "wood")                                    # conference
    b.fill("floor", 21, 19, 24, 30, "path")                                    # entrance and garden path
    b.fill("floor", 0, 29, W - 1, 30, "path")

    # ---------------- walls
    b.hwall(2, 2, 44); b.hwall(25, 2, 44); b.vwall(2, 2, 25); b.vwall(44, 2, 25)
    b.hwall(9, 2, 44); b.hwall(18, 2, 44)
    for x in (7, 12, 17, 29, 34, 39):
        b.vwall(x, 2, 9)
    for x in (7, 12, 20, 25):
        b.vwall(x, 18, 25)
    for x0 in top:
        b.gap(x0 + 3, 9, x0 + 3, 9)
    for x0 in bottom:
        b.gap(x0 + 3, 18, x0 + 3, 18)
    b.gap(22, 9, 23, 9)                                                        # Cheykh door
    b.gap(16, 18, 18, 18, door=False)                                          # tea corner opening
    b.gap(21, 18, 24, 18, door=False)                                          # entrance passage
    b.gap(33, 18, 34, 18)                                                      # conference door
    b.gap(22, 25, 23, 25)                                                      # main gate
    b.finish_walls(lambda x, y: y > 25)

    # ---------------- offices 1-8
    for n, x0 in enumerate(top, 1):        # door on the south wall, plate on the courtyard face
        b.put("window", x0 + 1, 3, "walldecor")
        b.put("plant", x0 + 3, 4)
        b.put("office_desk", x0 + 1, 6)
        b.put("chair_front", x0 + 1, 5)
        b.put("chair_back", x0 + 2, 8)
        b.put("lantern", x0, 6, "above")
        b.put(f"plate{n}", x0, 10, "walldecor", "signs")
        b.area(f"bureau-{n}", x0, 3, x0 + 3, 8)
    for n, x0 in enumerate(bottom, 7):     # door on the north wall, plate on top of that wall
        b.put("window", x0 + 1, 19, "walldecor")
        b.put("plant", x0, 20)
        b.put("office_desk", x0 + 1, 22)
        b.put("chair_front", x0 + 2, 21)
        b.put("chair_back", x0 + 1, 24)
        b.put("lantern", x0 + 3, 22, "above")
        b.put(f"plate{n}", x0, 18, "walldecor", "signs")
        b.area(f"bureau-{n}", x0, 19, x0 + 3, 24)

    # ---------------- Cheykh office (x 18..28, y 3..8)
    b.put("bismillah", 21, 3, "walldecor")
    b.put("med_allah", 19, 3, "walldecor"); b.put("med_muhammad", 26, 3, "walldecor")
    b.put("window", 18, 3, "walldecor"); b.put("window", 25, 3, "walldecor")
    b.put("rug", 19, 5, "floor2")
    b.put("cheykh_desk", 19, 6)
    b.put("chair_front", 20, 5); b.put("chair_back", 20, 8); b.put("chair_back", 21, 8)
    b.put("tea_table", 18, 8)
    b.fill("floor", 25, 5, 28, 7, "stage")                                      # podium
    b.fill("floor", 25, 8, 28, 8, "stage_front")
    b.put("lectern", 27, 5)
    b.put("plant", 28, 4)
    b.put("lantern", 23, 6, "above")
    b.area("cheykh-podium", 25, 5, 28, 7)
    b.variable("podiumLive", 26 * T, 5 * T, default=False, persist=False)
    b.special_block("door_closed", "door_closed", 22, 10)
    b.special_block("door_open", "door_open", 22, 10, visible=False)
    b.special("doorstep-cheykh-in", [(x, y) for x in (22, 23) for y in range(8, 12)],
              props={"doorVariable": "cheykhDoor", "autoClose": True,
                     "openTriggerMessage": "ESPACE : ouvrir la porte",
                     "closeTriggerMessage": "ESPACE : fermer la porte"})
    b.special("doorstep-cheykh-out", [(x, y) for x in (22, 23) for y in (12, 13)],
              props={"doorVariable": "cheykhDoor", "tag": "cheykh", "code": DOOR_CODE,
                     "openTriggerMessage": "ESPACE : ouvrir la porte",
                     "closeTriggerMessage": "ESPACE : fermer la porte"})
    b.variable("cheykhDoor", 23 * T, 10 * T, door=True, default=False, persist=True,
               openLayer="door_open", closeLayer="door_closed",
               openSound="sounds/door-open.mp3", closeSound="sounds/door-close.mp3", soundRadius=400)
    b.variable("cheykhBell", 21 * T, 6 * T, bell=True, bellSound="sounds/doorbell.mp3", soundRadius=400)
    b.variable("cheykhStatus", 21 * T, 7 * T, default="available", persist=True)
    b.area("cheykh-office", 18, 3, 28, 8, focusable=True, zoom_margin=0.25)
    b.area("cheykh-desk", 19, 5, 22, 5)

    # ---------------- courtyard (x 3..43, y 10..17): the waiting area is in front of the Cheykh's door
    # the keypad opens to the right of the door, so the status screen goes on the left
    b.website("cheykh-status-board", 18, 10, 4, 2, "components/cheykh-status.html", allow_api=True)
    b.put("sign_cheykh", 24, 10, "walldecor", "signs")
    b.area("waiting-room", 15, 12, 30, 17)
    b.area("cheykh-bell", 21, 12, 24, 13, bellVariable="cheykhBell", bellPopup="cheykhBellPopup",
           bellButtonText="🔔 Sonner")
    b.rect("cheykhBellPopup", 16 * T, 12 * T, 5 * T, 48)
    b.rect("cheykhStatusPopup", 27 * T, 14 * T, 5 * T, 48)
    b.put("bench", 16, 15); b.put("bench", 28, 15)
    b.put("fountain", 7, 13)
    b.area("riad-fountain", 6, 12, 12, 17, playAudio="sounds/fountain.mp3", audioLoop=True, audioVolume=0.25)
    b.put("orange_tree", 3, 11, top_rows=2); b.put("orange_tree", 42, 11, top_rows=2)
    b.put("orange_tree", 36, 14, top_rows=2)
    b.put("bench", 39, 16)
    for x in (6, 16, 30, 40):
        b.put("lantern", x, 13, "above")

    # ---------------- tea corner (x 13..19, y 19..24)
    b.put("sign_tea", 13, 18, "walldecor", "signs")
    b.put("sofa3", 13, 20)
    b.put("tea_table_big", 14, 22)
    b.put("cushion", 13, 23); b.put("cushion", 16, 22); b.put("cushion", 16, 23)
    b.put("tea_counter", 17, 23)
    b.put("plant", 19, 20)
    b.put("lantern", 15, 21, "above")

    # ---------------- conference room (x 26..43, y 19..24)
    b.put("sign_conference", 35, 18, "walldecor", "signs")
    b.put("screen", 27, 19, "walldecor"); b.put("whiteboard", 40, 19, "walldecor")
    b.put("bismillah", 35, 19, "walldecor")
    b.put("window", 31, 19, "walldecor"); b.put("window", 43, 19, "walldecor")
    b.put("conference_table_h", 31, 22)
    for x in range(31, 37):
        b.put("chair_front", x, 21); b.put("chair_back", x, 24)
    b.put("chair_r", 30, 22); b.put("chair_l", 37, 22)
    b.put("plant", 26, 20); b.put("plant", 43, 23)
    b.put("lantern", 28, 22, "above"); b.put("lantern", 39, 22, "above")
    b.area("conference", 26, 19, 43, 24, jitsiRoom="SalleConference", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : rejoindre la réunion", focusable=True, zoom_margin=0.25)
    b.area("conference-whiteboard", 39, 21, 42, 21, openWebsite="https://wbo.ophir.dev/boards/hatim-al-maliki-conference",
           openWebsiteTrigger="onaction", openWebsiteTriggerMessage="ESPACE : tableau blanc partagé",
           openWebsiteWidth=60)

    # ---------------- entrance and garden
    b.put("gate", 20, 22, "above")
    b.put("sign_name", 13, 26, "walldecor", "signs")
    b.put("sign_welcome", 27, 26, "walldecor", "signs")
    for x in (4, 8, 36, 41):
        b.put("window", x, 26, "walldecor")
    for x in (5, 9, 35, 40):
        b.put("palm", x, 27, top_rows=3)
    b.put("orange_tree", 17, 28, top_rows=2); b.put("orange_tree", 28, 28, top_rows=2)
    b.special("start", [(x, y) for x in range(20, 26) for y in (28, 29, 30)])
    b.rect("welcomePopup", 18 * T, 27 * T, 8 * T, 56)
    return b


def map_props(name, desc, image):
    return {
        "mapName": name, "mapDescription": desc, "mapImage": image,
        "mapCopyright": COPYRIGHT, "script": "src/main.ts",
    }


def thumbnail(img: Image.Image, path: Path, size=512):
    w, h = img.size
    s = min(w, h)
    crop = img.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))
    crop.resize((size, size), Image.LANCZOS).convert("RGB").save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--signs", action="store_true", help="only regenerate tilesets/signs.png")
    args = ap.parse_args()
    offices = json.loads((Path(__file__).parent / "offices.json").read_text())["offices"]
    signs = art.build_signs_tileset(ROOMS, offices)
    (ROOT / "tilesets").mkdir(exist_ok=True)
    signs.image().save(ROOT / "tilesets" / "signs.png")
    if args.signs:
        print("tilesets/signs.png regenerated")
        return
    ts = art.build_main_tileset()
    ts.image().save(ROOT / "tilesets" / "riad.png")
    bureau = build_bureau(ts, signs)
    bureau.export(ROOT / "bureau.tmj", map_props(
        f"{MAP_NAME} - Bureau", "Bureau virtuel : bureau du Cheykh, bureaux, salle de conférence, riad.", "bureau.png"))
    (ROOT / "art").mkdir(exist_ok=True)
    img = bureau.render()
    img.convert("RGB").save(ROOT / "art" / "preview-bureau.png")
    thumbnail(img, ROOT / "bureau.png")
    print("tilesets, bureau.tmj and preview written")


if __name__ == "__main__":
    main()
