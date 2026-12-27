# Procedures.md

## Purpose
The setting's Campaign Playbook: what the rules in `campaign/` leave to a setting, filled
in once for the whole setting, and every house rule that adds to or changes them. It cites
a rule as `(Rule: Name)` and restates none of it, and holds nothing that belongs to one
place; those are `setting/LocalProcedures.md`'s. Seeded with working defaults, tailored once
the setting is written, and extended only if generated content turned out to need
something the seed did not cover.

## Context
```kdl
template scope="setting" writes="setting/Procedures.md"
read "campaign/Designer_Notes.md"
read "setting/Setting.md" once="written"
read "setting/Truths.md" once="written"
cite Rule form="(Rule: [Name])" example="(Rule: Forced Danger)" note="a heading of campaign/'s rules; a name two headings share takes the first word of its parent's, as Wild Rest"
format {
  line title pattern="Campaign Playbook of [Setting Name]"
  section "House Rules" out="bullets" item="**[Name]** - [rule] (Rule: [Adjusts])."
  section Wounds out="table" head="Wound" each="BRIEF:Procedures.wounds"
  section Madness out="table" head="Madness" when="BRIEF:Procedures.madness"
  section Conditions out="bullets" item="**[Name]** - [effect]; [duration]"
  section "Coin and Prices"
  section "Downtime and Upkeep" out="bullets" item="**[Name]** - [cost] (Rule: [Move])."
  section "Time and Distance" {
    line tracker pattern="- **Tracker** - a DANGEROUS turn is [minutes] minutes, [turns] to an hour; a torch lasts [torch] turns and a lantern's oil [lantern]; Difficulty is rolled each turn on the region's die, and each FAILURE advances the Danger die one face toward 1 (Rule: Danger Table)."
  }
  section Weather out="table" head="Weather"
  section Encounters out="table" head="Distance"
  section Carousing out="table" head="Effect"
}
```

## Instructions
- **House Rules** - each rule the setting adds to the notes or changes in them, citing the
  rule it adjusts. The first is how a hazard's `Damage_Type` sets its Test and cost:
  Nuisance a Test of Fate for a Condition; Damaging a Test of Constitution or Sanity for a
  Condition, with what each result costs; Lethal a Test of a severity of one to three, its `tests`,
  of Constitution for a Wound or of Sanity for a Madness. `setting/BRIEF.md`'s `lethality` is a
  house rule a hazard can cite: what a failed Lethal Test costs a first-level character.
  Where the setting has Goods, two more say what Forage or Hunt finds and how a good is brewed.
- **Wounds** - a d6 table for each Type, the effect plain enough to apply without looking
  anything up.
- **Madness** - a Test of Sanity is cited only where it exists.
- **Conditions** - every Condition a Test or a Wound row names.
- **Coin and Prices** - each coin the setting knows besides cn and its ratio to cn, and the
  fees for changing coin and reselling goods at `setting/BRIEF.md`'s `exchange` and `resale`. Then
  the ordinary goods and services a Purchase prices against, in cn and wt, and a
  hireling's wage by the day, the notes' where they give one.
- **Downtime and Upkeep** - what each downtime move, a month's upkeep and the tithes the
  setting's factions expect cost here, in cn.
- **Time and Distance** - each rating's time and distance as the rules give them, and what
  the setting adds: a party's pace on its roads and waters; its Tracker line gives a
  DANGEROUS turn and how long a light lasts, which the PDF's turn tracker is drawn from.
- **Weather** - the rules' bands, rows as `setting/BRIEF.md`'s `weather` writes them.
- **Encounters** - the distance rows, 1 an instant surprise to 6 signs or tracks only, and
  the six Danger bands, 6 to 1, each in a line a region's Brief can instance.
- **Carousing** - spread as `setting/BRIEF.md`'s `carousing` sets.
