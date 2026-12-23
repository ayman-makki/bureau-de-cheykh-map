#!/usr/bin/env python3
"""Write the native podium and its audience zones into the map's WAM file on WorkAdventure's map storage.

The podium (map-editor areas "speakerMegaphone" / "listenerMegaphone") only exists in the WAM file that
the map storage keeps next to bureau.tmj; a Tiled map cannot carry it. Uploads keep an existing WAM file,
so this only needs to run once, but it is idempotent: it replaces the areas whose id it owns and leaves
every other area (for instance one drawn in the map editor) untouched.

Reads MAP_STORAGE_URL and UPLOAD_DIRECTORY from .env, MAP_STORAGE_API_KEY from .env.secret.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = 32
# The map storage's proxy answers 403 to Python's default User-Agent.
UA = {"User-Agent": "bureau-de-cheykh-map/wam.py"}
PODIUM_ID = "podium-cheykh"


def tiles(x0, y0, x1, y1):
    """Inclusive tile rectangle -> WAM pixel coordinates."""
    return {"x": x0 * T, "y": y0 * T, "width": (x1 - x0 + 1) * T, "height": (y1 - y0 + 1) * T}


def audience(area_id, name, rect):
    return {"id": area_id, "name": name, "visible": True, **rect, "properties": [{
        "id": f"{area_id}-listener", "type": "listenerMegaphone", "speakerZoneName": PODIUM_ID,
        "chatEnabled": False, "allowTalking": True, "raiseHandEnabled": True}]}


# Same tile rectangles as tools/build.py: stage in the Cheykh's office, courtyard, conference room.
AREAS = [
    {"id": PODIUM_ID, "name": "Podium du Cheykh", "visible": True, **tiles(20, 5, 23, 7), "properties": [{
        "id": f"{PODIUM_ID}-speaker", "type": "speakerMegaphone", "name": "Podium du Cheykh",
        "chatEnabled": False, "seeAttendees": True}]},
    audience("audience-riad", "Riad (auditoire)", tiles(3, 10, 33, 17)),
    audience("audience-conference", "Salle de conférence (auditoire)", tiles(21, 19, 33, 24)),
]


def env(name):
    values = {}
    for line in (ROOT / name).read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def main():
    try:
        conf, secret = env(".env"), env(".env.secret")
        base, directory, key = conf["MAP_STORAGE_URL"], conf["UPLOAD_DIRECTORY"], secret["MAP_STORAGE_API_KEY"]
    except (OSError, KeyError) as e:
        sys.exit(f"Missing map-storage setting ({e}); run `npm run upload` once first.")
    url = f"{base.rstrip('/')}/{directory.strip('/')}/bureau.wam"

    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        wam = json.load(r)
    owned = {a["id"] for a in AREAS}
    areas = [a for a in wam.get("areas", []) if a["id"] not in owned] + AREAS

    req = urllib.request.Request(
        url, method="PATCH", data=json.dumps([{"op": "replace", "path": "/areas", "value": areas}]).encode(),
        headers={**UA, "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Map storage refused the patch: HTTP {e.code} {e.read().decode(errors='replace')[:500]}")
    print(f"Podium and audience written to {url} ({len(areas)} areas).")


if __name__ == "__main__":
    main()
