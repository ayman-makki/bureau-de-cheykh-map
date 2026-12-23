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
    "sign_library": ("Bibliothèque", "المكتبة", 4),
    "sign_amphi": ("Amphithéâtre", "المدرج", 4),
    "sign_wudu": ("Ablutions", "الوضوء", 3),
    "sign_musalla": ("Musalla", "المصلى", 4),
    "sign_conference": ("Salle de conférence", "قاعة المؤتمرات", 4),
    "sign_cheykh": ("Bureau du Cheykh", "مكتب الشيخ", 4),
    "sign_waiting": ("Salle d'attente", "قاعة الانتظار", 4),
    "sign_riad": ("Le Riad", "الرياض", 3),
    "sign_open": ("Open space", "فضاء العمل", 4),
    "sign_focus": ("Espace calme", "ركن الهدوء", 3),
    "sign_tea": ("Espace thé", "ركن الشاي", 3),
    "sign_majlis": ("Majlis", "المجلس", 3),
    "sign_class": ("Salle des cours", "قاعة الدروس", 4),
    "sign_name": (MAP_NAME, MAP_NAME_AR, 6),
    "sign_welcome": ("Bienvenue", "مرحبا بكم", 6),
    "sign_jardin": ("← Le Jardin", "البستان", 3),
    "sign_bureau": ("Retour au bureau →", "العودة إلى المكتب", 4),
    "sign_koubba": ("La Koubba", "القبة", 3),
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
    W, H = 92, 68
    b = Builder(W, H, ts, signs)
    rng = random.Random(7)

    # ---------------- floors
    b.fill("floor", 0, 0, W - 1, H - 1, lambda x, y: "grass2" if rng.random() < 0.12 else "grass")
    b.fill("floor", 3, 4, 88, 57, "bejmat")
    b.fill("floor", 3, 4, 15, 18, "wood")                                      # library
    b.fill("floor", 17, 4, 42, 18, "wood_light")                               # amphitheatre
    b.fill("floor", 18, 11, 41, 18, "carpet")
    b.fill("floor", 23, 6, 35, 8, "stage")
    b.fill("floor", 23, 9, 35, 9, "stage_front")
    b.fill("floor", 44, 4, 49, 18, "tiles_blue")                               # ablutions
    b.fill("floor", 51, 4, 68, 18, "carpet")                                   # musalla
    for y0 in (9, 11, 13, 15):
        b.fill("floor", 52, y0, 67, y0, "saff_top")
        b.fill("floor", 52, y0 + 1, 67, y0 + 1, "saff_bottom")
    b.fill("floor", 70, 4, 88, 18, "wood")                                     # conference
    for x0 in (3, 10, 17, 49, 56, 63):                                         # offices
        b.fill("floor", x0, 26, x0 + 5, 31, "wood")
        b.fill("floor", x0, 39, x0 + 5, 44, "wood")
    b.fill("floor", 28, 26, 43, 44, "marble")                                  # Cheykh + waiting
    b.fill("floor", 74, 26, 88, 44, "carpet")                                  # majlis
    b.fill("floor", 3, 46, 22, 57, "wood")                                     # open space A
    b.fill("floor", 49, 46, 68, 57, "wood")                                    # open space B
    b.fill("floor", 24, 46, 47, 57, lambda x, y: "zellige" if (x + y) % 2 == 0 else "zellige2")
    b.fill("floor", 70, 46, 88, 57, "wood_light")                              # class room
    b.fill("floor", 34, 59, 37, 67, "path")                                    # garden paths
    b.fill("floor", 0, 64, W - 1, 65, "path")

    # ---------------- walls
    b.hwall(3, 2, 89); b.hwall(58, 2, 89); b.vwall(2, 3, 58); b.vwall(89, 3, 58)
    # row N
    b.hwall(19, 2, 89)
    for x in (16, 43, 50, 69):
        b.vwall(x, 3, 19)
    b.gap(50, 15, 50, 16)                                                      # ablutions -> musalla
    for x0, x1 in ((8, 9), (22, 23), (36, 37), (46, 47), (53, 54), (65, 66), (78, 79)):
        b.gap(x0, 19, x1, 19)
    # row M
    b.hwall(25, 2, 89); b.hwall(45, 2, 89)
    for x in (23, 27, 44, 48, 69, 73):
        b.vwall(x, 25, 45)
    for x0, x1 in ((24, 26), (45, 47), (70, 72)):                             # vertical corridors
        b.gap(x0, 25, x1, 25, door=False); b.gap(x0, 45, x1, 45, door=False)
    b.gap(23, 35, 23, 37); b.gap(48, 35, 48, 37); b.gap(69, 35, 69, 37)       # wing corridors
    b.gap(73, 38, 73, 39)                                                      # majlis side door
    b.gap(80, 25, 81, 25)                                                      # majlis main door
    for xa, xb, xs in ((2, 23, (9, 16)), (48, 69, (55, 62))):                 # office wings
        b.hwall(32, xa, xb); b.hwall(38, xa, xb)
        for x in xs:
            b.vwall(x, 25, 32); b.vwall(x, 38, 45)
    for x0 in (3, 10, 17, 49, 56, 63):
        b.gap(x0 + 1, 32, x0 + 2, 32); b.gap(x0 + 1, 38, x0 + 2, 38)
    b.hwall(37, 27, 44); b.gap(35, 37, 36, 37)                                 # Cheykh door
    b.gap(34, 45, 37, 45, door=False)                                          # waiting -> riad arch
    # row S
    for x in (23, 48, 69):
        b.vwall(x, 45, 58)
        b.gap(x, 51, x, 53)
    b.gap(35, 58, 36, 58)                                                      # main gate
    b.finish_walls(lambda x, y: y > 58)

    # ---------------- library (x 3..15, y 4..18)
    for x in (3, 5, 9, 11, 13):
        b.put("bookshelf", x, 4)
    b.put("window", 7, 4, "walldecor"); b.put("window", 15, 4, "walldecor")
    b.put("rug_small", 4, 9, "floor2")
    b.put("rahla", 5, 9); b.put("cushion", 4, 10); b.put("cushion", 6, 10)
    b.put("office_desk", 10, 9); b.put("chair_back", 10, 11); b.put("chair_back", 11, 11)
    b.put("office_desk", 10, 13); b.put("chair_back", 10, 15); b.put("chair_back", 11, 15)
    b.put("bookshelf", 3, 13); b.put("bookshelf", 5, 13)
    b.put("rahla", 14, 12); b.put("cushion", 14, 13)
    b.put("plant", 14, 16); b.put("plant", 3, 17)
    for x, y in ((6, 8), (12, 8), (8, 13)):
        b.put("lantern", x, y, "above")
    b.area("library", 3, 4, 15, 18, silent=True)
    b.area("library-quran", 4, 8, 6, 11, openWebsite="https://quran.com/fr", openWebsiteTrigger="onaction",
           openWebsiteTriggerMessage="ESPACE : lire le Coran (quran.com)", openWebsiteWidth=50)
    b.area("library-shamela", 9, 11, 12, 12, openWebsite="https://shamela.ws/", openWebsiteTrigger="onaction",
           openWebsiteTriggerMessage="ESPACE : المكتبة الشاملة (shamela.ws)", openWebsiteWidth=55)
    b.area("library-dorar", 9, 15, 12, 16, openTab="https://dorar.net/", openWebsiteTrigger="onaction",
           openWebsiteTriggerMessage="ESPACE : الدرر السنية (dorar.net, nouvel onglet)")
    b.area("library-tafsir", 13, 12, 15, 14, openWebsite="https://tanzil.net/", openWebsiteTrigger="onaction",
           openWebsiteTriggerMessage="ESPACE : Tanzil, texte et traductions", openWebsiteWidth=50)

    # ---------------- amphitheatre (x 17..42)
    b.put("screen_big", 27, 4, "walldecor")
    b.put("bismillah", 19, 4, "walldecor"); b.put("bismillah", 36, 4, "walldecor")
    for x in (18, 41):
        b.put("window", x, 4, "walldecor") if x == 41 else None
    b.put("lectern", 29, 6)
    for x in (24, 25, 33, 34):
        b.put("chair_front", x, 7)
    for y in (11, 13, 15, 17):
        for x in list(range(19, 28)) + list(range(31, 41)):
            b.put("cushion", x, y)
    b.put("plant", 17, 5); b.put("plant", 42, 5)
    for x in (21, 29, 38):
        b.put("lantern", x, 12, "above")
    b.area("amphi", 17, 4, 42, 18, focusable=True, zoom_margin=0.15)
    b.area("amphi-stage", 23, 6, 35, 9, jitsiRoom="Amphitheatre", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : monter sur l'estrade (micro et caméra actifs)",
           jitsiRoomAdminTag="cheykh", jitsiWidth=60)
    b.area("amphi-audience", 17, 10, 42, 18, jitsiRoom="Amphitheatre", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : suivre la conférence (vous entrez micro et caméra coupés)",
           jitsiRoomAdminTag="cheykh", jitsiWidth=60,
           jitsiConfig='{"startWithAudioMuted": true, "startWithVideoMuted": true}')

    # ---------------- ablutions (x 44..49) and musalla (x 51..68)
    b.put("wudu", 44, 4, "walldecor"); b.put("wudu", 47, 4, "walldecor")
    for x in (44, 45, 46, 47, 48, 49):
        b.put("cushion", x, 7)
    b.put("shoe_rack", 44, 17); b.put("plant", 49, 16)
    b.put("mihrab", 59, 3, "walldecor")
    b.put("minbar", 62, 4)
    b.put("sajjada", 60, 7, "floor2")
    b.put("med_allah", 56, 4, "walldecor"); b.put("med_muhammad", 64, 4, "walldecor")
    for x in (58, 66, 68):
        b.put("window", x, 4, "walldecor")
    b.put("shoe_rack", 51, 17); b.put("shoe_rack", 67, 17)
    for x, y in ((54, 11), (60, 11), (66, 11), (54, 16), (60, 16), (66, 16)):
        b.put("lantern", x, y, "above")
    b.website("prayer-board-musalla", 51, 4, 4, 2, f"components/prayer-times.html?compact=1&city={CITY}&country={COUNTRY}")
    b.area("musalla", 51, 4, 68, 18, silent=True)
    b.area("wudu", 44, 4, 49, 18, silent=True)

    # ---------------- conference (x 70..88)
    b.put("screen", 72, 4, "walldecor"); b.put("whiteboard", 84, 4, "walldecor")
    b.put("bismillah", 77, 4, "walldecor")
    b.put("window", 70, 4, "walldecor"); b.put("window", 88, 4, "walldecor")
    for x0 in (77, 81):
        b.put("conference_table", x0, 9)
        for y in range(10, 13):
            b.put("chair_r", x0 - 1, y); b.put("chair_l", x0 + 2, y)
    b.put("chair_front", 79, 8); b.put("chair_front", 80, 8)
    b.put("plant", 70, 17); b.put("plant", 88, 17)
    for x in (74, 80, 86):
        b.put("lantern", x, 14, "above")
    b.area("conference", 70, 4, 88, 18, jitsiRoom="SalleConference", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : rejoindre la réunion", focusable=True, zoom_margin=0.2)
    b.area("conference-whiteboard", 83, 6, 87, 7, openWebsite="https://wbo.ophir.dev/boards/hatim-al-maliki-conference",
           openWebsiteTrigger="onaction", openWebsiteTriggerMessage="ESPACE : tableau blanc partagé",
           openWebsiteWidth=60)

    # ---------------- main corridor (y 20..24)
    b.put("sign_library", 4, 20, "walldecor", "signs")
    b.put("sign_amphi", 27, 20, "walldecor", "signs")
    b.put("sign_wudu", 43, 20, "walldecor", "signs")
    b.put("sign_musalla", 57, 20, "walldecor", "signs")
    b.put("sign_conference", 81, 20, "walldecor", "signs")
    for x in (12, 18, 33, 40, 61, 72, 86):
        b.put("window", x, 20, "walldecor")
    b.put("plant", 3, 21); b.put("plant", 88, 21)
    for x in range(7, 88, 10):
        b.put("lantern", x, 22, "above")

    # ---------------- offices
    offices = [(3, "A"), (10, "A"), (17, "A"), (3, "B"), (10, "B"), (17, "B"),
               (49, "A"), (56, "A"), (63, "A"), (49, "B"), (56, "B"), (63, "B")]
    for n, (x0, row) in enumerate(offices, 1):
        if row == "A":     # door on the south wall, plate on the corridor face
            fy, top = 26, 28
            b.put("bookshelf", x0 + 4, fy)
            b.put("window", x0 + 2, fy, "walldecor")
            b.put("plant", x0, fy + 1)
            b.put("office_desk", x0 + 2, top + 1)
            b.put("chair_front", x0 + 3, top)
            b.put("chair_back", x0 + 2, top + 3); b.put("chair_back", x0 + 3, top + 3)
            b.put(f"plate{n}", x0 + 3, 33, "walldecor", "signs")
            yr = (26, 31)
        else:              # door on the north wall, plate on top of that wall
            fy, top = 39, 41
            b.put("bookshelf", x0 + 4, fy)
            b.put("window", x0 + 3, fy, "walldecor")
            b.put("plant", x0, fy + 1)
            b.put("office_desk", x0 + 2, top + 1)
            b.put("chair_front", x0 + 3, top)
            b.put("chair_back", x0 + 2, top + 3); b.put("chair_back", x0 + 3, top + 3)
            b.put(f"plate{n}", x0 + 3, 38, "walldecor", "signs")
            yr = (39, 44)
        b.put("lantern", x0 + 1, top + 1, "above")
        b.area(f"bureau-{n}", x0, yr[0], x0 + 5, yr[1])
    for xc in (3, 49):                                                         # wing corridors
        b.put("plant", xc, 34) if xc == 3 else None
        for x in range(xc + 2, xc + 20, 6):
            b.put("lantern", x, 36, "above")

    # ---------------- Cheykh office (x 28..43, y 26..36)
    b.put("bismillah", 34, 26, "walldecor")
    b.put("bookshelf", 28, 26); b.put("bookshelf", 42, 26)
    b.put("window", 31, 26, "walldecor"); b.put("window", 40, 26, "walldecor")
    b.put("med_allah", 32, 26, "walldecor"); b.put("med_muhammad", 39, 26, "walldecor")
    b.put("rug_big", 33, 29, "floor2")
    b.put("cheykh_desk", 34, 30)
    b.put("chair_front", 35, 29); b.put("chair_back", 35, 32); b.put("chair_back", 36, 32)
    b.put("sofa", 28, 32); b.put("tea_table_big", 29, 34); b.put("cushion", 28, 35); b.put("cushion", 31, 35)
    # podium: broadcasts to the whole map (src/main.ts, WA.spaces streaming)
    b.fill("floor", 38, 33, 42, 35, "stage")
    b.fill("floor", 38, 36, 42, 36, "stage_front")
    b.put("lectern", 40, 34)
    b.put("plant", 43, 34)
    for x, y in ((31, 30), (40, 30), (36, 35)):
        b.put("lantern", x, y, "above")
    b.area("cheykh-podium", 38, 33, 42, 35)
    b.variable("podiumLive", 40 * T, 33 * T, default=False, persist=False)
    b.special_block("door_closed", "door_closed", 35, 38)
    b.special_block("door_open", "door_open", 35, 38, visible=False)
    b.special("doorstep-cheykh-in", [(x, y) for x in (35, 36) for y in range(36, 40)],
              props={"doorVariable": "cheykhDoor", "autoClose": True,
                     "openTriggerMessage": "ESPACE : ouvrir la porte",
                     "closeTriggerMessage": "ESPACE : fermer la porte"})
    b.special("doorstep-cheykh-out", [(x, y) for x in (35, 36) for y in (40, 41)],
              props={"doorVariable": "cheykhDoor", "tag": "cheykh", "code": DOOR_CODE,
                     "openTriggerMessage": "ESPACE : ouvrir la porte",
                     "closeTriggerMessage": "ESPACE : fermer la porte"})
    b.variable("cheykhDoor", 36 * T, 38 * T, door=True, default=False, persist=True,
               openLayer="door_open", closeLayer="door_closed",
               openSound="sounds/door-open.mp3", closeSound="sounds/door-close.mp3", soundRadius=400)
    b.variable("cheykhBell", 36 * T, 30 * T, bell=True, bellSound="sounds/doorbell.mp3", soundRadius=520)
    b.variable("cheykhStatus", 36 * T, 31 * T, default="available", persist=True)
    # silent zone and private call everywhere in the office except the podium (silent would cut the broadcast)
    for i, (x0, y0, x1, y1) in enumerate(((28, 26, 43, 32), (28, 33, 37, 36), (43, 33, 43, 36), (38, 36, 42, 36))):
        b.area(f"cheykh-office-{i + 1}", x0, y0, x1, y1, silent=True, jitsiRoom="BureauDuCheykh",
               jitsiTrigger="onaction", jitsiTriggerMessage="ESPACE : entretien privé (visio)",
               jitsiRoomAdminTag="cheykh")
    b.area("cheykh-office", 28, 26, 43, 36, focusable=True, zoom_margin=0.2)
    b.area("cheykh-desk", 34, 28, 37, 29)

    # ---------------- waiting room (x 28..43, y 38..44)
    b.put("sign_cheykh", 31, 38, "walldecor", "signs")
    b.put("window", 29, 38, "walldecor")
    b.website("cheykh-status-board", 39, 38, 4, 2, "components/cheykh-status.html", allow_api=True)
    b.put("plant", 28, 39); b.put("plant", 43, 39)
    b.put("bench", 28, 42); b.put("bench", 30, 42); b.put("bench", 40, 42); b.put("bench", 42, 42)
    b.put("tea_table", 32, 43); b.put("cushion", 31, 44); b.put("cushion", 33, 44)
    b.put("lantern", 33, 41, "above"); b.put("lantern", 39, 41, "above")
    b.area("waiting-room", 28, 38, 43, 44)
    b.area("cheykh-bell", 34, 40, 37, 41, bellVariable="cheykhBell", bellPopup="cheykhBellPopup",
           bellButtonText="🔔 Sonner")
    b.rect("cheykhBellPopup", 29 * T, 40 * T, 5 * T, 48)
    b.rect("cheykhStatusPopup", 40 * T, 43 * T, 4 * T, 48)

    # ---------------- riad (x 24..47, y 46..57)
    b.put("fountain", 34, 50)
    b.put("orange_tree", 27, 47, top_rows=2); b.put("orange_tree", 43, 47, top_rows=2)
    b.put("orange_tree", 27, 54, top_rows=2); b.put("orange_tree", 43, 54, top_rows=2)
    b.put("bench", 30, 51); b.put("bench", 40, 51)
    b.put("bench", 30, 55); b.put("bench", 40, 55)
    b.website("prayer-board-riad", 27, 46, 6, 2, f"components/prayer-times.html?city={CITY}&country={COUNTRY}")
    b.put("sign_waiting", 38, 46, "walldecor", "signs")
    b.put("sign_riad", 42, 46, "walldecor", "signs")
    b.area("riad-fountain", 33, 49, 38, 54, playAudio="sounds/fountain.mp3", audioLoop=True, audioVolume=0.25)
    b.put("gate", 33, 55, "above")

    # ---------------- open space A (x 3..22, y 46..57)
    for x in (4, 8, 12):
        b.put("window", x, 46, "walldecor")
    b.put("whiteboard", 14, 46, "walldecor")
    b.put("sign_open", 18, 46, "walldecor", "signs")
    for x0 in (4, 10):
        for r in (49, 54):
            b.put("monitor_desk", x0, r + 1); b.put("monitor_desk", x0 + 2, r + 1)
            for x in range(x0, x0 + 4):
                b.put("chair_front", x, r); b.put("chair_back", x, r + 3)
    b.put("office_desk", 17, 55); b.put("office_desk", 20, 55)
    b.put("chair_front", 18, 54); b.put("chair_front", 21, 54)
    b.put("sign_focus", 17, 52, "furniture", "signs")
    b.put("plant", 3, 47); b.put("plant", 22, 47); b.put("plant", 16, 56)
    b.area("open-space-a", 3, 46, 22, 57)
    b.area("focus-corner", 16, 53, 22, 57, silent=True)
    b.area("open-space-a-whiteboard", 14, 48, 16, 48, openWebsite="https://wbo.ophir.dev/boards/hatim-al-maliki-open-space",
           openWebsiteTrigger="onaction", openWebsiteTriggerMessage="ESPACE : tableau blanc partagé", openWebsiteWidth=60)
    for x in (7, 13, 19):
        b.put("lantern", x, 52, "above")

    # ---------------- open space B (x 49..68, y 46..57)
    for x in (49, 53, 57):
        b.put("window", x, 46, "walldecor")
    b.put("sign_open", 59, 46, "walldecor", "signs")
    b.put("sign_tea", 63, 46, "walldecor", "signs")
    b.put("tea_counter", 63, 47)
    for x0 in (50, 56):
        for r in (49, 54):
            b.put("monitor_desk", x0, r + 1); b.put("monitor_desk", x0 + 2, r + 1)
            for x in range(x0, x0 + 4):
                b.put("chair_front", x, r); b.put("chair_back", x, r + 3)
    b.put("tea_table", 64, 52); b.put("cushion", 63, 52); b.put("cushion", 65, 52)
    b.put("tea_table", 66, 55); b.put("cushion", 65, 55); b.put("cushion", 67, 55)
    b.put("plant", 68, 47); b.put("plant", 62, 56)
    b.area("open-space-b", 49, 46, 68, 57)
    for x in (53, 59, 65):
        b.put("lantern", x, 52, "above")

    # ---------------- majlis (x 74..88, y 26..44)
    b.put("sofa", 74, 27); b.put("sofa", 84, 27)
    b.put("window", 78, 26, "walldecor"); b.put("window", 83, 26, "walldecor")
    b.put("rug_big", 78, 30, "floor2"); b.put("tea_table_big", 80, 31)
    for x, y in ((79, 31), (79, 32), (82, 31), (82, 32), (80, 33), (81, 33)):
        b.put("cushion", x, y)
    b.put("rug", 75, 38, "floor2"); b.put("tea_table", 76, 39); b.put("cushion", 75, 39); b.put("cushion", 77, 39)
    b.put("rug", 83, 38, "floor2"); b.put("tea_table", 85, 39); b.put("cushion", 84, 39); b.put("cushion", 86, 39)
    b.put("tea_counter", 79, 42)
    b.put("plant", 74, 35); b.put("plant", 88, 35); b.put("palm", 86, 32, top_rows=3)
    for x, y in ((77, 31), (85, 31), (80, 38)):
        b.put("lantern", x, y, "above")
    b.put("sign_majlis", 80, 24, "furniture", "signs")
    b.area("majlis", 74, 26, 88, 44, jitsiRoom="Majlis", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : discussion en visio au Majlis", focusable=True, zoom_margin=0.15)

    # ---------------- class room (x 70..88, y 46..57)
    b.put("whiteboard", 77, 46, "walldecor"); b.put("bismillah", 72, 46, "walldecor")
    b.put("sign_class", 83, 46, "walldecor", "signs")
    b.put("rahla", 79, 49); b.put("cushion", 79, 48)
    b.put("rug_big", 76, 50, "floor2")
    for x, y in ((75, 50), (76, 52), (77, 54), (79, 55), (81, 55), (83, 54), (84, 52), (85, 50)):
        b.put("cushion", x, y)
    b.put("bookshelf", 70, 46); b.put("bookshelf", 87, 46)
    b.put("plant", 70, 56); b.put("plant", 88, 56)
    for x in (74, 80, 86):
        b.put("lantern", x, 51, "above")
    b.area("class-room", 70, 46, 88, 57, jitsiRoom="SalleDesCours", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : rejoindre le cours en visio", jitsiRoomAdminTag="cheykh",
           focusable=True, zoom_margin=0.2)
    b.area("class-whiteboard", 76, 48, 78, 48, openWebsite="https://wbo.ophir.dev/boards/hatim-al-maliki-cours",
           openWebsiteTrigger="onaction", openWebsiteTriggerMessage="ESPACE : tableau du cours", openWebsiteWidth=60)

    # ---------------- garden and entrance (y 59..67)
    b.put("sign_name", 26, 59, "walldecor", "signs")
    b.put("sign_welcome", 40, 59, "walldecor", "signs")
    for x in list(range(5, 24, 6)) + list(range(50, 88, 6)):
        b.put("window", x, 59, "walldecor")
    for x in (21, 47, 56, 66, 76, 86, 12):
        b.put("palm", x, 61, top_rows=3)
    for x in (30, 41):
        b.put("orange_tree", x, 61, top_rows=2)
    for x in (4, 16, 30, 52, 62, 80):
        b.put("orange_tree", x, 0, top_rows=2)
    b.put("bench", 31, 66); b.put("bench", 39, 66)
    b.put("sign_jardin", 2, 62, "furniture", "signs")
    b.special("start", [(x, y) for x in range(33, 39) for y in (63, 64, 65)])
    b.area("from-jardin", 3, 64, 4, 65, start=True)
    b.area("to-jardin", 0, 63, 0, 66, exitUrl="jardin.tmj#from-bureau")
    b.rect("welcomePopup", 31 * T, 60 * T + 16, 8 * T, 56)
    return b


# =====================================================================================
# Jardin (second map)
# =====================================================================================

def build_jardin(ts, signs) -> Builder:
    W, H = 44, 32
    b = Builder(W, H, ts, signs)
    rng = random.Random(11)
    b.fill("floor", 0, 0, W - 1, H - 1, lambda x, y: "grass2" if rng.random() < 0.18 else "grass")
    b.fill("floor", 0, 15, W - 1, 16, "path")
    b.fill("floor", 20, 0, 21, H - 1, "path")
    b.fill("floor", 16, 9, 25, 18, "zellige")
    b.fill("floor", 28, 21, 37, 27, "zellige2")
    b.fill("floor", 29, 22, 36, 26, "water")
    # koubba pavilion
    b.put("koubba", 18, 8, top_rows=3)
    b.put("rug_small", 19, 12, "floor2")
    b.put("cushion", 19, 12); b.put("cushion", 21, 12); b.put("tea_table", 20, 12)
    b.area("koubba", 16, 9, 25, 18, jitsiRoom="Koubba", jitsiTrigger="onaction",
           jitsiTriggerMessage="ESPACE : discussion en visio sous la Koubba", focusable=True, zoom_margin=0.4)
    b.put("sign_koubba", 17, 18, "furniture", "signs")
    b.put("fountain", 6, 5)
    b.area("jardin-fountain", 5, 4, 10, 9, playAudio="sounds/fountain.mp3", audioLoop=True, audioVolume=0.25)
    for x, y in ((2, 1), (12, 2), (28, 1), (36, 3), (3, 20), (11, 24), (39, 9), (25, 26), (14, 18)):
        b.put("palm", x, y, top_rows=3)
    for x, y in ((8, 11), (31, 9), (40, 21), (6, 27), (34, 12)):
        b.put("orange_tree", x, y, top_rows=2)
    for x, y in ((24, 20), (24, 24), (14, 13), (26, 13), (8, 17)):
        b.put("bench", x, y)
    b.area("dhikr-corner", 3, 23, 10, 30, silent=True)
    b.put("rug_small", 5, 26, "floor2"); b.put("rahla", 6, 26); b.put("cushion", 5, 27); b.put("cushion", 7, 27)
    b.put("sign_bureau", 38, 13, "furniture", "signs")
    b.special("start", [(x, y) for x in (40, 41) for y in (15, 16)])
    b.area("from-bureau", 40, 15, 41, 16, start=True)
    b.area("to-bureau", 43, 14, 43, 17, exitUrl="bureau.tmj#from-jardin")
    b.rect("welcomePopup", 30 * T, 17 * T, 8 * T, 56)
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
        f"{MAP_NAME} - Bureau", "Bureau virtuel : musalla, bureaux, amphithéâtre, majlis et riad.", "bureau.png"))
    jardin = build_jardin(ts, signs)
    jardin.export(ROOT / "jardin.tmj", map_props(f"{MAP_NAME} - Jardin", "Le jardin et sa koubba.", "jardin.png"))
    (ROOT / "art").mkdir(exist_ok=True)
    for name, bld in (("bureau", bureau), ("jardin", jardin)):
        img = bld.render()
        img.convert("RGB").save(ROOT / "art" / f"preview-{name}.png")
        thumbnail(img, ROOT / f"{name}.png")
    print("tilesets, bureau.tmj, jardin.tmj and previews written")


if __name__ == "__main__":
    main()
