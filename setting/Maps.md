# Maps

This setting's maps: the sheets, what the site and PDF show, and how they are drawn.
`templates/setting/Maps.md` says what each line takes.

```kdl
maps {
  origin Island
  sheet Island square="1 miles" extent="24 by 54 miles" regions="A B C D E F G" land=island
  show sheets=regions wild=yes elevation=no
  climate snow=no desert=no moisture=0.7 roughness=0.4 relief=0.5
  look dungeon hatch=none rock=solid wall=1.5 numbers=plain doors=bar rock-color="#a9824c" floor="#f6ecd6" ink="#3a2a18" grid="#c9b48c" wall-color="#3a2a18"
  look settlement theme=color
  look terrain theme=color
}
```
