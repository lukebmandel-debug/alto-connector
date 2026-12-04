"""Hosted scripts of the Memory Palace: code the page loads, not part of the page.

A private page is ONE Firestore document (private_shell.MAX_PAGE_BYTES stored bytes) and the palace is already within a few KB of it, so code
that only some palaces use goes to the site instead, in a folder named by the content hash of the file (it never changes under that name, the
browser keeps it for a year). The page holds a ~350 byte loader and every use of what it loads is guarded, so a page whose file is missing
(an exported single file, an old page that asks for an earlier hash) simply lacks that feature.

  cmap    the city itself (palace_tiles.py): each site page's base (b-<h12>.json: the map, the lots, the fill-in of the zone) and the detail tiles
          its base names (t-<h10>.json) — every base a published page of this site names now or ever did (published-<site>.txt), with its tiles
  bldg    the Memory Blueprint (palace_view "building"): its renderer (palace_building_asset.py, the blueprint and the seam for the first-person view) and, beside it,
          each published Memory Blueprint's plan as plan-<hash>.json (building_schema.hosted_json), written from the briefs at publish (`assets(building_plans=...)`),
          and the first-person interior renderer (palace_building_fpv.py, fetched by the blueprint the first time someone walks in)
  retro   the Retro style of every format but the System (retro.py): its rules and frame, fetched only by a page set to Retro; and beside it
          the Amber style of every format (amber.py): its rules and its eight backgrounds, fetched only by a page set to Amber
  holo    the Holographic style of every format (holo.py): its rules, fetched only by a page set to Holographic
  pics    pictures of the owner's own on detail pages, cards, quizzes and flash cards (photos.py): drawn, added and viewed by this one script,
          fetched only by a page that has a picture or whose owner is about to add one
  phone   the whole view on a phone (phone.py): the desktop page made for a finger, fetched only by a phone set to see the page whole;
          and the phone at rest (phone_minimal.py): FIND and MENU in the bottom corners, the rest in MENU, fetched by every phone
  world   the Memory Atlas (palace_view "world"): its renderer (palace_world.py) and the map it fetches (world_geo.py: base-<hash>.json the whole
          world at 1:110m, cont-<continent>-<hash>.json a continent at 1:50m, a1-<ISO3>-<hash>.json a country's state lines, flag-<ISO3>-<hash>.svg a country's flag: world_flags.py), all published always
  fleet   the toy weapons: the battleship, destroyers, carriers, submarines and military bases of any city, with their sound, the crowd that
          runs from a collapse and the construction rebuild (palace_fleet_asset.py; loaded only by a city that has a vessel or a base)

`ASSETS` lists them; publish_static.regenerate_site writes every one into site/<folder>/ and the hosting headers keep the folder. A new hosted
script is one line here plus its module's `<name>_asset() -> (file name, text)`.
"""
from __future__ import annotations

import importlib
import json as _json

# (folder, module, function) — the function returns (file name under /<folder>/, the script text)
ASSETS = (
    ("fleet", "palace_fleet_asset", "fleet_asset"),
    ("bldg", "palace_building_asset", "building_asset"),
    ("bldg", "palace_building_fpv", "fpv_asset"),
    ("retro", "retro", "retro_asset"),
    ("holo", "holo", "holo_asset"),
    ("pics", "photos", "pics_asset"),
    ("phone", "phone", "phone_asset"),
    ("phone", "phone_minimal", "phone_min_asset"),
    ("world", "palace_world", "world_asset"),
)
from .bass_ui import enabled as _bass_on                      # Bass (bass_ui.py): its hosted bundle exists only in a build made with ALTO_BASS_UI=1
if _bass_on():
    ASSETS += (("bass", "bass_ui", "bass_asset"),)


# Scripts that live in a folder an ASSETS row already has (written and served the same way, but not a folder of their own: folders(), and so
# the hosting headers made from it, stay as they were). Amber (amber.py) sits beside Retro in /retro/.
SHARED = (
    ("retro", "amber", "amber_asset"),
)

BLOB_FOLDERS = ("cmap",)

# The city's first-person view (the ride: /ride/, its street data: /street/, its textures: /tex/) is retired to
# _cold-storage/memory-map-fpv (git tag cold/memory-map-fpv); a publish removes what an earlier one left of it.
RETIRED_FOLDERS = ("ride", "street", "tex")


def folders() -> list:
    return [a[0] for a in ASSETS] + list(BLOB_FOLDERS)


def assets(building_plans=None, cmap_refs=None) -> list:
    """[(folder, file name, text)] of every hosted script. `building_plans`: {file name: JSON text} of the Memory Blueprint plans the published pages name (building_schema.hosted_json), written into /bldg/ beside the renderer."""
    out = []
    for folder, mod, fn in ASSETS + SHARED:
        name, text = getattr(importlib.import_module("." + mod, __package__), fn)()
        out.append((folder, name, text))
    from .palace_building_asset import BUILDING_LATEST, BUILDING_ASSET   # the newest renderer under its fixed name too (the page's fallback)
    out.append(("bldg", BUILDING_LATEST.rsplit("/", 1)[1], BUILDING_ASSET))
    out += [("bldg", name, text) for name, text in sorted((building_plans or {}).items())]
    from . import world_geo                                  # the Memory Atlas's map: every tier, always (small; any page may zoom anywhere)
    out += [(world_geo.FOLDER, name, text) for name, text in world_geo.hosted()]
    from . import world_flags                                # ... and the country flags (flag-<ISO3>-<hash>.svg, world_flags.py), fetched one at a time
    out += [(world_geo.FOLDER, name, text) for name, text in world_flags.hosted()]
    from . import palace_tiles
    out += [(palace_tiles.FOLDER, name, text) for name, text in palace_tiles.blobs(referenced=cmap_refs or ())]
    return out


def find(path: str, building_plans=None):
    """(content type, text) for a request path such as /fleet/palace-fleet-0123456789.js (or /cmap/b-0123456789ab.json) (the QA kit's server uses it), else None."""
    p = path.split("?")[0]
    from . import palace_tiles
    hit = palace_tiles.find(p)
    if hit:
        return hit
    for folder, name, text in assets(building_plans=building_plans):
        if p == "/" + folder + "/" + name:
            return ("application/json; charset=utf-8" if name.endswith(".json") else "image/svg+xml; charset=utf-8" if name.endswith(".svg")
                    else "text/javascript; charset=utf-8"), text
    return None


def loader(path: str, guard: str) -> str:
    """JS that fetches `path` synchronously (answered from the browser's cache after the first visit) and runs it as an inline script
    (the page's CSP allows inline scripts, not eval); `guard` is a global the script defines. A failed request leaves it undefined."""
    return ("(function(){ if(window." + guard + ") return; try{ var x=new XMLHttpRequest(); x.open('GET'," + _json.dumps(path) + ",false); x.send(null);"
            " if(x.status===200 && x.responseText){ var s=document.createElement('script'); s.text=x.responseText;"
            " (document.head||document.documentElement).appendChild(s); if(s.parentNode) s.parentNode.removeChild(s); } }catch(e){} })();")
