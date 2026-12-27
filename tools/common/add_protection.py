#!/usr/bin/env python3
"""Draws the protective diodes of the pack Common (library Diode_TVS), all in one style, and adds the usual series.

  add_protection.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

One sign for every protective diode: a triangle and a bar with both ends bent; two triangles on one bar for a bidirectional
one. Arrays are drawn with what is inside them. A symbol that is there keeps its fields and gets the new drawing.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from library_files import read_models, write_library, write_models   # noqa: E402

PACK = os.path.join(HERE, '..', '..', 'packs', 'Common')
P, PI = 'passive', 'power_in'


def nm(v): return int(round(v * 1e6))


def line(*points): return [dict(line=[nm(a[0]), nm(a[1]), nm(b[0]), nm(b[1])]) for a, b in zip(points, points[1:])]


def dot(x, y): return [dict(circle=[nm(x), nm(y), nm(0.3)], filled=True)]


def words(x, y, text, size=1.0): return [dict(text=text, at=[nm(x), nm(y)], size=nm(size))]


def pin(number, name, x, y, angle, kind=P, length=2.54): return dict(number=str(number), name=name, type=kind, length=nm(length), at=[nm(x), nm(y)], angle=angle)


def diode(x, y, way=90, zener=False, both=False, size=1.0):
    """A diode around (x, y); way: where its cathode is, 90 up, 180 left. both: a second triangle on the other side of the bar."""
    h, w, bend = 0.95 * size, 0.95 * size, 0.4 * size
    def at(u, v): return (x - v, y + u) if way == 90 else (x - u, y - v)
    bar = 0 if both else h
    out = line(at(bar - 2 * h, -w), at(bar - 2 * h, w), at(bar, 0), at(bar - 2 * h, -w))
    if both: out += line(at(2 * h, -w), at(2 * h, w), at(0, 0), at(2 * h, -w))
    out += line(at(bar - bend, -w - 0.0), at(bar, -w), at(bar, w), at(bar + bend, w)) if zener else line(at(bar, -w), at(bar, w))
    return out


def one(both=False):
    """A diode of its own: pin 1 at the left (the cathode)."""
    graphics = diode(0, 0, 180, True, both, 1.2)
    edge = 2 * 0.95 * 1.2 if both else 0.95 * 1.2
    graphics += line((-2.54, 0), (-edge, 0)) + line((edge, 0), (2.54, 0))
    return dict(graphics=graphics, pins=[pin(1, 'A1' if both else 'K', -3.81, 0, 0, length=1.27), pin(2, 'A2' if both else 'A', 3.81, 0, 180, length=1.27)], hide_pin_names=True)


def common(tops, bottom, both=False, pitch=5.08):
    """Diodes with one common pin at the bottom. tops: (number, name)..., bottom: (number, name)."""
    xs = [(i - (len(tops) - 1) / 2) * pitch for i in range(len(tops))]
    edge = max(xs) + 2.54
    foot = 2.54                    # beside the middle, so that the name of the part has room under the box
    graphics = [dict(filled=False, rect=[nm(-edge - (1.27 if len(tops) == 2 else 0)), nm(3.81), nm(edge), nm(-3.81)])]
    half = 1.9 if both else 0.95
    for x in xs: graphics += diode(x, 0, 90, True, both) + line((x, 3.81), (x, half)) + line((x, -half), (x, -2.54))
    graphics += line((xs[0], -2.54), (xs[-1], -2.54)) + line((foot, -2.54), (foot, -3.81))
    for x in {*xs[1:-1], foot} - {xs[0]}: graphics += dot(x, -2.54)
    pins = [pin(n, name, x, 6.35, 270) for x, (n, name) in zip(xs, tops)] + [pin(*bottom, foot, -6.35, 90, PI if bottom[1] == 'GND' else P)]
    return dict(graphics=graphics, pins=pins, hide_pin_names=True)


def steering(rows, grounds, supply=None, spare=()):
    """Every line held between two rails by two diodes, one protective diode between the rails.
    rows: (left pin, right pin or None, name); two pins of a row are joined inside. rows of `split`: two names, not joined.
    spare: rows whose right pin is not connected inside."""
    n = len(rows)
    lines = []                       # (row, side, number, name)
    for i, (left, right, name) in enumerate(rows):
        names = name if isinstance(name, tuple) else (name, name)
        lines.append((i, names, left, right, isinstance(name, tuple)))
    columns = {}
    ways = [(i, s) for i, _, left, right, split in lines for s in (('L', 'R') if split else ('L',))]
    if any(split for *_, split in lines):
        place = {}
        for i, s in ways: place[(i, s)] = (-1 if s == 'L' else 1) * (6.0 - 2.9 * i)
        hold = 0
    else:
        place = {(i, 'L'): -5.08 + 2.54 * i for i, _ in ways}; hold = 2.54 if n < 3 else 5.84
    small = 1 if hold == 0 or n > 2 else 0.8     # between two lines that pass
    wide = 10.16
    top, low = 5.08, -2.54 * (n - 1) - 5.08
    middle = -2.54 * (n - 1) / 2
    graphics = [dict(filled=False, rect=[nm(-wide), nm(top + 2.54), nm(wide), nm(low - 2.54)])]
    xs = [*place.values(), hold]
    graphics += line((min(xs), top), (max(xs), top)) + line((min(xs), low), (max(xs), low))
    for (i, s), x in place.items():
        y = -2.54 * i
        graphics += diode(x, 2.9, 90) + line((x, top), (x, 3.85)) + line((x, 1.95), (x, y)) + dot(x, y)
        graphics += diode(x, low + 2.18, 90) + line((x, y), (x, low + 3.13)) + line((x, low + 1.23), (x, low))
        if x not in (min(xs), max(xs)): graphics += dot(x, top) + dot(x, low)
    graphics += diode(hold, middle, 90, True, size=small) + line((hold, top), (hold, middle + 0.95 * small)) + line((hold, middle - 0.95 * small), (hold, low))
    if hold not in (min(xs), max(xs)): graphics += dot(hold, top) + dot(hold, low)
    pins = []
    for i, names, left, right, split in lines:
        y = -2.54 * i
        pins.append(pin(left, names[0], -wide - 2.54, y, 0)); graphics += words(-8.4, y + 0.75, names[0])
        if split:
            graphics += line((-wide, y), (place[(i, 'L')], y)) + line((place[(i, 'R')], y), (wide, y)) + words(8.4, y + 0.75, names[1])
        elif right and i not in spare:
            graphics += line((-wide, y), (wide, y)) + words(8.4, y + 0.75, names[1])
        else:
            graphics += line((-wide, y), (place[(i, 'L')], y))
            if right: graphics += words(8.8, y, 'NC')
        if right: pins.append(pin(right, 'NC' if i in spare else names[1], wide + 2.54, y, 180))
    if supply:
        x = 2.54 if hold > 2 else 0
        pins.append(pin(supply[0], supply[1], x, top + 5.08, 270, P)); graphics += line((x, top + 2.54), (x, top)) + words(x + 2.4, top + 1.3, supply[1])
        if x not in xs or x == max(xs): graphics += dot(x, top)
    for k, number in enumerate(grounds):
        x = (2.54 if hold > 2 else 0) - 2.54 * k
        pins.append(pin(number, 'GND', x, low - 5.08, 90, PI)); graphics += line((x, low - 2.54), (x, low))
        if x not in xs or x == max(xs): graphics += dot(x, low)
        if not k: graphics += words(x + 2.2, low - 1.3, 'GND')
    return dict(graphics=graphics, pins=pins, hide_pin_names=True)


# ---- the series ---------------------------------------------------------------------------------------------------------------------------
# stand-off voltage, smallest breakdown voltage, clamping voltage at the peak current, peak current of SMBJ (10/1000 us): Fairchild SMBJ5V0(C)A
VOLTAGES = '''5.0 6.40 9.2 65.2|6.0 6.67 10.3 58.3|6.5 7.22 11.2 53.6|7.0 7.78 12.0 50.0|7.5 8.33 12.9 46.5|8.0 8.89 13.6 44.1|8.5 9.44 14.4 41.7|9.0 10.0 15.4 39.0
10 11.1 17.0 35.3|11 12.2 18.2 33.0|12 13.3 19.9 30.2|13 14.4 21.5 27.9|14 15.6 23.2 25.9|15 16.7 24.4 24.6|16 17.8 26.0 23.1|17 18.9 27.6 21.7|18 20.0 29.2 20.5|20 22.2 32.4 18.5
22 24.4 35.5 16.9|24 26.7 38.9 15.4|26 28.9 42.1 14.3|28 31.1 45.4 13.2|30 33.3 48.4 12.4|33 36.7 53.3 11.3|36 40.0 58.1 10.3|40 44.4 64.5 9.3|43 47.8 69.4 8.6|45 50.0 72.7 8.3
48 53.3 77.4 7.8|51 56.7 82.4 7.3|54 60.0 87.1 6.9|58 64.4 93.6 6.4|60 66.7 96.8 6.2|64 71.1 103 5.8|70 77.8 113 5.3|75 83.3 121 5.0|78 86.7 126 4.8|85 94.4 137 4.4
90 100 146 4.1|100 111 162 3.7|110 122 177 3.4|120 133 193 3.1|130 144 209 2.9|150 167 243 2.5|160 178 259 2.3|170 189 275 2.2'''.replace('\n', '|').split('|')
# Peak currents of the other series in the order of VOLTAGES, from the tables of Littelfuse; SMCJ has no type of 160 V.
PEAKS = {
    'SMF': '21.7 19.4 17.9 16.7 15.5 14.7 13.9 13.0 11.8 11.0 10.1 9.3 8.6 8.2 7.7 7.2 6.8 6.2 5.6 5.1 4.8 4.4 4.1 3.8 3.4 3.1 2.9 2.8 2.6 2.4 2.3 2.1',
    'SMAJ': '43.5 38.8 35.7 33.3 31.0 29.4 27.8 26.0 23.5 22.0 20.1 18.6 17.2 16.4 15.4 14.5 13.7 12.3 11.3 10.3 9.5 8.8 8.3 7.5 6.9 6.2 5.8 5.5 5.2 4.9 4.6 4.3 4.1 3.9 3.5 3.3 3.2 2.9 2.7 2.5 2.3 2.1 1.9 1.6 1.5 1.5',
    'SMCJ': '163 145.7 134 125 116.3 110.3 104.2 97.4 88.3 82.5 75.4 69.8 64.7 61.5 57.7 54.4 51.4 46.3 42.3 38.6 35.7 33.1 31.0 28.2 25.9 23.3 21.7 20.6 19.4 18.2 17.3 16.1 15.5 14.6 13.3 12.4 11.9 11.0 10.3 9.3 8.5 7.8 7.2 6.2 - 5.5',
}
SERIES = (('SMF', 200, 'SOD-123FL', 'SOD-123FL', 58), ('SMAJ', 400, 'SMA', 'SMA (DO-214AC)', 170), ('SMBJ', 600, 'SMB', 'SMB (DO-214AA)', 170), ('SMCJ', 1500, 'SMC', 'SMC (DO-214AB)', 170))


def series():
    for name, power, footprint, case, last in SERIES:
        peaks = PEAKS.get(name, '').split()
        for i, row in enumerate(VOLTAGES):
            stand, low, clamp, current = row.split()
            if float(stand) > last: continue
            if peaks: current = peaks[i]
            if current == '-': continue
            for end, both in (('A', False), ('CA', True)):
                yield f'{name}{stand}{end}', one(both), footprint, dict(
                    manufacturer='Littelfuse', mpn=f'{name}{stand}{end}', keywords='tvs surge transient suppressor diode ' + ('bidirectional' if both else 'unidirectional'),
                    datasheet=f'https://www.littelfuse.com/products/tvs-diodes/surface-mount/{name.lower()}',
                    description=f'TVS diode {power} W (10/1000 us), {"bidirectional" if both else "unidirectional"}, stand-off {stand} V, breakdown from {low} V, clamping {clamp} V, Ipp {current} A, {case}')


TI, NX = 'Texas Instruments', 'Nexperia'
IO4 = [(1, 6, ('I/O1', 'I/O4')), (3, 4, ('I/O2', 'I/O3'))]
USON = [(1, 10, 'D1+'), (2, 9, 'D1-'), (4, 7, 'D2+'), (5, 6, 'D2-')]
SOT = [(1, 'I/O1'), (2, 'I/O2')]
# name: drawing, footprint, fields (None: as they are), of new parts and of those whose text was wrong
PARTS = [
    ('USBLC6-2SC6', steering([(1, 6, 'I/O1'), (3, 4, 'I/O2')], [2], (5, 'VBUS')), 'SOT-23-6', dict(manufacturer='STMicroelectronics', mpn='USBLC6-2SC6', keywords='esd usb tvs array', datasheet='https://www.st.com/resource/en/datasheet/usblc6-2.pdf',
        description='ESD protection of two lines and VBUS for USB 2.0, 5.25 V, SOT-23-6L. Pins 1 and 6, and pins 3 and 4, are the same line')),
    ('USBLC6-4SC6', steering(IO4, [2], (5, 'VBUS')), 'SOT-23-6', dict(mpn='USBLC6-4SC6', description='ESD protection of four lines and VBUS for USB 2.0, 5.25 V, SOT-23-6L', keywords='esd usb tvs array')),
    ('SRV05-4', steering(IO4, [2], (5, 'VCC')), 'SOT-23-6', dict(manufacturer='Semtech', mpn='SRV05-4.TCT', keywords='esd surge tvs array ethernet usb', datasheet='https://www.semtech.com/products/circuit-protection/low-capacitance/srv05-4a',
        description='ESD and surge protection of four lines and the supply, stand-off 5 V, clamping 12.5 V at 1 A, 3 pF, SOT-23-6L')),
    ('PRTR5V0U2X', steering([(2, 3, ('I/O1', 'I/O2'))], [1], (4, 'VCC')), 'SOT-143', dict(manufacturer=NX, mpn='PRTR5V0U2X,215', keywords='esd usb tvs array rail-to-rail', datasheet='https://assets.nexperia.com/documents/data-sheet/PRTR5V0U2X.pdf',
        description='ESD protection of two fast lines between the rails, 5.5 V, 1 pF, SOT-143B')),
    ('TPD4EUSB30', steering(USON, [3, 8], spare=(0, 1, 2, 3)), 'USON-10_2.5x1.0mm_P0.5mm', dict(manufacturer=TI, mpn='TPD4EUSB30DQAR', datasheet='https://www.ti.com/lit/gpn/tpd2eusb30', keywords='esd usb3 tvs array',
        description='ESD protection of four fast lines, USB 3.0, 5 A (8/20 us), USON-10. Pins 6, 7, 9 and 10 are not connected: the lines are led straight through')),
    ('TPD4E05U06', steering(USON, [3, 8], spare=(0, 1, 2, 3)), 'USON-10_2.5x1.0mm_P0.5mm', dict(manufacturer=TI, mpn='TPD4E05U06DQAR', datasheet='https://www.ti.com/lit/gpn/tpd4e05u06', keywords='esd usb3 hdmi tvs array',
        description='ESD protection of four fast lines, stand-off 5.5 V, 0.5 pF, 2.5 A (8/20 us), USON-10. Pins 6, 7, 9 and 10 are not connected: the lines are led straight through')),
    ('ESDS314DBVR-TP', common([(1, 'I/O1'), (3, 'I/O2'), (4, 'I/O3'), (5, 'I/O4')], (2, 'GND')), 'SOT-23-5', dict(mpn='ESDS314DBVR-TP', description='ESD and surge protection of four lines, stand-off 3.6 V, breakdown from 4.5 V, clamping 6.5 V at 25 A (8/20 us), 4.5 pF, SOT-23-5',
        keywords='esd surge ethernet tvs array', datasheet='https://www.ti.com/lit/gpn/esds311')),
    ('ESDALC6V1W5', common([(1, 'I/O1'), (3, 'I/O2'), (4, 'I/O3'), (5, 'I/O4')], (2, 'GND')), None, dict(mpn='ESDALC6V1W5', keywords='esd tvs array')),
    ('SP0504BAHT', common([(1, 'K1'), (3, 'K2'), (4, 'K3'), (5, 'K4')], (2, 'A')), None, dict(manufacturer='Littelfuse', mpn='SP0504BAHTG')),
    ('PESD1CAN', common(SOT, (3, 'GND'), True), 'SOT-23', dict(mpn='PESD1CAN', keywords='can esd tvs bidirectional')),
    ('PESD2CAN', common(SOT, (3, 'GND'), True), 'SOT-23', dict(manufacturer=NX, mpn='PESD2CAN,215', keywords='can esd tvs bidirectional', datasheet='https://www.nexperia.com/product/PESD2CAN', description='ESD protection of the two lines of a CAN bus, bidirectional, stand-off 24 V, 25 pF, SOT-23')),
    ('NUP2105L', common(SOT, (3, 'GND'), True), 'SOT-23', dict(manufacturer='onsemi', mpn='NUP2105LT1G', keywords='can esd tvs bidirectional', datasheet='https://www.onsemi.com/download/data-sheet/pdf/nup2105l-d.pdf', description='Protection of the two lines of a CAN bus, bidirectional, 350 W (8/20 us), stand-off 24 V, breakdown from 26.2 V, SOT-23')),
    ('ESD2CAN24-Q1', common(SOT, (3, 'GND'), True), 'SOT-23', dict(manufacturer=TI, mpn='ESD2CAN24DBZRQ1', keywords='can canfd esd tvs bidirectional', datasheet='https://www.ti.com/lit/gpn/ESD2CAN24-Q1', description='ESD protection of the two lines of a CAN FD bus, bidirectional, stand-off 24 V, 3 pF, SOT-23')),
    ('SM712', common(SOT, (3, 'GND'), True), 'SOT-23', dict(manufacturer='Semtech', mpn='SM712.TCT', keywords='rs-485 rs485 tvs asymmetrical', datasheet='https://www.semtech.com/products/circuit-protection/esd-protection/sm712', description='Protection of the two lines of RS-485, asymmetrical -7 V to +12 V, 400 W (8/20 us), SOT-23')),
    ('PSM712-LF-T7', common(SOT, (3, 'GND'), True), 'SOT-23', dict(mpn='PSM712-LF-T7', keywords='rs-485 rs485 tvs asymmetrical')),
    ('TPESD24BS3', common(SOT, (3, 'GND'), True), None, dict(mpn='TPESD24BS3')),
    ('PESD5V0S1BA', one(True), 'SOD-323', dict(manufacturer=NX, mpn='PESD5V0S1BA,115', keywords='esd tvs bidirectional', datasheet='https://www.nexperia.com/product/PESD5V0S1BA', description='ESD protection of one line, bidirectional, stand-off 5 V, clamping 14 V at 12 A (8/20 us), 35 pF, SOD-323')),
    ('PESD3V3L1BA', one(True), 'SOD-323', dict(manufacturer=NX, mpn='PESD3V3L1BA,115', keywords='esd tvs bidirectional', datasheet='https://www.nexperia.com/product/PESD3V3L1BA', description='ESD protection of one line, bidirectional, stand-off 3.3 V, SOD-323')),
    ('P6SMB18A', one(), None, dict(manufacturer='Slkor', mpn='P6SMB18A', Type='P6SMB18A')),
    ('WE_824500281', one(), None, dict(manufacturer='Würth Elektronik', mpn='824500281')),
    *[(name, one(both), None, {'mpn': name} if 'xx' not in name else {}) for name, both in (('PTVSHC3D7VU', False), ('1.5KExxA', False), ('1.5KExxCA', True), ('LESD5D5.0CT1G', True), ('LESD8D3.3CAT5G', True))],
]
FOOTPRINTS = {'Package_TO_SOT': 'Package_TO_SOT_SMD/SOT-143', 'Diode': 'Diode_THT/D_DO-201AE_P15.24mm_Horizontal'}


def load(library):
    with open(os.path.join(PACK, library + '.ctrllib'), encoding='utf-8') as file: return json.load(file)


def main():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    program, gen3d, footprints, packages3d = sys.argv[1:]
    for library, address in FOOTPRINTS.items():
        folder, name = address.split('/')
        work = tempfile.mkdtemp(); new = os.path.join(work, 'new.ctrllib')
        shutil.copy(f'{footprints}/{folder}.pretty/{name}.kicad_mod', work)
        drawn = os.path.join(HERE, 'models', name + '.txt')
        if os.path.exists(drawn): subprocess.run([gen3d, drawn, os.path.join(work, name + '.step'), name], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([program, 'convert-kicad', work, '--models', work, '--models', packages3d, '-o', new], check=True, stdout=subprocess.DEVNULL)
        with open(new, encoding='utf-8') as file: footprint = json.load(file)['footprints'][0]
        footprint['fields'] = dict(license='CC-BY-SA 4.0 with the KiCad library exception for designs', source=f'ctrlLIBRARY, {library}; footprint of the KiCad libraries')
        lib = load(library); lib['footprints'] = sorted([f for f in lib['footprints'] if f['name'] != name] + [footprint], key=lambda f: f['name'])
        path = os.path.join(PACK, library)
        magic, models = read_models(path + '.ctrlmodels'); _, more = read_models(new[:-len('.ctrllib')] + '.ctrlmodels')
        models[footprint['model']] = more[footprint['model']]
        write_models(path + '.ctrlmodels', magic, models); write_library(lib, path + '.ctrllib')
    lib = load('Diode_TVS'); there = {s['name']: s for s in lib['symbols'] if s['name'] not in ('SMCJ160A', 'SMCJ160CA')}
    for name, drawing, footprint, fields in [*PARTS, *series()]:
        old = there.get(name, dict(name=name, value=name, prefix='D', fields=dict(source='ctrlLIBRARY, Diode_TVS')))
        kept = old['fields']
        if name in ('SMAJ14A', 'SMAJ58A', 'SMBJ30A', 'SMBJ7.0A', 'SMF28A'): fields = {k: v for k, v in fields.items() if k not in ('manufacturer', 'datasheet')}
        old['fields'] = {**kept, **fields}
        old.update(drawing)
        if footprint: old['footprint'] = footprint
        there[name] = old
    lib['symbols'] = sorted(there.values(), key=lambda s: s['name'])
    write_library(lib, os.path.join(PACK, 'Diode_TVS.ctrllib'))
    print(len(lib['symbols']), 'symbols in Diode_TVS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
