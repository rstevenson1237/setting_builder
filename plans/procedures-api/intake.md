# Intake - the setting written against the campaign rules

## The request, verbatim

> Next work is to reset against our outside procedures. Look for commit b85bdd0a12d219febb3a2104ca1c3646cd79bef0 and
> the introduction of the procedures/localprocedures files. These are the design notes for a rules light system that
> is what the setting is meant to build against. We can treat these rules as an API that the setting calls against.
> I'm uploading the notes as an .MD, please note the tiered bullet points. I'm open to proposals to changing the
> organizational format for something easier to parse and maintain in git but the text should remain exact as what
> is presented, edits in base can come later. We should compare against the initial iteration of procedures to see
> what direction that file should go in. Add as a sidebar option on the generated site and store in the folder campaign/

## How it is read

| Clause | Read as |
|---|---|
| "treat these rules as an API that the setting calls against" | `campaign/Designer_Notes.md` is the base. A setting file names a rule, move or table in it rather than restating it, and fills only the slots the notes leave to a setting. |
| "the text should remain exact ... edits in base can come later" | The notes are stored word for word, tiers kept; only the export's Markdown escapes, trailing spaces and bold headings go. Typos and gaps stay. Where the setting and the notes disagree, this plan lists it and changes neither. |
| "compare against the initial iteration of procedures" | `setting/Procedures.md` and `setting/LocalProcedures.md` as b85bdd0 wrote them, set beside the notes and beside the file now. |

## What is done in this change

- `campaign/Designer_Notes.md` - the notes, imported by `tools/campaign.py import <export.md>`, which refuses to write if any line's words or tier would change. A new export of the notes is imported the same way, and its diff is the base's edit.
- `tools/campaign.py check`, run by the validator - the file is in its stored form and no bullet is tiered under nothing.
- The site's sidebar has a **Campaign** group: a page per chapter, each heading an anchor (`campaign/player-procedures.html#careful-movement`), every heading in the search.

Nothing in `setting/`, `patterns/`, `templates/` or `setting/Brief.md` changes until a proposal below is ticked.

## Where b85bdd0 and the notes already agree

b85bdd0 already wrote `Procedures.md` as "what the ruleset leaves to a setting". These match the notes:

| Procedures.md (b85bdd0) | Notes |
|---|---|
| Ruleset: three Action Dice, the Difficulty die, 1 / 2-3 / 4+ | Introduction > Dice Resolution |
| Forced Dangers: a trigger, a Test, a count, a penalty | For the Referee > Forced Danger |
| Time and Distance by rating | Introduction > Regional Modes of Play, word for word |
| Coin: cn, untracked copper, 3% exchange, 100 coins a slot | Character Framework > Value, Encumbrance |
| Weather table rows | Tracking Time > Weather Table's example, near word for word |
| Encounter distance, 1 instant surprise to 6 signs only | Tracking Time > Encounter Table |
| The six Danger bands | Tracking Time > Danger Table's example, word for word |
| Carousing as a d6 of effects | Downtime - Carousing rolls "from table" |
| Local Procedures `Extends: Opposed roll`, `Forage or Hunt` | Dice Resolution, Wild Regions > Forage or Hunt |

The schema agrees too: `Bestiary_Type` is the notes' eleven Creature Types; AD is d6 with a bonus of -2 to +6; `Relation` is the notes' five faction levels and dice; Treasure Tables I-V are the notes' Treasure Types.

## Where they disagree

