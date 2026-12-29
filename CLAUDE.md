# CLAUDE.md

Loaded on every request; it holds only what must be re-checked each time.

- At every generation step, re-read the step's slice of `setting/BRIEF.md`: `python3 tools/validate_setting.py --brief setting|REGION`.
- Every framework file is the minimal set. After writing one, review it: state it more
  simply and more generally where possible, and cut any line that records work trajectory,
  restates what is true elsewhere, or enforces an edge case as the general rule. Decisions
  and their reasons belong in git history.
- Extend `tools/validate_setting.py` alongside any new artifact type or template rule.
- A change to `campaign/` follows the `campaign-rules` skill, which lists what must change with it.
- Maps are designed in OSR VTT, approved by the user and kept in `setting/maps/`, never edited here: the `setting-maps`
  skill says how.

## Style tests

Every line of setting content passes these tests; they outrank every template and schema.

- **It reads like a rule book, not a novel.** Short sentences, common words, the present tense. A referee who has read
  nothing else understands it at first reading: it says who does what, and says outright what a detail means. No hints,
  riddles or figures of speech.
- **Facts are short phrases.** The thing first, then what it does, with no opening "It is" or "He has": "Lairs on hilltops
  and crags, hunting people for food." A table row is `Name - one line`. "May" leaves the referee room for a ruling.
  Read-aloud text, secrets and what they mean stay in full sentences.
- **It reaches the players.** A setting fact becomes something players can see, hear, be told, pick up or decide about; a
  referee instruction changes how something is run. Anything else is cut.
- **It can be acted on.** A fact names what a party can do about it, and where.
- **It leaves the decision to the players.** State what is true and visible - never what the party will conclude, what
  they should do, or how events will resolve. The referee is told every secret and what it means.
- **It is said once**, at the highest level where it is true.

The genre's conventions are free to use: a familiar shape costs a few words, and the detail saved goes to what makes this
instance its own.
