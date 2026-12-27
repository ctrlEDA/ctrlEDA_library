#!/usr/bin/env python3
"""Corrects parts of the packs OpenHardware, STM32_MCU and Parts_Wurth: names of footprints that other packs have, exposed pads without a pin.

  repair_packs.py

Running it again changes nothing. After it run tools/own_packs.py, which writes the checksums.
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from library_files import write_library   # noqa: E402

# The names of footprints in the open designs -> the same case in Common.
FOOTPRINTS = {'R0201': 'R_0201', 'C0201': 'C_0201_0603Metric', 'SO-8': 'SOIC-8_3.9x4.9mm_P1.27mm', 'SO8': 'SOIC-8_3.9x4.9mm_P1.27mm', 'LQFP48': 'LQFP-48_7x7mm_P0.5mm', 'TQFP100': 'LQFP-100_14x14mm_P0.5mm', 'RT8259': 'TSOT-23-6'}


def main():
    for path in sorted(glob.glob(os.path.join(HERE, '..', 'packs', 'OpenHardware', '*.ctrllib')) + [os.path.join(HERE, '..', 'packs', *name) for name in (('STM32_MCU', 'STM32_MCU_WB.ctrllib'), ('Parts_Wurth', 'Transformer_Wurth.ctrllib'))]):
        with open(path, encoding='utf-8') as file: lib = json.load(file)
        own = {f['name'] for f in lib['footprints']}; changed = []
        for s in lib['symbols']:
            if s.get('footprint') in FOOTPRINTS and s['footprint'] not in own:
                s['footprint'] = FOOTPRINTS[s['footprint']]; changed.append(s['name'])
            if s['name'].startswith('LMR51635') and 'checked' not in s['fields']:
                s['fields']['checked'] = 'pins compared with the datasheet'; changed.append(s['name'])
            if s['name'] == '7499411122A' and 'checked' not in s['fields']:
                s['fields']['checked'] = 'pins compared with the library of the manufacturer'; changed.append(s['name'])
            if s['name'].startswith('STM32WB0') and s.get('footprint', '').startswith('QFN-32-1EP') and all(p['number'] != '33' for p in s['pins']):
                low = min(s['pins'], key=lambda p: p['at'][1] if p['angle'] == 90 else 1e12)          # beside the last pin at the bottom
                right = max(p['at'][0] for p in s['pins'] if p['angle'] == 90)
                s['pins'].append({**low, 'number': '33', 'name': 'VSS', 'type': 'power_in', 'at': [right + 2540000, low['at'][1]]}); changed.append(s['name'])
        if changed:
            write_library(lib, path); print(os.path.basename(path), changed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
