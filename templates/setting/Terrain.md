# Terrain.md

## Purpose
The ground of a sheet with `land=island`, designed before any location is written: its coast, each region's shape,
the landforms on it, and how a party gets from one region to the next.

## Context
```kdl
template scope="setting" writes="setting/Terrain.md" shape="terrain"
read "setting/Setting.md"
read "setting/region/Regions.md"
```

## Instructions
Following the `terrain-design` skill, one `Land` for the sheet, an `Area` for each region on it, and `Landform`,
`River`, `Crossing` and `Sight` lines for what `setting/Brief.md`'s outline of each region needs its ground to do. Each
landform's `why` is what it does in play. `tools/terrain.py solve` writes each `at` and `turn` the lines leave out.
