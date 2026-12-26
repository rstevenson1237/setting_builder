# Maps

This setting's maps: the sheets, what the site and PDF show, and how they are drawn.
`templates/setting/Maps.md` says what each line takes.

```kdl
maps {
  origin Island
  sheet Island square="1 miles" extent="24 by 54 miles" regions="A B C D E F G"
  scale dungeon="10 feet" settlement="10 feet" region="0.5 miles"
  show sheets=regions wild=yes elevation=no
  look dungeon hatch=band rock=hatch squares=sheet wall=2 floor="#ffffff" ink="#000000" grid="#a9b8c4"
}
```
