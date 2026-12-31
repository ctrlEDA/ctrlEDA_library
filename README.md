# ctrlEDA library packs

Libraries of manufacturers with 3D models are too large to come with [ctrlEDA](https://github.com/ctrlEDA/ctrlEDA). Here they are as **packs**, which the program downloads itself.

## Installing

In the program: **File → Library Packs…**, choose a pack and press *Install or Update*. It is downloaded into a subfolder of the folder of your libraries (File → My Libraries Folder), and the libraries are read at once. The same window removes a pack.

By hand: download the files of a pack from [Releases](../../releases) and put them into a subfolder of the folder of your libraries.

## How it works

- `index.json` is the list of packs the program reads. Every file has an address, a size and a SHA-256 checksum; the program checks each file after downloading and installs nothing when one does not match.
- The files of the Würth packs are attached to the releases of this repository; those of the other packs are in the folder [`packs`](packs), one subfolder for each.
- A pack may hold only libraries (`.ctrllib`), their 3D models (`.ctrlmodels`) and licence texts (`.pdf`, `.md`, `.txt`). Nothing that runs.
- The workflow **Packs** in GitHub Actions makes the packs (started by hand): it builds the converter from ctrlEDA, converts the manufacturer's KiCad library, releases the files and writes them into `index.json`.

## Packs

| Pack | Content | Licence | Source |
| --- | --- | --- | --- |
| Würth Elektronik (six packs by kind: connectors; inductors and transformers; capacitors and other passives; LEDs and optoelectronics; switches, shielding and mounting parts; power modules, radio and sensors) | parts with 3D models | licence terms of Würth Elektronik eiSos, the file `License_Terms_WE_KiCad_library.pdf` in every pack | the folder [`packs/Wurth`](packs/Wurth) and, for the 3D models, the release `wurth-2026.12.09`; from https://github.com/WurthElektronik/KiCad-Library |
| Common parts | Passives, diodes, transistors, regulators, interfaces, sensors, connectors, modules and packages, with 3D models (1220 symbols, 470 footprints) | CC BY 4.0 (LICENSE.txt) | the folder [`packs/Common`](packs/Common) |
| STM32 microcontrollers | A library for every series (C0 to WL) and one of their packages, with 3D models (2822 symbols, 117 footprints) | CC-BY-SA 4.0 with the design exception (LICENSE.md) | the folder [`packs/STM32_MCU`](packs/STM32_MCU) |
| Espressif modules and chips | Modules, chips and development boards (ESP32, S2, S3, S31, C3, C5, C6, C61, H2, P4), most with 3D models (65 symbols, 69 footprints) | CC-BY-SA 4.0 with the design exception (LICENSE.md) | the folder [`packs/Espressif`](packs/Espressif), from https://github.com/espressif/kicad-libraries |
| NXP MCX microcontrollers | MCX A and MCX N with their packages and 3D models (78 symbols, 7 footprints) | GPL-3.0; KiCad parts CC-BY-SA 4.0 (LICENSE.md) | the folder [`packs/NXP_MCU`](packs/NXP_MCU) |
| Power modules (IPM) | Three-phase power modules of Fuji Electric, Mitsubishi Electric and Silan, with 3D models (204 symbols, 27 footprints) | GPL-3.0; 3D models of the manufacturers (LICENSE.txt) | the folder [`packs/Power_Module`](packs/Power_Module) |
| GaN transistors and drivers | eGaN transistors and power stages of EPC and GaN gate drivers, with 3D and SPICE models (126 symbols, 62 footprints) | see LICENSE.txt | the folder [`packs/GaN`](packs/GaN) |
| Open hardware projects | Parts of STMBL, OpenDrone, VESC and HADES, with 3D models (116 symbols, 141 footprints) | that of each project (LICENSE.txt) | the folder [`packs/OpenHardware`](packs/OpenHardware) |
| DIL and DIP cases, hybrid modules | Hybrid modules DIL-6 to DIL-64 on edge clip leads of Batten & Allen, and the cases DIP, CERDIP and SMDIP, with 3D models (204 symbols, 243 footprints) | CC BY 4.0; KiCad parts CC-BY-SA 4.0 (LICENSE.txt) | the folder [`packs/DIL`](packs/DIL) |
| Würth Elektronik - a small selection | Connectors and LAN transformers of Würth Elektronik used in the author's projects, with 3D models (373 symbols, 372 footprints) | terms of Würth Elektronik eiSos (LICENSE.txt) | the folder [`packs/Parts_Wurth`](packs/Parts_Wurth) |

The libraries are **not the original files of the manufacturers**: they are converted from their KiCad libraries to the format of ctrlEDA. The original models remain the property of the manufacturers and stay under their licence terms. Verify the data against the datasheet. The libraries come without any warranty.

## How the libraries are named

As in KiCad: the kind first, then what narrows it, joined with underscores.

| Name | Holds |
| --- | --- |
| `STM32_MCU_F4`, `STM32_MCU_H7`, `NXP_MCU_MCX_N`, `TI_MCU`, `Microchip_MCU`, `ESP32_MCU` | microcontrollers: the maker, `MCU`, the series |
| `STM32_MCU_Packages`, `NXP_MCU_Packages` | the footprints of those microcontrollers |
| `Regulator_Linear`, `Regulator_Switching`, `Interface_CAN`, `Driver_Motor`, `Sensor_Current`… | integrated circuits by what they do |
| `Capacitor`, `Resistor`, `Inductor`, `Diode_TVS`, `Transistor_FET`, `Connector_USB`… | other parts by kind, with the footprints that are theirs alone |
| `Package_SO`, `Package_TO_SOT`, `Package_QFP`, `Package_DFN_QFN`, `Package_BGA`, `Package_DIP` | footprints of packages many parts use |
| `Package_DIP_THT`, `Package_DIP_SMD` | the cases DIP, CERDIP and SMDIP as parts, in the pack DIL |
| `Hybrid_DIL`, `Hybrid_DIL_Case` | hybrid modules in the size of a DIL chip: the edges of their board, and the finished module |

Of all these only Common comes with the program, beside its library Basic. The others everybody downloads as needed.

## Making the packs again

The scripts are in `tools`, each with a README: `common` (parts added to Common), `dil` (cases DIL and hybrid modules), `stm32`, `nxp`, `ipm` (power modules), `epc` and `gandrv` (GaN), `realtek` (Ethernet switches), `oh` (open hardware projects), `espressif` (Espressif). They need `ctrleda-cli` built with Open CASCADE. After any change in `packs` run

```
python3 tools/own_packs.py <version> https://raw.githubusercontent.com/ctrlEDA/ctrlEDA_library/main/packs
```

It writes the sizes and checksums into `index.json`; the names and descriptions of the packs are in `packs.json`.

## The format of `index.json`

```json
{
 "format": 1,
 "packs": [
  {
   "id": "Wurth_Elektronik",
   "title": "Würth Elektronik",
   "description": "…",
   "license": "…",
   "version": "2026.12.09",
   "files": [
    {"name": "Wurth_Capacitor.ctrllib", "url": "https://…", "size": 123456, "sha256": "…"}
   ]
  }
 ]
}
```

`id` is the name of the subfolder of the pack. `tools/make_index.py` writes into the list; `tools/wurth_packs.py` divides the Würth packs by kind.
