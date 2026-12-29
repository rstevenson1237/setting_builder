# Setting.md

## Purpose
Defines the setting's name, its tag line and a short referee-facing outline - the
foundation every other document builds on.

## Context
```kdl
template scope="setting" writes="setting/Setting.md"
format {
  line name pattern="[Setting Name]"
  line form pattern="Form: [Place_Form]"
  line tagline pattern="[Tag line]" hint="one phrase, the setting one step past its name"
  line calendar pattern="Calendar: [Calendar]" hint="how long a month is, the day play begins, and the days of the new moon, the full moon and the month's end"
  line outline pattern="*[Setting Outline]*" hint="three to five short sentences: where a party starts, what is wrong, and what it can meet"
}
```

## Instructions
A `tongue` name is recorded first in `setting/Language.md`.
