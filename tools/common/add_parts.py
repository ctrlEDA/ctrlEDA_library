#!/usr/bin/env python3
"""Adds parts to the pack Common: symbols, footprints and 3D models. A part of the same name is replaced.

  tools/common/add_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

gen3d is built from tools/ipm/gen3d.cpp. Models that are not in the folder of KiCad are taken from the folder models.
After it run tools/own_packs.py, which writes the checksums.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, '..', '..', 'packs', 'Common')
sys.path.insert(0, os.path.join(HERE, '..'))
from library_files import read_models, write_library, write_models  # noqa: E402

KICAD = dict(license='CC-BY-SA-4.0 with the KiCad library exception for designs')
G = 1270000   # half of the schematic grid


# ---- symbols ---------------------------------------------------------------------------------------------------------------------------------
def box(name, prefix, footprint, left, right, top=(), bottom=(), half=5, **fields):
    """A symbol of a rectangle: (number, name, type) from the top or from the left; None leaves a place free. half: half of the width in 1.27 mm."""
    rows = max(len(left), len(right))
    high = rows + 1 if rows % 2 else rows + 1
    y0 = (rows - 1) * G                                   # the first row; rows are 2.54 mm apart
    pins = []
    for side, group in (('left', left), ('right', right)):
        for i, pin in enumerate(group):
            if pin:
                pins.append(dict(number=str(pin[0]), name=pin[1], type=pin[2], length=2 * G, at=[(-1 if side == 'left' else 1) * (half + 2) * G, y0 - 2 * i * G], angle=0 if side == 'left' else 180))
    for side, group in (('top', top), ('bottom', bottom)):
        x0 = -(len(group) - 1) * G
        for i, pin in enumerate(group):
            if pin:
                pins.append(dict(number=str(pin[0]), name=pin[1], type=pin[2], length=2 * G, at=[x0 + 2 * i * G, (1 if side == 'top' else -1) * (high + 2) * G], angle=270 if side == 'top' else 90))
    return dict(name=name, value=fields.pop('value', name), prefix=prefix, footprint=footprint, graphics=[dict(filled=False, rect=[-half * G, high * G, half * G, -high * G])], pins=pins, fields=fields)


def like(other, name, footprint, pins=None, value=None, **fields):
    """The drawing of another symbol of the library for a new part."""
    library, symbol = other
    with open(os.path.join(PACK, library + '.ctrllib'), encoding='utf-8') as file:
        new = copy.deepcopy(next(s for s in json.load(file)['symbols'] if s['name'] == symbol))
    new.update(name=name, value=value or name, footprint=footprint, fields=fields)
    for pin in new['pins']:
        if pins:
            pin.update(name=pins[pin['number']])
    return new


I, O, IO, P, PI, PO = 'input', 'output', 'bidirectional', 'passive', 'power_in', 'power_out'
TI, WE = 'Texas Instruments', 'Würth Elektronik'
SYMBOLS = {
    'Regulator_Switching': [
        box('TLV62569DBVR', 'U', 'SOT-23-5', [(4, 'VIN', PI), (1, 'EN', I)], [(3, 'SW', O), (5, 'FB', I)], bottom=[(2, 'GND', PI)], manufacturer=TI, mpn='TLV62569DBVR',
            description='Step-down converter 2 A, 2.5 V to 5.5 V, 1.5 MHz, FB 0.6 V, SOT-23-5', keywords='buck dcdc step-down', datasheet='https://www.ti.com/lit/ds/symlink/tlv62569.pdf')],
    'Interface_UART': [
        box('MAX3232IDR', 'U', 'SOIC-16_3.9x9.9mm_P1.27mm',
            [(11, 'T1IN', I), (12, 'R1OUT', O), (1, 'C1+', P), (3, 'C1-', P), (4, 'C2+', P), (5, 'C2-', P), (9, 'R2OUT', O), (10, 'T2IN', I)],
            [(14, 'T1OUT', O), (13, 'R1IN', I), (7, 'T2OUT', O), (8, 'R2IN', I), None, (2, 'V+', P), (6, 'V-', P)], [(16, 'VCC', PI)], [(15, 'GND', PI)], half=6, manufacturer=TI, mpn='MAX3232IDR',
            description='RS-232 driver and receiver, two channels, 3 V to 5.5 V, ESD 15 kV, SOIC-16', keywords='rs232 uart transceiver', datasheet='https://www.ti.com/lit/ds/symlink/max3232.pdf')],
    'Converter_DCDC': [
        box('Ag9905LPB', 'U', 'Converter_DCDC_Silvertel_Ag99xxLP_THT', [(5, 'VIN+', PI), (6, 'VIN+', PI), (7, 'VIN-', PI), (8, 'VIN-', PI)], [(1, '+VDC', PO), (2, '+VDC', P), (4, 'ADJ', I), (3, '-VDC', P)], half=8,
            manufacturer='Silvertel', mpn='Ag9905LPB', description='Isolated PoE module IEEE 802.3af, 5 V, 1500 V isolation, through-hole. At least 200 mA of load', keywords='poe pd power over ethernet isolated',
            datasheet='https://silvertel.com/ag9900/')],
    'Diode': [
        # The numbers of its pins are put where they belong by repair_parts.py.
        like(('Diode', 'DF02S'), 'MB2S', 'TO-269AA', dict(zip('1234', ['~', '~', '+', '-'])), manufacturer='Vishay', mpn='MB2S-E3/80', description='Bridge rectifier 200 V, 0.5 A, TO-269AA',
             keywords='rectifier acdc bridge', datasheet='https://www.vishay.com/docs/88661/mb2s.pdf')],
    'Connector_USB': [
        box('USB4210-GF-A', 'J', 'GCT_USB4210-GF-A_REVA', [], [('A4', 'VBUS', P), ('A9', 'VBUS', P), ('B4', 'VBUS', P), ('B9', 'VBUS', P), ('A5', 'CC1', IO), ('B5', 'CC2', IO), ('A6', 'D+', IO), ('B6', 'D+', IO), ('A7', 'D-', IO), ('B7', 'D-', IO),
            ('A8', 'SBU1', IO), ('B8', 'SBU2', IO), None], [], [None, None, None, None, ('A1', 'GND', P), ('A12', 'GND', P), ('B1', 'GND', P), ('B12', 'GND', P), ('SH', 'SHIELD', P)], half=9, manufacturer='GCT', mpn='USB4210-GF-A',
            description='USB 2.0 Type-C receptacle, standing on its side, 16 pins', keywords='usb type-c connector', datasheet='https://gct.co/connector/usb4210')],
    'Connector_Card': [
        box('DM3D-SF', 'J', 'microSD_HC_Hirose_DM3D-SF', [(1, 'DAT2', IO), (2, 'DAT3/CD', IO), (3, 'CMD', IO), (7, 'DAT0', IO), (8, 'DAT1', IO), (5, 'CLK', I), (4, 'VDD', PI), (6, 'VSS', PI), (9, 'DET_A', P), (10, 'DET_B', P), ('SH', 'SHIELD', P)], [],
            half=6, manufacturer='Hirose', mpn='DM3D-SF', description='microSD card connector, push-pull, with card detection', keywords='micro sd tf card slot socket', datasheet='https://www.hirose.com/product/p/CL0609-0031-6-00')],
    'Inductor': [
        like(('Inductor', 'L_4.7uH_SMD,4x4mm'), f'WE_MAPI_4030_{v}', 'L_Wuerth_MAPI-4030', value=v, manufacturer=WE, mpn=n, description=f'Shielded power inductor {v}, {a} A, 4 x 4 x 3 mm, WE-MAPI 4030', keywords='we-mapi coil choke',
             datasheet=f'https://www.we-online.com/components/products/datasheet/{n}.pdf') for v, n, a in (('1uH', '74438357010', 9.6), ('2.2uH', '74438357022', 7), ('4.7uH', '74438357047', 6.4))],
    'Mechanical': [
        dict(name='SolderJumper_2_Open', value='SolderJumper_2_Open', prefix='JP', footprint='SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm',
             graphics=[dict(line=[-2 * G, 0, -1016000, 0]), dict(line=[2 * G, 0, 1016000, 0]), dict(filled=True, rect=[-1016000, 762000, -254000, -762000]), dict(filled=True, rect=[254000, 762000, 1016000, -762000])],
             pins=[dict(number='1', name='', type=P, length=G, at=[-3 * G, 0], angle=0), dict(number='2', name='', type=P, length=G, at=[3 * G, 0], angle=180)],
             fields=dict(description='Solder jumper, two pads, open', keywords='solder jumper link'))],
}
# ---- footprints of KiCad: library -> (folder and name, model of its own instead of that of KiCad, another name if it is not to have that of KiCad) ----------------------------------------------
FOOTPRINTS = {
    'Converter_DCDC': [('Converter_DCDC/Converter_DCDC_Silvertel_Ag99xxLP_THT', 'Ag99xxLP')],
    'Diode': [('Package_TO_SOT_SMD/TO-269AA', None)],
    'Connector_Card': [('Connector_Card/microSD_HC_Hirose_DM3D-SF', None)],
    'Inductor': [('Inductor_SMD/L_Wuerth_MAPI-4030', None)],
    'Mechanical': [('Jumper/SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm', None)],
}
# Footprints drawn from the land pattern of a datasheet: name -> (text of a .kicad_mod file, text of the 3D shape for gen3d)
DRAWN = {}
SHAPES = {}    # 3D shapes written by a script: name -> text for gen3d
# 3D models for footprints the library has without one: library -> (footprint, model)
MODELS = {'Crystal': [('Crystal_SMD_3215-2Pin_3.2x1.5mm', 'Crystal_3215')], 'Package_DFN_QFN': [('USON-10_2.5x1.0mm_P0.5mm', 'USON-10_2.5x1.0mm_P0.5mm')], 'Connector_PinHeader': [('PinSocket_2x19_P2.54mm_Vertical', 'PinSocket_2x19_P2.54mm_Vertical')]}
# Pin types that were wrong: library -> (symbol, pin, type)
PIN_TYPES = {'Analog_ADC': [('ADS1115IDGSR', '3', PI)]}


def main():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    program, gen3d, footprints, packages3d = sys.argv[1:]
    scratch = tempfile.mkdtemp()

    def model(name):
        """The STEP file of a model: drawn from its text file, or as it is in the folder models."""
        drawn = os.path.join(HERE, 'models', name + '.txt')
        if name in DRAWN or name in SHAPES:
            drawn = os.path.join(scratch, name + '.txt')
            with open(drawn, 'w', encoding='utf-8') as file:
                file.write(SHAPES[name] if name in SHAPES else DRAWN[name][1])
        if not os.path.exists(drawn):
            return os.path.join(HERE, 'models', name + '.step')
        subprocess.run([gen3d, drawn, os.path.join(scratch, name + '.step'), name], check=True, stdout=subprocess.DEVNULL)
        return os.path.join(scratch, name + '.step')

    for library in sorted({*SYMBOLS, *FOOTPRINTS, *MODELS, *PIN_TYPES}):
        path = os.path.join(PACK, library + '.ctrllib')
        if os.path.exists(path):
            with open(path, encoding='utf-8') as file:
                old = json.load(file)
        else:                                          # a new library
            old = dict(format='ctrlboard-library', version=1, units='nm', footprints=[], symbols=[])
        new = os.path.join(scratch, library + '.ctrllib')
        wanted, work = {}, os.path.join(scratch, library)
        os.makedirs(work)
        for address, own, *other in FOOTPRINTS.get(library, []):
            folder, name = address.split('/')
            kicad, name = name, other[0] if other else name
            if name in DRAWN:
                wanted[name] = (DRAWN[name][0], own, True)
                continue
            with open(f'{footprints}/{folder}.pretty/{kicad}.kicad_mod', encoding='utf-8') as file:
                wanted[name] = (file.read().replace(f'"{kicad}"', f'"{name}"'), own, True)
        for name, own in MODELS.get(library, []):      # a footprint of one pad, only to have the model read
            wanted[name] = (f'(footprint "{name}" (layer "F.Cu") (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu")))', own, False)
        for name, (text, own, _) in wanted.items():
            if own:
                shutil.copy(model(own), work)
                at = text.find('(model ')
                text = (text[:at] if at >= 0 else text.rstrip()[:-1]) + f'(model "{os.path.basename(model(own))}"))'
            with open(os.path.join(work, name + '.kicad_mod'), 'w', encoding='utf-8') as file:
                file.write(text)
        if wanted:
            # The converter puts the models into a file of their own beside the library.
            subprocess.run([program, 'convert-kicad', work, '--models', work, '--models', packages3d, '-o', new], check=True, stdout=subprocess.DEVNULL)
            with open(new, encoding='utf-8') as file:
                made = {f['name']: f for f in json.load(file)['footprints']}
            models_file = path[:-len('.ctrllib')] + '.ctrlmodels'
            magic, models = read_models(models_file) if os.path.exists(models_file) else (None, {})
            new_magic, new_models = read_models(new[:-len('.ctrllib')] + '.ctrlmodels')
            for name, (_, _, whole) in wanted.items():
                footprint = made[name]
                print('  ', name, '- 3D model:', footprint.get('model', 'none'))
                if footprint.get('model') in new_models:
                    models[footprint['model']] = new_models[footprint['model']]
                if whole:
                    footprint['fields'] = dict(source=f'ctrlLIBRARY, {library}; land pattern of the datasheet') if name in DRAWN else dict(license=KICAD['license'], source=f'ctrlLIBRARY, {library}; footprint of the KiCad libraries')
                    old['footprints'] = [f for f in old['footprints'] if f['name'] != name] + [footprint]
                else:
                    kept = next(f for f in old['footprints'] if f['name'] == name)
                    kept.update({k: v for k, v in footprint.items() if k.startswith('model')})
            if models:
                write_models(models_file, magic or new_magic, models)
        for symbol in SYMBOLS.get(library, []):
            symbol['fields'].setdefault('source', f'ctrlLIBRARY, {library}')
            old['symbols'] = [s for s in old['symbols'] if s['name'] != symbol['name']] + [symbol]
        for name, number, kind in PIN_TYPES.get(library, []):
            next(p for s in old['symbols'] if s['name'] == name for p in s['pins'] if p['number'] == number)['type'] = kind
        old['symbols'].sort(key=lambda s: s['name'])
        old['footprints'].sort(key=lambda f: f['name'])
        write_library(old, path)
        print(library, [s['name'] for s in SYMBOLS.get(library, [])], list(wanted))
    return 0


if __name__ == '__main__':
    sys.exit(main())
