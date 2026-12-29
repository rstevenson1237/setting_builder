# Goods.md

## Purpose
What each region grows, gathers or makes: the trade of the towns, and what a party forages, sells and brews.

## Context
```kdl
template scope="setting" writes="setting/Goods.md" shape="Goods"
read "setting/Procedures.md" part="House Rules, Conditions, Coin and Prices"
read "setting/Setting.md"
read "setting/Language.md" part="roots and Coined here"
read "setting/Magic.md" part="titles"
read "setting/region/Regions.md"
read naming="Goods" once="written"
field "Goods.From" from="Region.name, Seed.terrain"
field "Goods.Form" from="Language.Coined here"
field "Goods.Value" from="BRIEF:Goods.forage"
field "Goods.Description" sentences="1-3"
```

## Instructions
Write each people's goods with the peoples, and each region's when the region is laid out: the `goods` line of
its rating in `setting/BRIEF.md` says how many. A good a table names and this file lacks is written then.

A Description says plainly what the good is, then what a party can use it for or what goes wrong with it.

A good is one only its region has, or has best: anything found everywhere is on `setting/Procedures.md`'s list or nowhere. A
forage grows on ground its region has. What it `Brews` works once, does less than the Magic table's like, and names a
Condition, a roll or a length of time from `setting/Procedures.md`; a forage that brews nothing is worth eating or selling.
