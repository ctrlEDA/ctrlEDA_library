# The pack DIL (`packs/DIL`)

```
tools/dil/add_dil.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/own_packs.py <version> https://raw.githubusercontent.com/ctrlEDA/ctrlEDA_library/main/packs
```

| Library | Holds |
| --- | --- |
| `Hybrid_DIL` | the board of a hybrid module: the pads at its two edges for the lead frames BA3500, BA3501, BA3502 and BA3760 of Batten & Allen (F type) |
| `Hybrid_DIL_Case` | the finished module as a case, for the board that carries it |
| `Package_DIP_THT` | DIP and side-brazed CERDIP, also with long pads (KiCad) |
| `Package_DIP_SMD` | DIP with the leads bent for SMD (KiCad) |

The modules: DIL-6 to 28 with rows 7.62 mm apart, DIL-22 and 24 with 10.16 mm, DIL-24, 28, 32, 36, 40, 42, 48 and 64 with 15.24 mm, DIL-64 with 22.86 mm.

## Making a module

1. Choose the lead frame by the thickness of the board and set that thickness in the board:

   | Lead frame | Board | It takes | Smallest order (catalogue of 2021) |
   | --- | --- | --- | --- |
   | BA3500 | 0.6 mm | 0.62 to 0.70 mm | 1 reel, 50,000 leads |
   | BA3501 | 0.8 mm | 0.79 to 0.87 mm | 1 reel, 50,000 leads |
   | BA3502 | 1.0 mm | 1.00 to 1.08 mm | 1 reel, 50,000 leads |
   | BA3760 | 1.6 mm | 1.52 to 1.65 mm | 500,000 leads |

   The thickness is that with copper and solder mask. The usual tolerance of a board is 10 %, more than the lead frame takes: ask the maker of the board, and try it with samples.
2. Make the board as large as the description of the part says (DIL-16: 7.3 x 20.12 mm) and place the part in its middle. The same rectangle is drawn on the layer of drawings.
3. The parts of the module go between the two rows of pads, on both sides of the board.

The pads have no solder paste: a bump of solder would not let the clip on. The lead frame is clipped on after the reflow and soldered by hand, by dipping or selectively. Then the carrier strips are cut or broken off and the leads are cut to length.

## Where the numbers come from

- From the catalogue: pitch 2.54, material 0.25, the wide part of the lead 1.4, the lead 0.5, the finger 0.6 wide and 1.25 long, stand-off 2.00.
- **Chosen here, not from the catalogue** (it gives no land pattern): the pads of 1.6 x 1.2 mm, 0.3 mm from the edge, the plated hole of 0.3 mm in the middle of each, 3.3 mm of lead under the stand-off, and the size of the board. Its width is the distance of the rows less the thickness of one lead and 0.07 mm; its length is 2.54 mm for a pair of leads less 0.2 mm, so that modules fit one behind another.
- The shape of the bent fingers and of the ceramic cases is drawn approximately.

Nothing here has been tried on a real board. Order samples and make one module before a series.
