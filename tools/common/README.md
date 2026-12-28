# Parts of the pack Common (`packs/Common`)

`add_parts.py` adds parts to the libraries of the pack: the symbol, the footprint and the 3D model, with the manufacturer, the part number, a description and a link to the datasheet. A part of the same name is replaced, so the script can be run again.

```
tools/common/add_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_sensor_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_greenpak.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_cpld.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_tpld.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_fpga.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_memory.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_sockets.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/add_protection.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/common/repair_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>
tools/repair_packs.py
tools/add_wurth_parts.py <ctrleda-cli> <folder of the KiCad library of Würth Elektronik>
tools/own_packs.py <version> https://raw.githubusercontent.com/ctrlEDA/ctrlEDA_library/main/packs
```

A new part is one entry in `SYMBOLS`: `box()` draws a rectangle with pins, `like()` takes the drawing of a part that is there. A footprint of KiCad goes to `FOOTPRINTS`, a missing 3D model of a footprint to `MODELS`.

`add_sensor_parts.py` adds the parts of ctrlSENSE32 and ctrlSENSE320: LM5164, LM66100, CH390H, MAX98357A, LIS3DH, LTR-303ALS-01, HLK-LD2410C and others. `add_wurth_parts.py` adds three parts to the pack Parts_Wurth: a transformer for PoE, a sunk RJ45 jack and an infrared LED.

`add_greenpak.py` adds the library `GreenPAK` of Renesas: the whole family from SLG46108 to SLG47528, with the chips for vehicles. Cases of the same name and size have different pads (four of them are an STQFN-20 of 2 x 3 mm), so every chip has the land pattern of its own datasheet. KiCad has two of these cases; `land_patterns.py` draws the other footprints and their 3D shapes from the numbers in `add_greenpak.py`.

`add_cpld.py` adds the library `Microchip_CPLD`: the ATF1504 with 64 macrocells, 5 V (AS, ASL) and 3.3 V (ASV, ASVL), in PLCC-44, PLCC-84, TQFP-44 and TQFP-100. KiCad has no 3D model of the PLCC cases (its footprints name files that do not exist), so they are drawn from the drawings 44J and 84J of the datasheet, with J leads.

`add_tpld.py` adds the library `TI_TPLD`: TPLD801, TPLD1201, TPLD1202 and TPLD2001 of Texas Instruments in all their cases (not the automotive ones, -Q1). The land patterns are those of the datasheets. The drawing RJY0020A was read as text: which pads are the short ones follows from its dimensions and the numbers of its corner pins.

`add_fpga.py` adds the library `Lattice_FPGA` with the iCE40UP5K in QFN-48 (5280 LUT, once programmable) and the LCMXO2-640HC in QFN-48 (flash inside, one 3.3 V supply, 40 I/O), the library `Gowin_FPGA` with the GW1N-1P5, which has its pins at the same places, and the GW1N-1 in the small case CS30, and the bus switch SN74CB3T16211, which puts such a chip on a 5 V bus, to the library `Logic`. The pins of the FPGA of Lattice were compared between the database of Project Trellis and a published KiCad symbol, not with the pin table of Lattice. The GW1N-2 in QN48 (6 x 6 mm, 2304 LUT, 41 I/O) has only one supply too, but its pins are elsewhere.

`add_memory.py` adds the library `Memory_SRAM` with the AS6C62256, `Memory_Flash` with the SST39SF010A, 020A and 040, `Oscillator` with one of 14 MHz, and small parts: the buffers 74LVC2G34 and 74LVC1G125 and the regulators LP5907 of 1 x 1 mm.

`add_sockets.py` adds the library `Socket`: sockets of Assmann WSW for DIP (stamped and turned contacts) and PLCC (through-hole and SMD) and the ZIF sockets Textool of 3M. The sockets with turned contacts have the 3D models of KiCad. KiCad has none for the others (what it calls `SMDSocket` is a chip), so they are drawn from the drawings of the manufacturers. The models on TraceParts are not used: its terms do not allow them to be passed on.

`add_protection.py` draws the library `Diode_TVS`: every protective diode in one style, the arrays with what is inside them, and the series SMF, SMAJ, SMBJ and SMCJ (stand-off 5 V to 170 V, SMF to 58 V, one and both directions). The voltages and the peak currents are those in the tables of Littelfuse (SMBJ: of Fairchild).

`repair_parts.py` corrects parts that came from other libraries: numbers and names of pins, cases, missing footprints and 3D models, empty texts. The part is one entry in `SYMBOLS`, `FOOTPRINTS`, `MODELS` or `TEXTS`.

`checked.json` says what the pins of a part were compared with, and the part carries it in its field `checked`: the datasheet, the table of the manufacturer or the KiCad libraries. **A part without this field was not compared with anything.** `tools/check_parts.py` looks for parts that are not whole: pins without a pad, pads without a pin, missing footprints and 3D models, empty texts.

| File in `models` | What it is |
| --- | --- |
| `*.txt` | simplified shapes made of boxes and pins for `tools/ipm/gen3d.cpp`, for parts without a model of the manufacturer (Silvertel Ag99xxLP, crystal 3215, diode DO-201AE); the simple shapes in `repair_parts.py` are made the same way |
| `*.step` | from KiCad, https://github.com/KiCad/kicad-packages3D, CC-BY-SA 4.0 with the design exception |

Verify the pins and the land pattern of a part against the datasheet before a board is made.
