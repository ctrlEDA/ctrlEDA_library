#!/usr/bin/env python3
"""Looks for parts that are not whole or not consistent, in all packs.

  check_parts.py [--full]        --full lists every part, not only the counts

It compares pins with pads, looks for footprints and 3D models that are missing, for two pins of one number and for empty texts.
It does not know what is in a datasheet: the field `checked` of a part says what its pins were compared with; a part without it was not compared.
"""
import collections
import glob
import json
import os
import sys

PACKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'packs')
NO_BODY = ('SolderJumper', 'TestPoint')                      # copper only, there is nothing to show in 3D
# Footprints of the library Basic, which is in the program itself.
IN_PROGRAM = ('QFN-24-1EP_4x4mm_P0.5mm_EP2.8x2.8mm', 'QFN-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm', 'QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm',
              'QFN-48-1EP_6x6mm_P0.4mm_EP4.6x4.6mm', 'QFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm', 'QFN-56-1EP_7x7mm_P0.4mm_EP5.6x5.6mm')
MOUNTING = ('MP', 'SH', 'MT', 'NT')                          # pads that only hold the part


def main():
    footprints, symbols, found = {}, [], collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(PACKS, '*', '*.ctrllib'))):
        with open(path, encoding='utf-8') as file: lib = json.load(file)
        pack = os.path.basename(os.path.dirname(path)); library = os.path.basename(path)[:-len('.ctrllib')]
        for f in lib['footprints']: footprints.setdefault(f['name'], {})[pack] = f
        symbols += [(pack, library, s) for s in lib['symbols'] if not s.get('power') and library != 'Hydraulics']
    checked = 0
    for pack, library, s in symbols:
        name, fields = f"{pack}/{library}/{s['name']}", s.get('fields', {})
        checked += bool(fields.get('checked'))
        numbers = [p['number'] for p in s['pins']]
        twice = [n for n, count in collections.Counter(numbers).items() if count > 1]
        if twice: found['two pins of one number'].append(f'{name}: {twice}')
        if not s.get('footprint'): continue                  # a sign without a case: a frame, a general part
        if s['footprint'] in IN_PROGRAM and s['footprint'] not in footprints: continue
        if s['footprint'] not in footprints: found['footprint is missing'].append(f"{name}: {s['footprint']}"); continue
        same = footprints[s['footprint']]; footprint = same.get(pack) or same.get('Common') or next(iter(same.values()))
        pads = {p.get('name') or '' for p in footprint['pads']} - {''}
        if set(numbers) - pads: found['pin without a pad'].append(f'{name}: {sorted(set(numbers) - pads)}')
        left = sorted(p for p in pads - set(numbers) if not p.startswith(MOUNTING))
        if left: found['pad without a pin'].append(f'{name}: {left}')
        if not footprint.get('model') and not s['footprint'].startswith(NO_BODY): found['no 3D model'].append(f"{name}: {s['footprint']}")
        for key in ('description', 'manufacturer', 'mpn', 'datasheet'):
            if not fields.get(key): found['no ' + key].append(name)
    for kind, parts in found.items():
        print(f'{kind:24}{len(parts):6}   {dict(collections.Counter(p.split("/")[0] for p in parts))}')
        if '--full' in sys.argv: print(*('    ' + p for p in parts), sep='\n')
    print(f'{len(symbols)} parts, pins of {checked} compared with a reference')
    return 0


if __name__ == '__main__':
    sys.exit(main())
