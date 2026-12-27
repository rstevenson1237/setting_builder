# Template Schema

Every generation template's Context, and `STEPS.md`: one ```kdl fence each of the nodes below, a template's under
`## Context`, written in `patterns/Common_Schema.md`'s values and these. A node's `arg=`
names the member its line opens with; every other member is a property. A review template
(step 5) reads what it judges, so its Context stays prose.

```kdl
// -- Every template reads these, so none lists them.
enum Standing "setting/BRIEF.md" "patterns/Common_Schema.md"

value path                  // a repository path; a bracketed name such as [Region Code] stands for each one
value step                  // a step's id, as 4a: its phase's number, then its letter in the order the steps stand
value length                // N exactly, N-M, N+ at least, or -M at most
value source                // a table, node or member (Truths.Truth, Encounter, Dressing.mark); a file
                            // the template reads; or BRIEF:[name], a setting/BRIEF.md line by name, then
                            // .[property] for one of its properties
enum Scope setting "[Region Code]"
enum Shape gazetteer seed brief tables  // or a Setting_Schema.md table
enum Run "--location" "--pending" "--brief" "--read-set" "--skeleton"   // tools/validate_setting.py's reports
enum Once written                               // read only once it exists

node fence {                // a template's Context
  one-of template read run field format cite
}
node template {             // the fence's first line, and its only one
  scope Scope
  writes path               // space-separated
  shape Shape list opt      // what the schema draws as the step's skeleton; with none, its format
}
node read arg=path {
  path path opt             // a file
  part text opt             // the part of it read
  once Once opt
  naming string opt         // in place of a path: a Setting_Schema.md table, read as the region entries naming its entries
}
node run arg=flag {
  flag Run                  // then its arguments
  once Once opt
}
node field arg=name {       // one field: what it pulls from and how long it runs
  name source               // Table.Field, Node.member, or a node or brief field
  from source list opt      // where it pulls from; with none, the writer authors it
  words length opt
  sentences length opt
  items length opt          // a list's `- ` items
}

// -- A file no schema table shapes, or what a shaped one opens with before its entries, in
//    order. A pattern is the line as written: each [name] is a field, the rest literal.
enum Count one optional many
node format {
  one-of line section table
}
node line arg=name {
  name gloss
  pattern string
  count Count opt           // one, unless it says otherwise
  out Out opt               // how the site and PDF set it, where not as written
  hint text opt             // what the skeleton says its last field holds
}
node section arg=name {     // a `## [name]` section
  name gloss
  out Out opt               // prose, unless it says otherwise; a table is d6 rows 1 to 6
  head gloss opt            // a table's result column
  item string opt           // a bullets section's item, as a pattern
  each source opt           // a `### ` table for each item BRIEF:[name].[property] lists
  when source opt           // present only where BRIEF:[name].[property] is set and not 0
  one-of line               // a line its body holds, among whatever else it says
}
node table {                // a table copied as written
  head string list
  one-of row
}
node row arg=cells {
  cells text                // its cells, one argument each
}

// -- STEPS.md's fence: the build, its phases and steps in the order they stand.
enum Approver user
node build {
  one-of phase
}
node phase arg=title {      // its steps' ids open with its number, counted from 1
  title text
  each text opt             // as a step's
  one-of command loop step
}
node loop {                 // its steps, in order, again until this is so
  until text
  one-of step
}
node step arg=id {
  id step
  template path list opt    // under templates/: what the step follows, and by its `writes` what it writes
  skill string opt          // a skill in .claude/skills/ it follows
  each text opt             // done once for each of these; with none, as its phase is
  approve Approver opt      // it waits for their word before the next step
  one-of does command
}
node does arg=text {        // what the step does that its templates do not say
  text text
}
node command arg=line {
  line string
  for text opt              // what it is run for
}

// -- A citation another file's text carries, beyond a Setting_Schema.md table's cite=.
node cite arg=name {
  name gloss
  form string               // as a pattern
  example string            // one written out, which the form and the tool reading it both match
  note text opt
}
```
