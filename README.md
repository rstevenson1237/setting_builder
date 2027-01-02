# Setting Builder

A plain-text framework for authoring OSR (Old-School Renaissance) adventure settings as
markdown and the maps drawn from it. All "development" here is content generation
following the templates and workflow below.

This file is a map: where things live and what each part does. It is not a reference for
how any of them work. To understand a system, read the system - the authorities below are
current by construction, and any summary of them here would not be.

## Authorities

Read these rather than a description of them.

- `setting/BRIEF.md` and `setting/MAPS.md` - what this setting is configured by, edited directly by
  the user; a request in the user's own prompt carries the same weight. Each starts as a copy of its template's defaults
  (`python3 tools/templates.py start`), and the template says what every option takes.
  - `BRIEF.md` - one KDL block: every count, mix and rate the build is built to, the genre every step
    keeps to, then the setting's outline and one node per region. Templates and schemas set none of their own. A step reads only its scope's slice; it never overrides a
    schema's rules or `CLAUDE.md`'s style tests.
  - `MAPS.md` - the map configuration: the sheets, the ground a square covers on each kind of map, which maps the site and PDF show, and the looks.
  - `BRIEF.md` and `MAPS.md` are in capitals to mark the low-level levers, built first; everything else is built to them.
- `STEPS.md` - the build, as one KDL block: its steps in order, each naming the templates it follows. An id
  gives a step's place, so a step added in the middle renumbers those after it and every citation of them; the validator
  holds the order, and each citation to a step that exists.
- `campaign/` - the rules the setting is written against, as their author wrote them: a setting
  file cites a rule there as `(Rule: Name)` rather than restating it, and the validator holds
  each citation to a heading. The repository is its source; a change to it follows the
  `campaign-rules` skill, which keeps everything that depends on it in step.
- `class/` - the class playbooks: one Markdown file a class holding what only its booklet says,
  `Playbook.md` the sections every booklet shares and `Players_Handbook.md` the sheets every
  booklet ends with. `Gear.md` says how the web character sheet packs their gear. The site sets each class as its printed booklet; `tools/playbooks.py` says
  how a file is written.
- `setting/Procedures.md` - the setting's Campaign Playbook: what the rules in `campaign/` leave to a setting, and its house rules, each citing the rule it fills or adjusts as `(Rule: Name)`. A procedure that belongs to a place is a `setting/LocalProcedures.md` entry, which extends one rule.
- `CLAUDE.md` - always loaded as system context; the rules needing active re-checking on
  every request, with the style tests every line at every level must pass.

## Directories

- `templates/` - one template per artifact type, each structured **Purpose / Context /
  Instructions**, in folders `setting/` and `region/`, plus `checks/` for the judgement
  checks, whose `## Template` is the checklist each fills; a file the setting is configured by has one too, holding its defaults. A template is cited by its path,
  folder included. A template's Context is a KDL fence naming exactly what it reads, down to
  the members a field reads, and the `format` of a file no schema shapes; don't pull in more
  than it names. `Template_Schema.md` defines that fence, and `STEPS.md`'s.
