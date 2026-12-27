# Steps

The build, in the order its lines stand; `templates/Template_Schema.md` says what each line holds. A step follows the
templates it names: each says what it reads and what it writes. `python3 tools/validate_setting.py --read-set STEP` lists
the first, and `--skeleton STEP [REGION]` draws the shape of the second.

Every step closes by running `python3 tools/validate_setting.py`: a warning names the step that owes it, and `--pending`
lists what each still owes. An id names a step, not its place, and is never given to another.

```kdl
phase "Configure the setting" {
  command "python3 tools/templates.py start" for="both files, from their templates' defaults"
  step "0b" template="setting/BRIEF.md" { does "Set it to what the user asks for." }
  step "0c" template="setting/MAPS.md" { does "Set it to what the user asks for." }
}

phase "Establish the framework" {
  step "1a" template="setting/Procedures.md" { does "Seed it from the rules and the brief." }
  step "1b" template="setting/Language.md" { does "Seed the brief's tongues." }
}

phase "Build the setting" {
  step "2a" template="setting/Setting.md"
  step "2b" template="setting/History.md"
  step "2c" template="setting/Truths.md"
  step "2d" template="setting/Bestiary.md"
  step "2e" template="setting/Factions.md"
  step "2f" template="setting/Treasure.md, setting/Magic.md"
  step "2g" template="setting/Procedures.md, setting/Language.md" { does "Tailor both to the setting now written." }
}

phase "Build the regions" {
  step "3a" template="region/Region_Gazetteer.md"
  step "3b" template="setting/Map.md" each="sheet of setting/MAPS.md with no finished map" {
    does "Start from the regions' outlines in setting/BRIEF.md."
  }
  step "3c" template="region/Region.md" each="region"
  step "3d" template="region/Locations.md" each="region"
  step "3e" template="region/Connections.md" each="region" { does "Write Blocks.md where the rating's schema asks for one." }
  step "3f" skill="setting-maps" each="sheet with no finished map" approve=user {
    command "python3 tools/mapfile.py brief [Sheet]" for="what the map must provide, to design it in OSR VTT"
    command "python3 tools/mapfile.py approve [File]" for="the map the user approved"
  }
}

phase "Layer the content, one region at a time, a block at a time in a collection" {
  loop until="4c sends nothing back" {
    step "4a" template="region/Tables.md" each="region" {
      does "Create each table file and fill every entry, Purpose first."
      does "Write a Lock where a way wants a gate."
      does "Fill what the validator owes: a Reward pulling `Keys: [name]` for each lock without its key, and a stub for each entry whose Found at or Appears at names a location no table holds it."
    }
    step "4f" template="setting/Bestiary.md, setting/Factions.md, setting/NamedCreatures.md, setting/Lore.md, setting/Keys.md, setting/UniqueTreasures.md, setting/MagicalTomes.md, setting/Hoards.md, setting/LocalProcedures.md, setting/Language.md" {
      does "Write every setting entry a table names, creating its file where it is missing, and bring its Found at or Appears at in line with the tables."
      does "Record a tongue or family name's coinage before the name is used, at 4a too."
    }
    step "4g" template="setting/Map.md" skill="setting-maps" each="block or floor with no finished map, a floor at a time down the stairs" approve=user {
      command "python3 tools/mapfile.py brief [Block]" for="what the map must provide, to design it in OSR VTT"
      command "python3 tools/mapfile.py approve [File]" for="the map the user approved"
    }
    step "4b" template="region/Location.md" each="location whose write-up is missing or stale" {
      command "node tools/osr-map.mjs read setting/maps/[Map].json [Code]" for="the place as its map draws it"
      does "Rewrite only the lines its changed entries touch. One its changes leave true needs no edit: name it in a `Checked: [path]` line of the commit message."
    }
    step "4d" template="setting/Rumours.md, setting/Quests.md, setting/Lore.md, setting/Truths.md" {
      does "Leave a row's Settled at or Points to empty until the region holding its answer has a pass."
      does "Set each Person's `quest` and each Named Creature's Quest to the quest they give."
      does "Bring each Lore entry in line with the Rumours, Quests, History and Truths now written, and fill each Truth's Handle and Codes."
    }
    step "4c" {
      command "python3 tools/validate_setting.py"
      command "python3 tools/metrics.py"
      does "Send each reading outside its range to the step that owes it: a stub or an unmet target to 4a, a setting entry to 4f, a map to 4g, a stale write-up or a tell to 4b, an open thread to 4d."
    }
  }
  step "4e" template="region/Brief.md" each="region whose brief is missing or stale" {
    does "One its changes leave true is named in a `Checked: [path]` line, as at 4b."
  }
}

phase "Judge the build" {
  step "5b" template="checks/Setting_Judgement_Check.md"
  step "5c" template="checks/Schema_Judgement_Check.md" { does "Start from 5b's findings traced to a schema." }
  step "5a" template="checks/Template_Judgement_Check.md" { does "Start from 5b's findings traced to a template." }
  step "5d" template="checks/Map_Judgement_Check.md"
  step "5e" template="checks/Walk_Judgement_Check.md"
}
```
