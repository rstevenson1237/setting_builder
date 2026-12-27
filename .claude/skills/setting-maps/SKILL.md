---
name: setting-maps
description: How this framework gets and shows its maps - the outdoor sheets, the dungeons and the settlements - each designed in OSR VTT from a brief written here, approved by the user and kept as one finished file in setting/maps/. Use when a step asks for a map (2j, 2k, 3d, 4c); when a map must change, looks wrong or is reported by the validator; when writing from a map; or when changing tools/maps.py or tools/mapfile.py.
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
4. `python3 tools/mapfile.py check FILE` names where it misses the brief, and writes nothing.
5. Show it to the user. Only their word approves it. Until then it may stand in `setting/maps/` on a draft pull request, whose
   checks pass with it waiting; one marked ready fails until it is approved.
6. `python3 tools/mapfile.py approve FILE`, run on their word alone, takes it in once it meets its brief, and seals the approval to what is drawn: a map
   drawn on afterwards is no longer approved.

The tables never repeat a map: where a place lies, its size and shape, where a thing stands in a room, and the way and distance
between two places of one map are read from it.

A floor's DANGEROUS blocks are one map, named for the region.

A sheet that copies a printed hex board is drawn from a reading of the board instead: `tools/hexboard.py` says how one is
written and turns it into the design script. `setting/maps/Country.board` is an example.

## Writing from a map

`node tools/osr-map.mjs read setting/maps/HB.json HB.4` says what a visitor finds at a place: its size, doors, what stands
where, and what can be seen from it. The display's other commands are in its first lines. A write-up never contradicts it:
the validator compares each place's size, its Exits and its directions with the map.

## Changing a map

A map that is wrong is changed in OSR VTT and approved again. A way, a door or a place that is wrong in both is changed in
the tables first. The validator holds each map to the tables and names where they part.

A map marked `carried` came over from an earlier build as it looked, with the faults its file lists. It is designed again,
from a brief, when it next needs a change; a map with a brief beside it is never `carried`.

After a new `tools/osr-map.mjs`, `python3 tools/mapfile.py refresh` makes every map's words anew. The drawings, and so their
approvals, stand. `node tools/osr-map.mjs version` names the OSR VTT commit it was built from.

## Showing them

`python3 tools/maps.py draw --out DIR` writes the pictures the site and PDF embed: the sheets and each WILD region's stretch
of its sheet, as `setting/MAPS.md`'s `show` line asks, and every block. `tools/tabletop.py` hands each region's maps to OSR
VTT. `tools/section.py` draws the setting from the side.
Compare the pictures before and after a change to any of them, then run the validator and both builders' `--check`.
