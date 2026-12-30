# Würth Elektronik

`packs/Wurth` holds the libraries of the six Würth packs, converted from https://github.com/WurthElektronik/KiCad-Library (commit 59694b1 of
2026-12-24). Their 3D models, 800 MB, are the files of the release `wurth-2026.12.09`. To convert again:

1. convert with `tools/import_vendor_libraries.sh` of the main repository, without `--models`
2. `tools/wurth/keep_models.py <new> <published before> <checkout> packs/Wurth`
3. `tools/wurth_packs.py index.json <version> --libraries packs/Wurth`

Of the models only that of `U_Wurth_WL-ICLED_1313210530000` changed enough to matter; it is in `Wurth_Icled.ctrlmodels` here. Those of the
DC jacks 694106105102 and 694108105102 are the ones before: in the new ones the contact stands 0.3 mm further to the side.

Known faults of the original:

- EE20_10_6_750343466 (pin 5) and EE20_10_6_750343661 (pins 4 and 5): the footprint has no such pads. Compare with the datasheet before use.
- No usable 3D model: J_Wurth_WR-FSH_696212001002, L_Wurth_WE-CMANC-M_7848031002 and L_Wurth_WE-CMBNC-TypeM_7448031002 (the last two are not
  STEP files at all).
- 762 parts have pads without a pin, mostly unused pins of coil formers.
