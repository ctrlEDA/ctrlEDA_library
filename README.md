# ctrlEDA library packs

Libraries of manufacturers with 3D models are too large to come with [ctrlEDA](https://github.com/ctrlEDA/ctrlEDA). Here they are as **packs**, which the program downloads itself.

## Installing

In the program: **File → Library Packs…**, choose a pack and press *Install or Update*. It is downloaded into a subfolder of the folder of your libraries (File → My Libraries Folder), and the libraries are read at once. The same window removes a pack.

By hand: download the files of a pack from [Releases](../../releases) and put them into a subfolder of the folder of your libraries.

## How it works

- `index.json` is the list of packs the program reads. Every file has an address, a size and a SHA-256 checksum; the program checks each file after downloading and installs nothing when one does not match.
- The files of the Würth packs are attached to the releases of this repository; those of the pack fabrika are in the folder `packs/fabrika`.
- A pack may hold only libraries (`.ctrllib`), their 3D models (`.ctrlmodels`) and licence texts (`.pdf`, `.md`, `.txt`). Nothing that runs.
- The workflow **Packs** in GitHub Actions makes the packs (started by hand): it builds the converter from ctrlEDA, converts the manufacturer's KiCad library, releases the files and writes them into `index.json`.

## Packs

| Pack | Content | Licence | Source |
| --- | --- | --- | --- |
| Würth Elektronik (six packs by kind: connectors; inductors and transformers; capacitors and other passives; LEDs and optoelectronics; switches, shielding and mounting parts; power modules, radio and sensors) | parts with 3D models | licence terms of Würth Elektronik eiSos, the file `License_Terms_WE_KiCad_library.pdf` in every pack | https://github.com/WurthElektronik/KiCad-Library |
| fabrika | the library of Pavol Krnáč: connectors, ESP modules, passive and power parts, enclosures and more, with 3D models | CC BY 4.0, the file `LICENSE.txt` in the pack | the files are in the folder [`packs/fabrika`](packs/fabrika) of this repository |

The libraries are **not the original files of the manufacturers**: they are converted from their KiCad libraries to the format of ctrlEDA. The original models remain the property of the manufacturers and stay under their licence terms. Verify the data against the datasheet. The libraries come without any warranty.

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
