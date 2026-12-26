# Steps

The build, in order. Each step names what it creates and the template it follows; the
template's Context names what to read, and `python3 tools/validate_setting.py --read-set
STEP` lists it; `--skeleton STEP [REGION]` prints the shape its schema or its format gives
what the step writes.

Every step closes by running `python3 tools/validate_setting.py`; a warning names the step
that owes it, and `--pending` lists what each still owes.

0. Configure the setting: run `python3 tools/templates.py start`, which writes each file below from its template's defaults, then set it to what the user asks for
   - 0a. Create `setting/Genre.md`, following `templates/setting/Genre.md`.
   - 0b. Create `setting/Brief.md`, following `templates/setting/Brief.md`.
   - 0c. Create `setting/Maps.md`, following `templates/setting/Maps.md`.
1. Establish the framework
   - 1a. Seed `setting/Procedures.md`, following `templates/setting/Procedures.md`.
   - 1b. Seed `setting/Language.md`, following `templates/setting/Language.md`.
2. Build the setting
   - 2a. Create `setting/Setting.md`, following `templates/setting/Setting.md`.
   - 2b. Create `setting/History.md`, following `templates/setting/History.md`.
   - 2c. Create `setting/Truths.md`, following `templates/setting/Truths.md`.
   - 2d. Create `setting/Bestiary.md`, following `templates/setting/Bestiary.md`.
   - 2e. Create `setting/Factions.md`, following `templates/setting/Factions.md`.
   - 2f. Create `setting/Treasure1.md` through `setting/Treasure5.md`, following `templates/setting/Treasure.md`, and `setting/Magic.md`, following `templates/setting/Magic.md`.
   - 2g. Tailor `setting/Procedures.md` and `setting/Language.md`, following `templates/setting/Procedures.md` and `templates/setting/Language.md`.
3. Build the regions
   - 3a. Create `setting/region/Regions.md`, following `templates/region/Region_Gazetteer.md`.
   - 3b. For a sheet with `land=island` that no finished map in `setting/maps/` holds (the `setting-maps` skill), create `setting/Terrain.md`, following `templates/setting/Terrain.md` and the `terrain-design` skill: run `python3 tools/terrain.py solve --out DIR` and show the user the drawing before going on. Then place the regions on the sheets `setting/Maps.md` asks for: run `python3 tools/maps.py place`, which writes `setting/Sheets.md`, each sheet's map file, each region's `outline` and a WILD region's `elevation`, and send each request it reports unmet to `setting/Brief.md` or `setting/Terrain.md` (a sheet already placed keeps its way ins and seed; `--reseed` solves it afresh, moving every region on it); then run `python3 tools/maps.py ground`, which writes each placed region's `Ground.md`, and `python3 tools/space.py settle`, which writes each region's `xyz`.
   - 3c. For each region, create its folder and its seed, `setting/region/[Code]/Seed.md`, following `templates/region/Region.md`.
   - 3d. Create each region's `Locations.md`, following `templates/region/Locations.md`.
   - 3e. Design the blocks of each DANGEROUS region, and of each other region whose `setting/Brief.md` node has a `design` line, following `templates/region/Design.md` and the `block-design` skill, a DANGEROUS block as a plan, following the `block-plan` skill - levels joined by stairs one at a time down the chain from the one its WILD region opens onto, each approved before the next is solved, so each stair's room is held over the room it meets: write `setting/region/[Code]/Design.md`, run `python3 tools/design.py solve [Code]`, show the user the drawing and the goals it missed - a SAFE or WILD block's candidates - and run `accept` for their pick; only their word sets `approved`. Then, for a SAFE or WILD region, run `python3 tools/design.py apply [Code]`, which writes each location's place into `Locations.md`.
   - 3f. Create each region's `Connections.md`, and its `Blocks.md` where its rating's schema asks for one, following `templates/region/Connections.md`.
   - 3g. Add the ground at each location: run `python3 tools/maps.py ground` again, which adds an `At` entry to each placed region's `Ground.md` for every placed location, by bearing and distance, `xyz` or `against`; then run `python3 tools/space.py settle`, which writes the `xyz` each block and location owes.
4. Layer the content, one region at a time (a block at a time in a collection) - 4a to 4d repeat until a pass changes nothing; then 4e
   - 4a. Seed: create each table file and fill every entry, Purpose first, following `templates/region/Tables.md`, and write every setting entry a table names, creating its registry file where it is missing, or bring its Found at or Appears at in line with the tables, following `templates/setting/Bestiary.md`, `templates/setting/Factions.md`, `templates/setting/NamedCreatures.md`, `templates/setting/Lore.md`, `templates/setting/Keys.md`, `templates/setting/UniqueTreasures.md`, `templates/setting/MagicalTomes.md`, `templates/setting/Hoards.md` and `templates/setting/LocalProcedures.md`, recording a tongue or family name's coinage in `setting/Language.md` before it is used, following `templates/setting/Language.md`; write a `Lock` where the design wants a gate; then resolve what the validator now owes 4a - a stub Reward pulling `Keys: [name]` for each lock without its key, and a stub for each entry whose Found at or Appears at names a location no table holds it. Then, for a DANGEROUS region, run `python3 tools/design.py apply [Code]`, which writes each room's place, size and shape from its approved plan; then run `python3 tools/space.py settle [Code]`, which places the regions the plan now fixes.
   - 4b. Write: every location whose write-up is missing or stale, rewriting only the lines its changed entries touch, following `templates/region/Location.md`, a place on a finished map as `node tools/osr-map.mjs read setting/maps/[Map].json CODE` says it is drawn; a stale write-up its changes leave true is recorded as checked by a `Checked: [path]` trailer on the commit, as is a stale brief at 4e.
   - 4c. Check: run `python3 tools/validate_setting.py` and `python3 tools/metrics.py`, and send each reading outside its range to the step that owes it - a stub or an unmet target to 4a, a stale write-up or a tell to 4b, an open thread to 4d. A pass that leaves none ends the loop.
   - 4d. Thread: write `setting/Rumours.md` and `setting/Quests.md`, following `templates/setting/Rumours.md` and `templates/setting/Quests.md`, leaving a row's Settled at or Points to empty until the region holding its answer has a pass; set each Person's `quest`, and each Named Creature's Quest, to the quest they give; bring each `setting/Lore.md` entry in line with the Rumours, Quests, History and Truths now written, following `templates/setting/Lore.md`; and fill each Truth's Handle and Codes, following `templates/setting/Truths.md`.
   - 4e. Brief: write each region's brief, `setting/region/[Code].md`, that is missing or stale, following `templates/region/Brief.md`.
5. Judge the build
   - 5a. Create or update `setting/checks/TemplateJudgementCheck.md`, following `templates/checks/Template_Judgement_Check.md`.
   - 5b. Create or update `setting/checks/SettingJudgementCheck.md`, following `templates/checks/Setting_Judgement_Check.md`.
   - 5c. Create or update `setting/checks/SchemaJudgementCheck.md`, following `templates/checks/Schema_Judgement_Check.md`, starting from 5b's findings traced to a schema.
   - 5d. Create or update `setting/checks/MapJudgementCheck.md`, following `templates/checks/Map_Judgement_Check.md`.
   - 5e. Create or update `setting/checks/WalkJudgementCheck.md`, following `templates/checks/Walk_Judgement_Check.md`.