- `patterns/` - the KDL schemas, mirroring `setting/`: `Common_Schema.md` (the value
  types every field is written in), `Setting_Schema.md` (every setting file's fields),
  `Region_Schema.md` (each rating's region `seed`, `brief` and `drawn`), and one per rating
  (`Safe_Schema.md`, `Wild_Schema.md`, `Dangerous_Schema.md`) defining its location tables
  and every node they hold, shared with no other rating.
- `setting/` - the whole of one setting: the two files it is configured by, then what is generated from them, mirroring the template set in the order STEPS.md lays
  out: setting-level artifacts, Treasure Tables I-V, the two living artifacts
  (`Procedures.md`, `Language.md`), the registries (`Peoples.md`, `Goods.md`, `Lore.md`, `Keys.md`, `Quests.md`,
  `NamedCreatures.md`, `UniqueTreasures.md`, `LocalProcedures.md`), and `region/`, holding the Regional Gazetteer
  and one folder per region.
- `setting/region/[Code]/` - one region: its seed, `Seed.md`, the table files its rating's
  schema names, and one `[LocationCode].md` per location, written from the tables. Its
  brief sits beside it at `setting/region/[Code].md`, written last.
- `setting/maps/` - each finished map, designed in OSR VTT and approved, beside the `.kdl` saying what it had to provide, and the `.board` a sheet was copied from.
- `setting/ideas/` - what the setting may draw on and has not used yet. A step takes from it by hand; the site and PDF never show it.
- `setting/checks/` - output of the judgement checks (STEPS.md step 5): non-mechanical
  review passes `tools/validate_setting.py` can't do, following the checklist format in
  the matching `templates/checks/*_Judgement_Check.md`. Nested under `setting/` so wiping the
  setting for a new build takes its judgement checks with it, rather than leaving them
  behind to bias the next one.
- `.claude/` - Claude Code settings, skills and commands: `setting-maps` and `campaign-rules`.
- `archive/` - the previous location-level patterns, templates and tools, the `layouts/` drawn for the
  retired layout engine, `briefs/` of settings not in `setting/`, and closed `plans/`, held for review against this build. Read by no step.
- `plans/` - proposals for framework changes not yet made: one folder per change, holding
  its `intake.md`, `spec.md` and `implementation.md`. Read by no step.
- `tools/` - exactly what content generation needs and nothing else. Stdlib-only Python, no
  package manager, no test framework beyond running these against the content.
  - `campaign.py` - imports and checks `campaign/`, and reads it for the site.
  - `playbooks.py` - checks `class/` and sets each class playbook as its booklet's sheets for the site.
  - `validate_setting.py` - structural linter, run in CI on every pull request.
  - `build_site.py` / `build_pdf.py` - render `setting/` into a website and a PDF, with no
    separate copy to keep in sync. Every setting table is read and drawn through
    `Setting_Schema.md`, so a table or field added there reaches both outputs unedited;
    `--check` fails a build that leaves any of it out. On the site a citation opens its entry in a box, and an inhabitant's name opens theirs. The site header's Roll button opens a
    3D dice overlay (`site_assets/dice-overlay.js`, on `dice.js`; three.js and cannon load from
    a CDN on first use). The buttons beside it turn the dice over to the time and the timers (`site_assets/time.js`): days, watches
    and turns by the party's region, and the Difficulty, Danger, Encounter, Events and Weather rolls. "Move the party here" on a region's page says where the party is. The Referee pages - the Campaign Log, the Party's character sheets, the screen that creates each character from its
    class playbook, the Treasure page, where treasure and keys taken from a citation on any page is
    shared out onto those sheets, the Hirelings page, where recruits and hirelings are sought, hired and paid, the marks that strike through
    lore found and creatures vanquished, and the notes at the foot of each location - are drawn by `site_assets/referee.js` and kept in the browser's
    localStorage, where OSR VTT shares the party and the clock. The Table button on every page goes to OSR VTT, in a tab of its own, with every map of the book. The Party page can keep the campaign in the cloud instead: a room of OSR VTT's,
    where each player opens their own sheet (`player.html`), the table shows the same characters and clock, and the referee has the records on every device.
    The Party page shares the sheets alone. The Campaign Log sets up the table too. Players join either by one link, to their sheets, and dice and time then go on at the table.
    `site_assets/osr-cloud.mjs`, built by OSR VTT (`npm run build:cloud` there) and never edited here, does the talking. `build_pdf.py` also prints each class's
    whole playbook, `class/<class>.pdf`, with headless Chrome.
  - `tabletop.py` - each region's maps, with its locations keyed, as the file [osr-vtt](https://github.com/rstevenson1237/osr-vtt)
    reads: `tabletop/[Code].json` on the site. It hides the mark of a secret way, and on maps of towns and open country it marks the lairs, ruins, and hidden and secret
    places. Players see each once the referee shows it. `tabletop/index.json`, written by `build_site.py`, lists every map, and marks those in `hexes`.
  - `site_common.py` - the schema-driven readers and renderers shared by the two builders.
  - `metrics.py` - what the framework costs and how the corpus reads, counted. Judges
    nothing; the thresholds are the validator's.
  - `mapfile.py` - the finished maps: writes the brief each is designed to, takes an approved one in, and holds it to the tables. `osr-map.mjs`, built by OSR VTT, draws one and reads it in words.
  - `hexboard.py` - copies a printed hex board as a sheet, from a reading of it hex by hex (`setting/maps/[Sheet].board`), for a setting on an existing map. No step runs it.
  - `chrome.py` - headless Chrome, for the booklets' PDFs.
  - `section.py` - the setting from the side, drawn from the finished maps, which the site's home page and the PDF embed where `MAPS.md` shows its `elevation`.
  - `maps.py` - where each place lies on the finished maps and how a way between two runs, and `draw`, the pictures the site and PDF embed.
  - `kdl.py` - the KDL subset the location tables are written in.
  - `tables.py` - reads every region's tables and checks them against its rating's schema.
  - `templates.py` - reads each template's Context fence: what a step reads and the shape of what it writes. `start` configures a new setting from its templates.
  - `schema_graph.py` - reads `patterns/` and `templates/Template_Schema.md` as a graph of definitions, each name on a line resolved to the definition it names; `patterns.html` is drawn from it.

## Commands

```sh
python3 tools/templates.py start            # a new setting: BRIEF.md and MAPS.md from their templates' defaults
python3 tools/validate_setting.py           # structural lint
python3 tools/validate_setting.py --pending [REGION]    # what each step still owes
python3 tools/validate_setting.py --location CODE       # one location's entries, and those naming it
python3 tools/validate_setting.py --read-set [STEP]     # what a step reads, per its templates' fences
python3 tools/validate_setting.py --skeleton STEP [REGION]   # the shape of what a step writes
python3 tools/validate_setting.py --brief setting|REGION # setting/BRIEF.md as a setting or region step reads it
python3 tools/section.py --out F.svg        # the setting from the side: every level floor to roof, every way between two
python3 tools/mapfile.py brief MAP          # what a map must provide, for whoever designs it
python3 tools/mapfile.py approve FILE       # take in a map the user approved
python3 tools/mapfile.py refresh            # make every map's words anew after a new osr-map.mjs
node tools/osr-map.mjs read setting/maps/[Map].json [CODE]   # a finished map in words: a place's size, doors, contents and views
python3 tools/metrics.py                    # corpus, tells, budget and read-set report
python3 tools/metrics.py --tells [PATH]     # every tell hit, listed, over any markdown
python3 tools/metrics.py --carry [CODE]     # the table words each write-up carries and drops
python3 tools/build_site.py --out _site     # static site, including patterns.html
python3 tools/build_site.py --out _site --check   # ...and fail if the site omits anything setting/ holds
python3 tools/build_pdf.py --check          # the same for the PDF, without WeasyPrint
python3 -m http.server -d _site             # preview it locally
pip install -r tools/requirements-pdf.txt   # WeasyPrint, for the PDF only
python3 tools/build_pdf.py                  # single print-formatted PDF
```

`build_site.py` also renders `patterns.html`, a Schema Reference built from the schemas
rather than `setting/`, so it builds against an empty setting. It is a graph of every
definition - types, enums, tables, nodes, folders, regions, and each template with what it
reads and each field's source and output - beside the entry for the one selected: a line
in an entry opens the definition it names, a hovered name shows it, and Up and Back move
through what was opened.

## CI and deployment

- `.github/workflows/validate.yml` - runs the validator and both `--check`s on every pull
  request and every push to `main`.
- `.github/workflows/pages.yml` - builds the site and the PDF and deploys both to GitHub
  Pages on every push to `main` touching `setting/` or the generators, or on manual
  dispatch. This needs a one-time repository setting: **Settings -> Pages -> Source:
  GitHub Actions**.
