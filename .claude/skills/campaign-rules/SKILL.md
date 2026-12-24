---
name: campaign-rules
description: How to change the campaign rules in campaign/Designer_Notes.md and keep everything that depends on them in step - the setting's Campaign Playbook, its template, the schemas, hazards' Test citations, the validator and the site. Use whenever a rule in campaign/ is added, changed, renamed or removed, or when a setting file's (Rule - Name) citation or a hazard's Test no longer matches the rules.
---

# Campaign rules

`campaign/Designer_Notes.md` is the rules-light system the setting is written against, and the
repository is its source. Its author changes it as play testing goes on; every change is carried
through the files below in the same pull request.

## Writing in the notes

- Keep the author's voice: plain procedural sentences of about ten words, capitalised SUCCESS,
  COMPLICATION, FAILURE and other game terms, `SUCCESS means ...` in class moves, ` - ` between a
  name and its effect, commas rather than semicolons, US spelling. Compare new lines with the
  text around them before committing.
- Reference data is a pipe table, a move's outcomes an `Outcome | Result` table, and a sequence
  numbered steps; `tools/campaign.py check` holds each table's widths.
- Each major section opens with one italic paragraph of box text straight under its heading:
  the Referee's reason for the section. `tools/campaign.py check` holds it there.
- Write only what the author has stated or approved. Text drafted to fill a gap is listed for
  them as drafted, never presented as theirs.
- Outside combat a mechanical effect is ADVANTAGE, DISADVANTAGE or a specific effect, never a
  flat bonus; only Opposed rolls take a bonus or penalty.
- Example tables are baselines a setting may replace. Features come from class playbooks and
  Rumours from setting playbooks.
- Coin is in cn and weight in wt, nowhere else.

## What depends on the notes

Check each against the change, and change what it says about the rule:

| File | What ties it to the notes |
|---|---|
| `setting/Procedures.md` | The Campaign Playbook: house rules citing the rule each adjusts, its own tables, Conditions, coin, time and the Danger die |
| `templates/setting/Procedures.md` | The Playbook's template, including the Tracker line's fixed wording |
| `setting/LocalProcedures.md` and `templates/setting/LocalProcedures.md` | Place-bound procedures, each extending one rule |
| `class/Players_Handbook.md` | The players' summary of the moves, Tests, combat, Status, Conditions and the experience table, one sheet between each `---` |
| `class/Playbook.md`, `class/*.md` | Character creation and features that name a move or Test |
| `patterns/Common_Schema.md`, `patterns/*_Schema.md` | `Damage_Type`, `Test` and a hazard's `tests` (a Lethal Test's severity) |
| `templates/region/Location.md` | The `(Test of ...)` citation forms a hazard writes |
| `setting/region/*/*.md` | Hazards' Test citations and any rule a location restates |
| `tools/validate_setting.py`, `tools/tables.py` | Rule citations, Test citations and their costs |
| `tools/campaign.py`, `tools/build_site.py` | How the notes are read, checked and shown |
| `setting/Genre.md`, `setting/Brief.md` | The setting's Lethality and procedures answers |

Find the rest with `grep -rn "(Rule: <Name>)"` for the rule's name and a search for its key
words, such as `Danger die` or `Test of Constitution`.

A heading's text is its rule name, so renaming or moving a heading breaks every `(Rule: Name)`
that cites it: change those citations in the same commit.

## Checks

```
python3 tools/campaign.py check
python3 tools/validate_setting.py
python3 tools/build_site.py --out /tmp/site
```

All three pass before the change is pushed. Record a rule the author settles in conversation in
project memory as well as the notes.
