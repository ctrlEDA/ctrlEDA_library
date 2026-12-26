# Parts of the pack Common (`packs/Common`)

`add_parts.py` adds parts to the libraries of the pack: the symbol, the footprint and the 3D model, with the manufacturer, the part number, a description and a link to the datasheet. A part of the same name is replaced, so the script can be run again.

```
tools/common/add_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/own_packs.py <version> https://raw.githubusercontent.com/ctrlEDA/ctrlEDA_library/main/packs
```

A new part is one entry in `SYMBOLS`: `box()` draws a rectangle with pins, `like()` takes the drawing of a part that is there. A footprint of KiCad goes to `FOOTPRINTS`, a missing 3D model of a footprint to `MODELS`.

| File in `models` | What it is |
| --- | --- |
| `*.txt` | simplified shapes made of boxes and pins for `tools/ipm/gen3d.cpp`, for parts without a model of the manufacturer (Silvertel Ag99xxLP, crystal 3215) |
| `*.step` | from KiCad, https://github.com/KiCad/kicad-packages3D, CC-BY-SA 4.0 with the design exception |

Verify the pins and the land pattern of a part against the datasheet before a board is made.