| Topic | Notes | b85bdd0 | Now |
|---|---|---|---|
| SAFE time | Days | days | "watches" |
| WILD pace | Navigate: 3 miles an hour | 8 / 4 / 2 miles a watch | 4 / 2 / 1 miles a watch |
| Hireling wages | Porter 1, Torchbearer 10, Driver 3, Mercenary 10 / 50 cn a day | 10, 15, 30, 30 / 150 | 10, 15, -, 30 / 60 |
| Wound types | Piercing, Crushing, Poison, Fire, Frost, Blast | Piercing, Crushing, Poison | adds Fire, Exposure, Suffocation; no Frost or Blast |
| Test results | Constitution: COMPLICATION a Wound, FAILURE a Wound rolled at Disadvantage; Fate: COMPLICATION loses the Skill die | "one failed Test costs a Wound" | same |
| Test count | "a number of successes required" | Nuisance 1, Damaging 2, Lethal 3 | same |
| Weather | 4+ calm; 1 next roll at Disadvantage; lasts as many days as the roll | no duration | 1 halves travel, 4 imposes Disadvantage |
| Danger die | resets to 6 at 1 and on leaving the region | not stated | not stated |
| Encounter trigger | each FAILURE on the Difficulty die | not stated | a 1 on the Difficulty die (the same) |

The setting also adds rules the notes do not hold: numbers appearing for a party of five, light in turns, the Tracker line, Lethal Poison as save-or-die, Exposure and Suffocation, and the Conditions Burning, Exposed, Parched and Lost. The notes invite house rules, so these are not wrong; they are unmarked.

Three things in the notes would trip an API: `Rest` is a move in all three ratings, so a citation needs its rating; the downtime moves price in `sp` while the rest of the notes use `cn`; and `Camaradarie` heads the move that Make Camp calls Camaraderie. These are the base's to fix.

## Proposals

- [x] **P1. Procedures.md becomes the setting's Campaign Playbook.** The notes' OUTCOME step names a "Campaign Playbook" and Campaign World asks for "clarifications and adjustments". Procedures.md drops its Ruleset section and every line that restates the notes, and keeps only the slots the notes leave open: the Wound tables, the Madness table, the Conditions, the prices and wages, the Weather, Events, Encounter-distance and Danger rows, and the Carousing table.
- [ ] **P2. House rules are marked.** Every rule the setting adds or changes sits in a `## House Rules` section, each naming the notes' heading it adjusts. The validator warns on a rule outside it that contradicts the notes.
- [x] **P3. Citations are checked against the notes.** A Local Procedure's `Extends` and any move a setting file names (Strike Blows, Chase or Flee, Search) must be a heading in `campaign/`; `Rest` is cited with its rating. Thirteen of the notes' moves are named in `setting/` today.
- [x] **P4. Reconcile the table above, notes first.** SAFE time back to days, WILD pace from 3 miles an hour, the notes' Test results, and the Weather and Danger-die rules, unless you keep a difference as a house rule under P2. Wages and Wound types are your call: the notes' wages are examples, and Frost and Blast may simply not suit a jungle.
- [x] **P5. Fill what the notes ask for and the setting lacks.** XP from coin spent on downtime, the downtime costs (Training, Research, Philanthropy), tithes and monthly upkeep, and the Encumbrance slots, each cited rather than restated.

## Decided

P1, P3 and P5 approved as written. P2 is folded into P1: a setting-wide house rule sits in
Procedures.md's `## House Rules`, citing the rule it adjusts; a Local Procedure stays a
place's. P4, as decided:

- SAFE time is days; only the weekly Events roll keeps it.
- WILD pace is Navigate's 3 miles an hour; slower ground is the region's lower Difficulty die
  and its FAILUREs and COMPLICATIONs, so the regions' per-terrain paces are gone. Boats keep
  their own pace, a house rule.
- Hireling wages are the notes', whose coinage runs about five times traditional D&D's.
- Wound types: all six of the notes', and Exposure and Suffocation as house rules.
- Test results follow the notes. A hazard's damage sets its Test: Nuisance a Test of Fate
  for a Condition, Damaging a Test of Constitution or Sanity for a Condition, Lethal one or
  more Tests of Constitution for a Wound or of Sanity for a Madness.
- Weather follows the notes' bands and duration, with the setting's own rows.
- The Danger die and the Encounter trigger follow the notes.
