#!/usr/bin/env python3
"""Puts newly converted Würth libraries together with the 3D models that were published before.

  keep_models.py <new> <old> <checkout> <out>

  <new>       *.ctrllib converted without models (tools/import_vendor_libraries.sh of the main repository, without --models)
  <old>       the *.ctrllib published before: which model each footprint has
  <checkout>  https://github.com/WurthElektronik/KiCad-Library: how each model is placed
  <out>       where the libraries go

The models are 800 MB and hardly ever change, so their files stay where they are. A symbol without the number of the part gets it from
its name. Writes nothing else; running it again gives the same files.
"""
import glob
import json
import os
import re
import sys

NUMBER = re.compile(r'(?:.*_)?([0-9][0-9A-Z]{5,15})')


def placement(path):
    with open(path, encoding='utf-8') as file: text = file.read()
    model = text.find('(model')
    if model < 0: return None
    result = {}
    for key, usual in (('offset', 0.0), ('rotate', 0.0), ('scale', 1.0)):
        found = re.search(r'\(' + key + r'\s*\(xyz\s+(\S+)\s+(\S+)\s+([^\s)]+)', text[model:])
        result[key] = [float(v) for v in found.groups()] if found else [usual] * 3
    return result if result != {'offset': [0.0] * 3, 'rotate': [0.0] * 3, 'scale': [1.0] * 3} else None


def main():
    new, old, checkout, out = sys.argv[1:5]
    files = {os.path.basename(f)[:-len('.kicad_mod')]: f for f in glob.glob(os.path.join(checkout, 'footprints', '*', '*.kicad_mod'))}
    os.makedirs(out, exist_ok=True)
    one = lambda part: json.dumps(part, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    for path in sorted(glob.glob(os.path.join(new, '*.ctrllib'))):
        name = os.path.basename(path)
        with open(path, encoding='utf-8') as file: library = json.load(file)
        with open(os.path.join(old, name), encoding='utf-8') as file: before = {f['name']: f.get('model') for f in json.load(file)['footprints']}
        for footprint in library['footprints']:
            model = before.get(footprint['name'])
            if not model: print(f"{name}: {footprint['name']} has no 3D model"); continue
            footprint['model'] = model
            placed = placement(files[footprint['name']])
            if placed: footprint['model_placement'] = placed
        for symbol in library['symbols']:
            number = NUMBER.fullmatch(symbol['name'])
            if number and not symbol['fields'].get('mpn'): symbol['fields']['mpn'] = number.group(1)
        with open(os.path.join(out, name), 'w', encoding='utf-8') as file:
            file.write('{\n "format": "ctrlboard-library",\n "version": 1,\n "units": "nm",\n "footprints": [\n  ' + ',\n  '.join(map(one, library['footprints'])) +
                       '\n ],\n "symbols": [\n  ' + ',\n  '.join(map(one, library['symbols'])) + '\n ]\n}\n')


main()
