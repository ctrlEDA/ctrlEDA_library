#!/usr/bin/env python3
"""Adds parts of Würth Elektronik from their KiCad library to the small selection of the pack Parts_Wurth, unchanged but for the symbols, which are drawn here.

  tools/add_wurth_parts.py <ctrleda-cli> <folder of the KiCad library of Würth Elektronik>
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'common')]
from add_parts import P, box                                       # noqa: E402
from library_files import read_models, write_library, write_models  # noqa: E402

WE, NC = 'Würth Elektronik', 'no_connect'
DATA = 'https://www.we-online.com/components/products/datasheet/{}.pdf'
CHECKED = 'pins compared with the library of the manufacturer'


def led(name, footprint, **fields):
    """A light emitting diode: pin 1 the anode, 2 the cathode."""
    mm = lambda v: round(v * 1e6)
    lines = [(-2.54, 0, -1.27, 0), (1.27, 0, 2.54, 0), (-1.27, 1.27, -1.27, -1.27), (-1.27, 1.27, 1.27, 0), (-1.27, -1.27, 1.27, 0), (1.27, 1.27, 1.27, -1.27), (0, 1.9, 0.9, 2.8), (0.9, 2.8, 0.4, 2.7), (0.9, 2.8, 0.8, 2.3), (0.9, 1.6, 1.8, 2.5), (1.8, 2.5, 1.3, 2.4), (1.8, 2.5, 1.7, 2.0)]
    return dict(name=name, value=name, prefix='D', footprint=footprint, hide_pin_names=True, graphics=[dict(line=[mm(v) for v in line]) for line in lines],
                pins=[dict(number='1', name='A', type=P, length=mm(1.27), at=[mm(-3.81), 0], angle=0), dict(number='2', name='K', type=P, length=mm(1.27), at=[mm(3.81), 0], angle=180)], fields=fields)


PARTS = {'Transformer_Wurth': [
    box('749013011A', 'T', 'T_Wurth_WE-LAN_749013011A', [(1, 'TD+', P), (2, 'CTD', P), (3, 'TD-', P), (4, 'NC', NC), (5, 'NC', NC), (6, 'RD+', P), (7, 'CRD', P), (8, 'RD-', P)],
        [(16, 'TX+', P), (15, 'CTX', P), (14, 'TX-', P), (13, 'NC', NC), (12, 'NC', NC), (11, 'RX+', P), (10, 'CRX', P), (9, 'RX-', P)], half=6, manufacturer=WE, mpn='749013011A',
        description='Transformer for Ethernet 10/100 Mbit/s with PoE up to 350 mA, 1500 V, 5.4 mm high', keywords='lan transformer poe magnetics', datasheet=DATA.format('749013011A'), checked=CHECKED)],
    'Connector_Wurth': [
    box('634108150321', 'J', 'J_Wurth_WR-MJ_634108150321', [(n, str(n), P) for n in range(1, 9)] + [('S1', 'SHIELD', P), ('S2', 'SHIELD', P)], [], half=4, manufacturer=WE, mpn='634108150321',
        description='RJ45 jack without transformer, shielded, sunk into the board: 8.8 mm above its underside', keywords='rj45 ethernet modular jack mid-mount', datasheet=DATA.format('634108150321'), checked=CHECKED)],
    'Infrared_Wurth': [
    led('15414194BA210', 'D_Wurth_WL-SITW-3528', manufacturer=WE, mpn='15414194BA210', description='Infrared LED 940 nm, 8 mW/sr, 120 degrees, 3528, WL-SITW', keywords='ir led remote control', datasheet=DATA.format('15414194BA210'), checked=CHECKED)]}


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    program, source = sys.argv[1:]
    for library, symbols in PARTS.items():
        work = tempfile.mkdtemp(); path = os.path.join(HERE, '..', 'packs', 'Parts_Wurth', library)
        names = {s['footprint'] for s in symbols}
        for name in names:
            for kind in ('footprints/*/{}.kicad_mod', '3dmodels/**/{}.step'):
                found = glob.glob(os.path.join(source, kind.format(name)), recursive=True)
                if not found: raise SystemExit(f'not found: {kind.format(name)}')
                shutil.copy(found[0], work)
        new = os.path.join(work, 'new.ctrllib')
        subprocess.run([program, 'convert-kicad', work, '--models', work, '-o', new], check=True, stdout=subprocess.DEVNULL)
        with open(new, encoding='utf-8') as file: made = json.load(file)['footprints']
        magic, more = read_models(new[:-len('.ctrllib')] + '.ctrlmodels')
        lib = dict(footprints=[], symbols=[])
        if os.path.exists(path + '.ctrllib'):
            with open(path + '.ctrllib', encoding='utf-8') as file: lib = json.load(file)
        old_magic, models = read_models(path + '.ctrlmodels')
        for f in made:
            f['fields'] = dict(license='terms of Würth Elektronik eiSos', source='KiCad library of Würth Elektronik')
            if f.get('model') not in more: raise SystemExit(f'no 3D model: {f["name"]}')
            models[f['model']] = more[f['model']]
        for s in symbols: s['fields'].setdefault('source', f'ctrlLIBRARY, {library}')
        lib['footprints'] = sorted([f for f in lib['footprints'] if f['name'] not in names] + made, key=lambda f: f['name'])
        lib['symbols'] = sorted([s for s in lib['symbols'] if s['name'] not in {x['name'] for x in symbols}] + symbols, key=lambda s: s['name'])
        write_models(path + '.ctrlmodels', old_magic or magic, models); write_library(lib, path + '.ctrllib')
        print(library, [s['name'] for s in symbols])
    return 0


if __name__ == '__main__':
    sys.exit(main())
