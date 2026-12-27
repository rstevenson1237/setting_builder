# Maps

This setting's maps: the sheets, what the site and PDF show, and how they are drawn.
`templates/setting/MAPS.md` says what each line takes.

```kdl
maps {
  sheet Country square="5 miles" extent="190 by 170 miles" regions="A AA AB B C D E F G H I J K L M N O P Q R S T U V W X Y Z"
  scale dungeon="10 feet" settlement="10 feet" region=sheet
  show sheets=regions wild=yes elevation=no
  look dungeon hatch=band rock=hatch squares=sheet wall=2 floor="#ffffff" ink="#000000" grid="#a9b8c4"   // black and white on graph paper
  look terrain hexes=yes
}
```
