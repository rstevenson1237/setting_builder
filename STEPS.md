# Steps

The build: every step in the order it is run, by number and by place. `templates/Template_Schema.md` says what each line
holds. A step follows the templates it names: each says what it reads and what it writes.
`python3 tools/validate_setting.py --read-set STEP` lists the first, and `--skeleton STEP [REGION]` draws the shape of the
second.

A pull request holds one phase. A small setting takes each phase for every region at once. A large one takes 3 to 5 for one
region, then again for the next: `setting/BRIEF.md`'s `play` line names the regions being built, and no other owes anything.

Every step closes by running `python3 tools/validate_setting.py`: a warning names the step that owes it, and `--pending`
lists what each still owes.

```kdl
phase "Configure the setting" {
  command "python3 tools/templates.py start" for="setting/BRIEF.md and setting/MAPS.md, from their templates' defaults"
  step "1a" template="setting/BRIEF.md" { does "Set it to what the user asks for." }
  step "1b" template="setting/MAPS.md" { does "Set it to what the user asks for." }
  step "1c" template="setting/Procedures.md" { does "Seed it from the rules and the brief." }
  step "1d" template="setting/Language.md" { does "Seed the brief's tongues." }
}

phase "Build the setting" {
  step "2a" template="setting/Setting.md"
  step "2b" template="setting/History.md"
  step "2c" template="setting/Truths.md"
  step "2d" template="setting/Bestiary.md"
  step "2e" template="setting/Factions.md"
  step "2f" template="setting/Treasure.md, setting/Magic.md"
  step "2g" template="setting/Procedures.md, setting/Language.md" { does "Tailor both to the setting now written." }
  step "2h" template="region/Region_Gazetteer.md"
  step "2i" template="setting/Goods.md, setting/Peoples.md"
  step "2j" template="setting/Map.md" each="sheet of setting/MAPS.md with no finished map" { does "Start from the regions' outlines in setting/BRIEF.md." }
  step "2k" skill="setting-maps" each="sheet with no finished map" approve=user {
    does "Draw its regions alone: 3d places their locations."
    command "python3 tools/mapfile.py brief [Sheet]" for="what the map must provide, to design it in OSR VTT"
    command "python3 tools/mapfile.py check [File]" for="where the map misses its brief"
    command "python3 tools/mapfile.py approve [File]" for="the map the user approved, and no other"
  }
}

phase "Lay out the regions" each="region" {
  step "3a" template="region/Region.md, setting/Goods.md"
  step "3b" template="region/Locations.md"
  step "3c" template="region/Connections.md" {
    does "Write Blocks.md where the rating's schema asks for one."
    does "A way into a region not laid out yet waits for that region, which then writes both its sides."
  }
  step "3d" template="setting/Map.md" skill="setting-maps" each="sheet the regions stand on" approve=user {
    does "Add to its .kdl what the ground must give each WILD region's locations, and to its map the locations."
    command "python3 tools/mapfile.py brief [Sheet]" for="what the map must now provide"
    command "python3 tools/mapfile.py check [File]" for="where the map misses its brief"
    command "python3 tools/mapfile.py approve [File]" for="the map the user approved, and no other"
  }
}

phase "Layer the content" each="region, a block at a time in a collection" {
  loop until="4f sends nothing back" {
    step "4a" template="region/Tables.md" {
      does "Create each table file and fill every entry, Purpose first."
      does "Write a Lock where a way wants a gate."
      does "Fill what the validator owes: a Reward pulling `Keys: [name]` for each lock without its key, and a stub for each entry whose Found at or Appears at names a location no table holds it."
    }
    step "4b" template="setting/Bestiary.md, setting/Factions.md, setting/NamedCreatures.md, setting/Lore.md, setting/Keys.md, setting/UniqueTreasures.md, setting/MagicalTomes.md, setting/Hoards.md, setting/LocalProcedures.md, setting/Goods.md, setting/Language.md" {
      does "Write every setting entry a table names, creating its file where it is missing, and bring its Found at or Appears at in line with the tables."
      does "Record a tongue or family name's coinage before the name is used, at 4a too."
    }
    step "4c" template="setting/Map.md" skill="setting-maps" each="block or floor with no finished map, a floor at a time down the stairs" approve=user {
      command "python3 tools/mapfile.py brief [Block]" for="what the map must provide, to design it in OSR VTT"
      command "python3 tools/mapfile.py check [File]" for="where the map misses its brief"
      command "python3 tools/mapfile.py approve [File]" for="the map the user approved, and no other"
    }
    step "4d" template="region/Location.md" each="location whose write-up is missing or stale" {
      command "node tools/osr-map.mjs read setting/maps/[Map].json [Code]" for="the place as its map draws it"
      does "Rewrite only the lines its changed entries touch. One its changes leave true needs no edit: name it in a `Checked: [path]` line of the commit message."
    }
    step "4e" template="setting/Rumours.md, setting/Quests.md, setting/Lore.md, setting/Truths.md" {
      does "Point a row whose answer lies in a region not laid out yet at that region's code; its pass names the location."
      does "Set each Person's `quest` and each Named Creature's Quest to the quest they give."
      does "Bring each Lore entry in line with the Rumours, Quests, History and Truths now written, and fill each Truth's Handle and Codes."
    }
    step "4f" {
      command "python3 tools/validate_setting.py"
      command "python3 tools/metrics.py"
      does "Send each reading outside its range to the step that owes it: a stub or an unmet target to 4a, a setting entry to 4b, a map to 4c, a stale write-up or a tell to 4d, an open thread to 4e."
    }
  }
  step "4g" template="region/Brief.md" each="region whose brief is missing or stale" {
    does "One its changes leave true is named in a `Checked: [path]` line, as at 4d."
  }
}

phase "Judge the build" {
  step "5a" template="checks/Setting_Judgement_Check.md"
  step "5b" template="checks/Schema_Judgement_Check.md" { does "Start from 5a's findings traced to a schema." }
  step "5c" template="checks/Template_Judgement_Check.md" { does "Start from 5a's findings traced to a template." }
  step "5d" template="checks/Map_Judgement_Check.md"
  step "5e" template="checks/Walk_Judgement_Check.md"
  step "5f" {
    does "Take each finding to the step that owes it, or to the schema, template or tool at fault, and put it right there; then run each later step its change makes stale."
    does "Make each line under Owed to a tool a check in tools/validate_setting.py or tools/metrics.py."
    does "Ask the user first where a finding would change setting/BRIEF.md, setting/MAPS.md or an approved map."
    does "Cut each line from its check once it is settled: `--pending` lists those left."
  }
}
```
