# Espressif

`packs/Espressif` is converted from https://github.com/espressif/kicad-libraries with
`tools/import_vendor_libraries.sh <ctrleda-cli> espressif <checkout> <folder>` of the main repository. Changed after the conversion:

- `WQFN-28-1EP_4x4mm_P0.4mm_EP2.7x2.7mm`, which the symbol ESP8685 names and the original does not have, was made from KiCad's
  `QFN-28-1EP_4x4mm_P0.4mm_EP2.6x2.6mm` with the thermal pad enlarged to 2.7 mm.
- `QFN-32…EP2.9x2.9mm`, `QFN-40…EP3.3x3.3mm`, `QFN-48…P0.35mm…` and `WQFN-28…` have models from KiCad packages3D. Those of QFN-40 and
  WQFN-28 are of the same body with another thermal pad on the underside (the field `model_source` says which).
- Descriptions and addresses of datasheets missing in the original were added to six symbols.

The original has no 3D model for the development boards, ESP32-C61-WROOM-1U, ESP32-H2-WROOM-02C, ESP32-PICO-MINI-02, ESP32-WROOM-DA,
ESP8685-WROOM-06 and the case of ESP32-S3-PICO-1, so they have none here. Pads without a pin (ESP32-WROOM-32E, ESP32-WROVER-E,
ESP32-WROOM-DA) have none in the symbols of the original either.
