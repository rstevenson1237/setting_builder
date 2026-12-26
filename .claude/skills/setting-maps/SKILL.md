---
name: setting-maps
description: How this framework gets and shows its maps - the outdoor sheets, the dungeons and the settlements - each designed in OSR VTT from a brief written here, approved by the user and kept as one finished file in setting/maps/. Use when a step asks for a map (3b, 3f, 4a); when a map must change, looks wrong or is reported by the validator; when writing from a map; or when changing tools/maps.py or tools/mapfile.py.
---

# Maps

Each sheet, block or floor has one finished map, `setting/maps/[Map].json`. OSR VTT makes it, and makes the display that draws
and reads it, `tools/osr-map.mjs` (`npm run build:map` there). Neither is edited here. The site, the PDF, the tabletop and
whoever writes a location all use that file.

## Asking for a map

1. Write `setting/maps/[Map].kdl`, why the map is needed and what must be true of it that no table says, following
   `templates/setting/Map.md`. `HB.kdl` and `Island.kdl` are examples.
2. `python3 tools/mapfile.py brief [Map]` adds the places, ways, doors, scale and look the tables hold, and prints the whole brief.
3. Design it in OSR VTT to that brief, with the skill there for its kind: `dungeon-design`, `terrain-design` for a sheet, or
   `town-design` for a SAFE or WILD block.
4. Show it to the user. Only their word approves it.
5. `python3 tools/mapfile.py approve FILE` takes it in once it meets its brief, and writes what the map now settles: a
   DANGEROUS room's size and place into `Dressing.md`, a sheet's regions into `setting/Sheets.md`. It takes out of the tables
   what only the map need say: where an outdoor location lies, and the way and distance between two places of one map.
6. `python3 tools/space.py settle` places what follows from it, and `python3 tools/space.py` reports what does not fit.

A floor's DANGEROUS blocks are one map, named for the region.

## Writing from a map

`node tools/osr-map.mjs read setting/maps/HB.json HB.4` says what a visitor finds at a place: its size, doors, what stands
where, and what can be seen from it. The display's other commands are in its first lines. A write-up never contradicts it.

## Changing a map

A map that is wrong is changed in OSR VTT and approved again. A way, a door or a place that is wrong in both is changed in
the tables first. The validator holds each map to the tables and names where they part.

A map marked `carried` came over from an earlier build as it looked, with the faults its file lists. It is designed again,
from a brief, when it next needs a change.

## Showing them

`python3 tools/maps.py draw --out DIR` writes the pictures the site and PDF embed: the sheets and each WILD region's stretch
of its sheet, as `setting/Maps.md`'s `show` line asks, and every block. `tools/tabletop.py` hands each region's maps to OSR
VTT. Compare the pictures before and after a change to either tool, then run the validator and both builders' `--check`.
