# Intake - the map tools in house

## The request, verbatim

> I'd like to make and execute a plan to pull in all needed tools from artgen and directly integrate into our
> setting_builder code base. Cut down anything not being used, optimize for our direct needs. Each module should have assets
> and levers stored as user editable kdl, similar to our current technique. Each module should be phrased as a contract
> based around "what it needs to do" rather than "how it needs to do it". Once complete in setting_builder, phase 2 would
> work to merge that into osr-vtt.
>
> This would completely sunset our reliance on the outside artgen module and do all tooling and assets in house.

## How it is read

| Clause | Read as |
|---|---|
| "all needed tools" | What a setting's maps, ground, checks and pictures ask for, taken from every ask the three current settings make. |
| "cut down anything not being used" | A field, kind, symbol or command no tool, template or setting can reach is gone, and so are the installed skills and commands. |
| "levers stored as user editable kdl" | Each module's `levers.kdl` and `look.kdl`, in the KDL `tools/kdl.py` reads. |
| "a contract" | Each module's `Contract.md`: given, asked, owes. The Python tools rely on nothing else. |
| maps already approved | No current map moves: same rooms, ground, streets and homes. |

## Phases

1. `tools/atlas/` replaces `tools/artgen/` here.
2. osr-vtt takes the modules: `spec.md`.
