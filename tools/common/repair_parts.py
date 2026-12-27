#!/usr/bin/env python3
"""Corrects parts of the pack Common: pins, names, packages, missing footprints and 3D models. Running it again changes nothing.

  repair_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

Run it after add_parts.py and add_protection.py. After it run tools/own_packs.py, which writes the checksums.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from library_files import read_models, write_library, write_models   # noqa: E402
from add_protection import diode, dot, line, nm, pin   # noqa: E402

PACK = os.path.join(HERE, '..', '..', 'packs', 'Common')
LICENSE = 'CC-BY-SA-4.0 with the KiCad library exception for designs'


# ---- drawings ---------------------------------------------------------------------------------------------------------------------------------
def schottky(x):
    """The ends of the bar of a Schottky diode at x, bent the opposite way."""
    w, b = 0.95, 0.4
    return line((x - b, -w + b), (x - b, -w), (x, -w)) + line((x, w), (x + b, w), (x + b, w - b))


def pair(kind, bent):
    """Two diodes in SOT-23: pins 1 and 2 at the left, their common pin 3 at the right. kind: series, cathode (common cathode), anode (common anode)."""
    ways = dict(series=(1, -1), cathode=(1, 1), anode=(-1, -1))[kind]
    names = dict(series=('A1', 'K2', 'K1/A2'), cathode=('A1', 'A2', 'K'), anode=('K1', 'K2', 'A'))[kind]
    graphics = line((2.54, 2.54), (2.54, -2.54)) + line((2.54, 0), (3.81, 0)) + dot(2.54, 0)
    for y, d in zip((2.54, -2.54), ways):
        body = line((-0.95 * d, -0.95), (-0.95 * d, 0.95), (0.95 * d, 0), (-0.95 * d, -0.95)) + line((0.95 * d, -0.95), (0.95 * d, 0.95)) + (schottky(0.95 * d) if bent else [])
        graphics += [dict(line=[g['line'][0], g['line'][1] + nm(y), g['line'][2], g['line'][3] + nm(y)]) for g in body]
        graphics += line((-3.81, y), (-0.95, y)) + line((0.95, y), (2.54, y))
    return dict(graphics=graphics, hide_pin_names=True, pins=[pin(1, names[0], -6.35, 2.54, 0), pin(2, names[1], -6.35, -2.54, 0), pin(3, names[2], 6.35, 0, 180)])


# ---- corrections of symbols -------------------------------------------------------------------------------------------------------------------
def draw(drawing, **fields):
    def change(s):
        s.pop('units', None); s.pop('hide_pin_names', None); s.update(drawing); s['fields'].update(fields)
    return change


def names(**new):
    """New names of pins: p2='B1'."""
    def change(s):
        for p in s['pins']: p['name'] = new.get('p' + p['number'], p['name'])
    return change


def types(**new):
    def change(s):
        for p in s['pins']: p['type'] = new.get('p' + p['number'], p['type'])
    return change


def drain_on_the_tab(first):
    """The numbers of drain and source by their names: first=2 for DPAK (drain 2, the tab), 3 for SOT-23 (drain 3)."""
    def change(s):
        for p in s['pins']:
            if p['name'] == 'D': p['number'] = str(first)
            if p['name'] == 'S': p['number'] = str(5 - first)
    return change


def footprint(name): return lambda s: s.update(footprint=name)


def fields(**new): return lambda s: s['fields'].update(new)


def drop(test):
    def change(s): s['pins'] = [p for p in s['pins'] if not test(p)]
    return change


def add(number, name, kind, where=None, hidden=False):
    """One more pin: under the box of the symbol, in the first free place; where: (x, y, angle) in mm."""
    def change(s):
        s['pins'] = [p for p in s['pins'] if p['number'] != number]
        if where: x, y, angle = where
        else:
            low = min([min(g['rect'][1], g['rect'][3]) for g in s['graphics'] if 'rect' in g] or [min(p['at'][1] for p in s['pins'])]) / 1e6
            taken = {(round(p['at'][0] / 1e6, 2)) for p in s['pins'] if p['angle'] == 90}
            y = -2.54 * -(-(-low + 2.54) // 2.54); angle = 90
            x = 0 if hidden else next(v for v in (0, 2.54, -2.54, 5.08, -5.08, 7.62, -7.62, 10.16) if v not in taken)
            new = dict(number=number, name=name, type=kind, length=nm(low - y), at=[nm(x), nm(y)], angle=90)
            if hidden: new['hidden'] = True
            s['pins'].append(new); return
        s['pins'].append(pin(number, name, x, y, angle, kind))
    return change


def row(number, name):
    """One more pin of a connector, under its last contact."""
    def change(s):
        s['pins'] = [p for p in s['pins'] if p['number'] != number]
        last = min(s['pins'], key=lambda p: p['at'][1])
        s['pins'].append({**last, 'number': number, 'name': name, 'at': [last['at'][0], last['at'][1] - nm(2.54)]})
        for g in s['graphics']:            # the box, if there is one, grows with it
            if 'rect' in g and abs(g['rect'][3] - g['rect'][1]) > nm(2.6) and min(g['rect'][1], g['rect'][3]) > last['at'][1] - nm(2.54):
                g['rect'] = [g['rect'][0], max(g['rect'][1], g['rect'][3]), g['rect'][2], last['at'][1] - nm(3.81)]
    return change


def bridge(plus, minus, a, b):
    """The numbers of a bridge rectifier: + at the right of the drawing, - at the left."""
    def change(s):
        for p in s['pins']:
            x, y = p['at']
            p['number'], p['name'] = (plus, '+') if x > 0 else (minus, '-') if x < 0 else (a, '~') if y > 0 else (b, '~')
    return change


def boxed(left, right, top, bottom, half):
    """Draws the pins of a symbol round a new box, by their names; '' leaves a place free. half: half of its width in mm."""
    def change(s):
        by = {}
        for p in s['pins']: p.pop('hidden', None); by.setdefault(p['name'], []).append(p)
        for group in by.values(): group.sort(key=lambda p: int(p['number']))
        sides = [[p for name in side for p in (by.pop(name) if name else [None])] for side in (left, right, top, bottom)]
        assert not by, by.keys()
        rows = max(len(sides[0]), len(sides[1])); high = 1.27 * (rows + 1 + (rows + 1) % 2)
        for side, sign, angle in ((sides[0], -1, 0), (sides[1], 1, 180)):
            for i, p in enumerate(side):
                if p: p.update(at=[nm(sign * (half + 2.54)), nm(high - 2.54 * (i + 1))], angle=angle, length=nm(2.54))
        for side, sign, angle in ((sides[2], 1, 270), (sides[3], -1, 90)):
            for i, p in enumerate(side):
                if p: p.update(at=[nm(2.54 * (i - len(side) // 2)), nm(sign * (high + 2.54))], angle=angle, length=nm(2.54))
        s['graphics'] = [dict(filled=False, rect=[nm(-half), nm(high), nm(half), nm(-high)])]
    return change


def octal_flash(s):
    """Twenty-four balls of an octal flash; it was drawn as a flash of four data lines."""
    left = [('C2', '~{CS}', 'input'), ('B2', 'SCLK', 'input'), ('A4', '~{RESET}', 'input'), ('C3', 'DQS', 'bidirectional')]
    right = [(b, f'SIO{i}', 'bidirectional') for i, b in enumerate(('D3', 'D2', 'C4', 'D4', 'D5', 'E3', 'E2', 'E1'))]
    pins = [pin(n, name, -12.7, 8.89 - 2.54 * i, 0, kind) for i, (n, name, kind) in enumerate(left)] + [pin(n, name, 12.7, 8.89 - 2.54 * i, 180, kind) for i, (n, name, kind) in enumerate(right)]
    pins += [pin(n, name, x, 13.97, 270, 'power_in') for n, name, x in (('B4', 'VCC', -2.54), ('D1', 'VCCQ', 0), ('E4', 'VCCQ', 2.54))]
    pins += [pin(n, name, x, -13.97, 90, 'power_in') for n, name, x in (('B3', 'GND', -2.54), ('C1', 'GNDQ', 0), ('E5', 'GNDQ', 2.54))]
    for n in ('A2', 'A3', 'A5', 'B1', 'B5', 'C5'): pins.append({**pin(n, 'DNU', -12.7, -8.89, 0, 'no_connect'), 'hidden': True})
    s.update(pins=pins, graphics=[dict(filled=False, rect=[nm(-10.16), nm(11.43), nm(10.16), nm(-11.43)])])


def optocoupler(s):
    s['pins'] = [p for p in s['pins'] if not p.get('hidden')]
    names(p1='A', p3='K', p4='GND', p5='VO', p6='VCC')(s); types(p4='power_in', p5='open_collector', p6='power_in')(s)
    s['hide_pin_names'] = True


def power_step(s):
    """The symbol counted three pads more than the case has; pads that are one with another on the board have no pin of their own."""
    if any(p['number'] == '102' for p in s['pins']):
        s['pins'] = [p for p in s['pins'] if p['number'] not in ('87', '88', '89')]
        for p in s['pins']:
            if int(p['number']) >= 90: p['number'] = str(int(p['number']) - 3)
    joined = {*range(2, 7), *range(25, 33), *range(34, 37), *range(39, 42), *range(44, 47), *range(48, 53), *range(67, 72), *range(73, 76), *range(77, 80), *range(82, 85)}
    s['pins'] = [p for p in s['pins'] if int(p['number']) not in joined]
    kinds = {'VS': 'power_in', 'GND': 'power_in', 'VDDIO': 'power_in', 'VREG': 'passive', 'SDI': 'input', 'CK': 'input', '~{CS}': 'input', 'STCK': 'input', 'SW': 'input', 'ADCIN': 'input', 'SDO': 'output', '~{FLAG}': 'open_collector', '~{BUSY}SYNC': 'open_collector'}
    for p in s['pins']: p['type'] = kinds.get(p['name'], 'passive')


def unnumbered(s):
    for i, p in enumerate(s['pins']): p['number'] = str(i + 1)


def fpc_15(s):
    """Fifteen contacts; the second pins of the same contacts and the supplier's own fields go."""
    s['pins'] = [p for p in s['pins'] if '_' not in p['number']]


FLASH = dict(p2='DO(IO1)', p5='DI(IO0)', p8='VCC')
SOT_PAIR = dict(manufacturer='STMicroelectronics')
SYMBOLS = {
    'Diode': {
        'BAS40-04': [draw(pair('series', True), description='Two Schottky diodes in series, 40 V, 0.2 A, SOT-23')],
        'BAS40-04LT1G': [draw(pair('series', True), description='Two Schottky diodes in series, 40 V, 120 mA, SOT-23')],
        'BAS40-05-7-F': [draw(pair('cathode', True))], 'BAS40-06LT1G': [draw(pair('anode', True))],
        'BAV99LT3G': [draw(pair('series', False), description='Two switching diodes in series, 100 V, 215 mA, 6 ns, SOT-23')],
        'BAR43AFILM': [draw(pair('anode', True), description='Two Schottky diodes with a common anode, 30 V, 100 mA, SOT-23', **SOT_PAIR)],
        'BAR43CFILM': [draw(pair('cathode', True), description='Two Schottky diodes with a common cathode, 30 V, 100 mA, SOT-23', **SOT_PAIR)],
        'BAR43SFILM': [draw(pair('series', True), description='Two Schottky diodes in series, 30 V, 100 mA, SOT-23', **SOT_PAIR)],
        'BAS40LT1G': [add('2', 'NC', 'no_connect', hidden=True)],
        'MB2S': [bridge('3', '4', '1', '2'), footprint('TO-269AA'), fields(description='Bridge rectifier 200 V, 0.5 A, TO-269AA')],
        'DF02S': [names(p3='~', p4='~'), fields(description='Bridge rectifier 200 V, SDIP-4L', datasheet='')], 'HD04-T': [names(p3='~', p4='~')],
    },
    'Transistor_FET': {'AOD4185': [drain_on_the_tab(2)], 'WSF3087': [drain_on_the_tab(2)], 'FDN5618P': [drain_on_the_tab(3)]},
    'Transistor_BJT': {'MMDT5401': [names(p2='B1')]},
    'Memory': {
        'W25Q128JVSIQ': [names(p1='~{CS}', p3='~{WP}(IO2)', p7='~{HOLD}(IO3)', **FLASH)],
        'MX25UW25645GXDI00': [octal_flash],
        'W25Q128JWPIQ': [names(p7='~{HOLD}/~{RESET}(IO3)', **FLASH), add('9', 'EP', 'passive')], 'W25Q256JWEIQ': [names(p7='~{HOLD}/~{RESET}(IO3)', **FLASH), add('9', 'EP', 'passive')],
    },
    'Regulator_Switching': {
        'LMR33630': [names(p3='EN')], 'LMR33630ADDAR': [names(p3='EN')],
        'MP8007': [drop(lambda p: p['name'] in ('NC', 'EP')), boxed(['VDD', 'DET', 'CLASS', 'FTY', 'AUX', '', 'VSS'], ['SW', '', 'VCC', 'FB1', 'FB2', 'ILIM', 'MODE', 'PG', 'T2P'], [], ['RTN', 'GND', 'AGND'], 12.7)] + [add(n, 'NC', 'no_connect', hidden=True) for n in ('3', '11', '14', '15', '19', '22', '28')] + [add('29', 'EP', 'passive')]},
    'TI_MCU': {'CC2652P7': [add(n, 'NC', 'no_connect', hidden=True) for n in '34']},
    'Regulator_Linear': {'AP7331-WG-7': [footprint('SOT-23-5')], 'ST1L05APU33R': [add(n, 'NC', 'no_connect', hidden=True) for n in ('1', '4', '5')]},
    'Analog_ADC': {'ADS1115IDGS': [names(p2='ALERT/RDY')]},
    'Logic': {n: [add('1', 'NC', 'no_connect', hidden=True), lambda s: s.update(value=s['name'])] for n in ('74AUC1G07', '74AUP1G07', '74LVC1G07')},
    'Battery_Management': {'STC3x': [lambda s: [p.update(number='3', type='input') for p in s['pins'] if p['name'] == 'ADDR']]},
    'Converter_DCDC': {'B0505XT-1WR3': [lambda s: [p.update(number='8') for p in s['pins'] if p['name'] == 'NC'], types(p2='power_in')]},
    'Interface_CAN': {'LT3960': [drop(lambda p: p['number'] == '9' and p['name'] == 'GND'), types(p9='bidirectional', p10='bidirectional')]},
    'Interface_Ethernet': {'IP178GI': [drop(lambda p: p['name'] in ('FX_DUPLEX6', 'FX_DUPLEX7')), names(p49='LINK_LED1/FX_DUPLEX7', p50='LINK_LED0/FX_DUPLEX6')]},
    'Interface_Fieldbus': {'ST7540': [add('2', 'REG_DATA', 'input'), add('18', 'PA_IN+', 'input'), add('20', 'SVSS', 'power_in'), add('29', 'EP', 'passive')]},
    'Isolator': {'VOM453T': [optocoupler]},
    'Driver_FET': {'2ED2108S06F': [footprint('SOIC-8_3.9x4.9mm_P1.27mm')]},
    'Driver_Motor': {'powerSTEP01': [power_step, boxed(
        ['~{CS}', 'CK', 'SDI', 'SDO', 'VDDIO', '', '~{BUSY}SYNC', '~{FLAG}', 'STCK', 'SW', '~{STBY}\\RESET', '', 'ADCIN', 'OSCIN', 'OSCOUT', '', 'VCC', 'VCCREG', 'VSREG', 'VREG', '', 'VBOOT', 'CP'],
        ['OUT_A+', '', 'OUT_A-', '', 'OUT_B+', '', 'OUT_B-', '', 'SENSEA_S', 'SENSEB_S'], ['VS'], ['GND', '', 'SENSEA_P', '', 'SENSEB_P'], 33.02)]},
    'Sensor_Audio': {'ICS-43434': [types(p6='tri_state')]},   # two of them share the line
    'Sensor_Environment': {
        'SCD4x': [drop(lambda p: p['name'] == 'NC')],   # the pads that must stay open have no pins, as in the KiCad libraries
        **{n: [lambda s: [p.update(number='4', name='R') for p in s['pins'] if p['number'] == '2' and p.get('hidden')], types(p2='power_in', p4='passive', p7='passive'), lambda s: [p.pop('hidden', None) for p in s['pins']]] for n in ('SGP40', 'SGP41')},
        'AGS10': [footprint(''), lambda s: s['fields'].pop('supplier_pn', None)]},
    'Amplifier_Audio': {n: [footprint('TO-220-15_P2.54x5.08mm_StaggerOdd_Lead4.58mm_Vertical'), names(p14='OUT')] for n in ('TDA7293', 'TDA7294')},
    'Connector': {'BM04B-SRSS-TB(LF)(SN)': [row('MP', 'MP')]},
    'Connector_FPC': {'FPC_10_0,5_bottom': [row('MP', 'MP')], 'FPC_40_0,5_top': [row('MP', 'MP')],
                      '1-1734248-5': [fpc_15, footprint(''), fields(manufacturer='TE Connectivity', mpn='1-1734248-5', description='FPC connector, 15 contacts, 1 mm')]},
    'Connector_PinHeader': {'Conn_01x06_MountingPin': [footprint('')]},
    'Connector_Terminal': {'terminal_3': [unnumbered]},
    'Antenna': {'ANT': [lambda s: [p.update(number=n) for p, n in zip([p for p in s['pins'] if p['name'].startswith('Dummy')], '23')]]},
    'RF': {'SKY13317-373': [footprint('')]},
    'Mechanical': {'CX9628-AL': [add('2', 'NC', 'no_connect', hidden=True), add('8', 'NC', 'no_connect', hidden=True)]},
}

# ---- footprints of KiCad that symbols ask for and the pack has not: library -> (folder/name, 3D model of another case that looks the same, or a shape) -------------
BOSCH, SENSIRION = 'Package_LGA/Bosch_LGA-8_', 'Sensor_Humidity/Sensirion_DFN-'
FOOTPRINTS = {
    'Diode': [('Package_TO_SOT_SMD/TO-269AA', None), ('Diode_SMD/D_SOD-123', None), ('Diode_THT/D_DO-201AD_P15.24mm_Horizontal', None), ('Diode_THT/D_DO-41_SOD81_P10.16mm_Horizontal', None)],
    'Package_TO_SOT': [('Package_TO_SOT_THT/TO-220-3_Vertical', None), ('Package_TO_SOT_THT/TO-220-15_P2.54x5.08mm_StaggerOdd_Lead4.58mm_Vertical', ['body 8.89 -7.2 19.8 5.0 4.5 22', *(f'pin {1.27 * i:.2f} {-5.08 * (i % 2):.2f} 0.7 0.5 -3 6' for i in range(15))])],
    'Package_SO': [('Package_SO/TSSOP-10_3x3mm_P0.5mm', None), ('Package_SO/TSSOP-16_4.4x5mm_P0.65mm', None), ('Package_SO/SOP-8_6.62x9.15mm_P2.54mm', 'Package_SO/SOP-8_6.605x9.655mm_P2.54mm')],
    'Package_QFP': [('Package_QFP/TQFP-32_7x7mm_P0.8mm', None)],
    'Package_DFN_QFN': [('Package_DFN_QFN/QFN-32-1EP_5x5mm_P0.5mm_EP3.3x3.3mm_ThermalVias', None), ('Package_DFN_QFN/QFN-48-1EP_7x7mm_P0.5mm_EP5.3x5.3mm', 'Package_DFN_QFN/QFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm'),
                        ('Package_DFN_QFN/QFN-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm_ThermalVias', 'Package_DFN_QFN/QFN-32-1EP_5x5mm_P0.5mm_EP3.7x3.7mm'),
                        ('Package_DFN_QFN/TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm', 'Package_DFN_QFN/TQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm'),
                        ('Package_DFN_QFN/VQFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm', 'Package_DFN_QFN/QFN-48-1EP_7x7mm_P0.5mm_EP5.15x5.15mm')],
    'Sensor_Environment': [(BOSCH + '2.5x2.5mm_P0.65mm_ClockwisePinNumbering', None), (BOSCH + '2x2.5mm_P0.65mm_ClockwisePinNumbering', None), (BOSCH + '3x3mm_P0.8mm_ClockwisePinNumbering', None),
                           (SENSIRION + '8-1EP_2.5x2.5mm_P0.5mm_EP1.1x1.7mm', (2.5, 2.5, 0.9)), (SENSIRION + '4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad', (1.5, 1.5, 0.5)), (SENSIRION + '4-1EP_2x2mm_P1mm_EP0.7x1.6mm', (2, 2, 0.75))],
    'Inductor': [('Inductor_SMD/L_Bourns_SRN8040TA', (8.0, 8.0, 4.0))],
    'Fuse': [('Fuse/Fuse_2920_7451Metric', (7.98, 5.44, 1.8))],
    'Infrared': [('OptoDevice/Everlight_IRM-H6xxT', (4.0, 5.0, 3.0))],
    'Sensor_Optical': [('OptoDevice/Lite-On_LTR-303ALS-01', (2.0, 2.0, 0.7))],
    'Mechanical': [('Jumper/SolderJumper-3_P2.0mm_Open_TrianglePad1.0x1.5mm', None)],
    'Valve': [('Valve/Valve_Noval_P', ['tube -7.62 -5.08 10.9 2 49']), ('Valve/Valve_Octal', ['tube -7.62 -7.62 16 2 14', 'tube -7.62 -7.62 16.5 14 98'])],
}
# ---- 3D models for footprints that had none: library -> name: the model of KiCad (folder/name), or (width, height, how tall[, middle x, y[, from z]]) of a simple shape ---------
SO, TO = 'Package_SO/', 'Package_TO_SOT_SMD/'
MODELS = {
    'Antenna': {'ANT_0603': (1.6, 0.8, 0.4)},
    'Battery': {'BatteryHolder_Keystone_3000_1x12mm': 'Battery/BatteryHolder_Keystone_3000_1x12mm'},
    'Connector': {'JST_SH_BM04B-SRSS-TB_1x04-1MP_P1.00mm_Vertical': 'Connector_JST/JST_SH_BM04B-SRSS-TB_1x04-1MP_P1.00mm_Vertical'},
    'Connector_FPC': {'FPC_10_0,5_bottom': (10.6, 5.4, 2.0, 0, -0.7), 'TE_4-1734839-0_1x40-1MP_P0.5mm_Horizontal': (25.6, 5.4, 2.0, 0, -1.2)},
    'Connector_PinHeader': {'PinSocket_2x10_P2.54mm_Vertical_H5.0': (5.08, 25.4, 5.0, -1.27, -11.43)} | {n: f'Connector_PinHeader_2.54mm/{n}' for n in ('PinHeader_1x06_P2.54mm_Horizontal', 'PinHeader_1x07_P2.54mm_Horizontal')} | {n: f'Connector_PinSocket_2.54mm/{n}' for n in ('PinSocket_2x16_P2.54mm_Vertical', 'PinSocket_2x17_P2.54mm_Vertical', 'PinSocket_2x18_P2.54mm_Vertical')},
    'Connector_USB': {'MOLEX_USB_67298-4090': (14.4, 17.2, 7.0, 0, -1.6)},
    'Diode': {'Diode_Bridge_OnSemi_SDIP-4L': 'Diode_SMD/Diode_Bridge_OnSemi_SDIP-4L'},
    'ESP32_Module': {'ESP32-WROOM-32U': 'RF_Module/ESP32-WROOM-32U'},
    'Inductor': {'L_0201': 'Inductor_SMD/L_0201_0603Metric', 'L_0806_2016': (2.0, 1.6, 1.0), 'L_FNR4030S': (4.0, 4.0, 3.0), 'L_Coilcraft_XAL5050-XXX': 'Inductor_SMD/L_Coilcraft_XAL5050-XXX'},
    'LED': {'LED_1010': (1.0, 1.0, 0.65), 'APA-102-1515-256': (1.5, 1.5, 0.55), 'WS2812D-F5': ['tube 1.905 0 2.9 1 2', 'tube 1.905 0 2.5 2 8.6']},
    'Package_BGA': {'BGA-24_6x8mm_Layout5x5_P1.0mm': (6.0, 8.0, 1.2)},
    'Package_DIP': {'DIP-4_W7.62mm_SMDSocket_SmallPads': 'Package_DIP/DIP-4_W7.62mm_SMDSocket', 'DIP-6 SMD': (6.4, 7.1, 3.5), 'MiniDIP': (4.7, 3.9, 2.5)},
    'Package_QFP': {n: f'Package_QFP/{n}' for n in ('LQFP-128_14x14mm_P0.4mm', 'LQFP-48_7x7mm_P0.5mm')},
    'Package_SO': {'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.71x3.4mm_ThermalVias': SO + 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm', 'TSSOP-8_Pitch-0.65mm_Dimensions-4.40x3.00x1.20mm': SO + 'TSSOP-8_4.4x3mm_P0.65mm'},
    'Package_TO_SOT': {'SOT-353_SC-70-5': TO + 'SOT-353_SC-70-5', 'SOT-89-3': TO + 'SOT-89-3', 'TO-263-7': TO + 'TO-263-7_TabPin8', 'TSOT-23': TO + 'TSOT-23', 'TSOT-23-3': TO + 'TSOT-23', 'TSOT-23-6': TO + 'TSOT-23-6'},
    'RaspberryPi': {'CM5_A': (40, 55, 2.7, 16.5, 24, 1.5), 'Raspberry-Pi-4-Compute-Module': (40, 55, 2.7, 16.5, 24, 1.5)},
    'Relay': {'Relay_DPDT_Omron_G6K-2F-Y': 'Relay_SMD/Relay_DPDT_Omron_G6K-2F-Y'},
    'Resistor': {'R_0201': 'Resistor_SMD/R_0201_0603Metric', 'R_Array_Concave_4x0402': 'Resistor_SMD/R_Array_Concave_4x0402'},
    'Sensor_Audio': {'InvenSense_ICS-43434-6_3.5x2.65mm': 'Sensor_Audio/InvenSense_ICS-43434-6_3.5x2.65mm'},
    'Sensor_Environment': {'SHT4x': (1.5, 1.5, 0.5)},
}
# ---- what was missing in the texts: name -> (description, manufacturer, order number, datasheet); None leaves what is there -----------------------------------
TEXTS = {
    'SHT4x': ('Humidity and temperature sensor, I2C (0x44), 1.8 % RH, 0.2 K, DFN-4', 'Sensirion', 'SHT40-AD1B-R3', None), 'SCD4x': (None, 'Sensirion', 'SCD41-D-R2', None), 'SGP41': (None, 'Sensirion', 'SGP41-D-R4', None),
    'LPS22DF': (None, 'STMicroelectronics', 'LPS22DFTR', None), 'ICS-43434': (None, 'TDK InvenSense', 'ICS-43434', None),
    'MV253-5,08-V': ('Terminal block, 3 contacts, 5.08 mm, standing', 'Euroclamp', 'MV253-5,08-V', None),
    'PV2-3,5': ('Pluggable terminal, header, 2 contacts, 3.5 mm', None, None, None), 'PV3-3,5': ('Pluggable terminal, header, 3 contacts, 3.5 mm', None, None, None),
    'CEM35-V': ('Contacts of the DIN rail housing CEM35, 4 x 3', 'Euroclamp', 'CEM35-V', None),
    'USB_67298-4090': ('USB 2.0 Type-A receptacle, two ports, angled, through-hole', 'Molex', '67298-4090', None),
    '1N4148W': ('Switching diode 75 V, 150 mA, SOD-123', None, None, 'https://www.diodes.com/assets/Datasheets/ds30086.pdf'), 'BAV21': ('Switching diode 200 V, 250 mA', None, None, None),
    'SSD1963': ('Display controller with a frame buffer of 1215 kB, up to 864 x 480, parallel MCU interface', 'Solomon Systech', 'SSD1963QL9', None),
    '2ED2108S06F': ('Half-bridge gate driver 650 V, bootstrap diode built in, DSO-8', 'Infineon', '2ED2108S06FXUMA1', None), 'IR2104': ('Half-bridge gate driver 600 V', 'Infineon', 'IR2104', None),
    'ESP32-C3Fx4': ('MCU RISC-V 160 MHz, WiFi and Bluetooth LE, 4 MB flash in the case, QFN-32', 'Espressif', 'ESP32-C3FH4', None),
    'ESP32-S3-WROOM': ('Module ESP32-S3, WiFi and Bluetooth LE', 'Espressif', None, 'https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf'),
    'ESP32-WROOM-32U-N16': ('Module ESP32, WiFi and Bluetooth, connector for an antenna', 'Espressif', 'ESP32-WROOM-32U-N16', 'https://www.espressif.com/sites/default/files/documentation/esp32-wroom-32d_esp32-wroom-32u_datasheet_en.pdf'),
    'CH340T': ('USB to UART bridge, SSOP-20', 'WCH', 'CH340T', None), 'CX9628-AL': ('Transformer, SMD', 'Coilcraft', 'CX9628-AL', None),
    '24LCxxx': ('Serial EEPROM, I2C', 'Microchip', None, None), 'ATMEGA328P': ('MCU AVR 8 bit, 20 MHz, 32 kB flash, 2 kB SRAM, TQFP-32', 'Microchip', 'ATMEGA328P-AU', 'https://ww1.microchip.com/downloads/en/DeviceDoc/ATmega48A-PA-88A-PA-168A-PA-328-P-DS-DS40002061B.pdf'),
    'AP2553W6': ('Power switch with an adjustable current limit, SOT-26', 'Diodes Incorporated', 'AP2553W6-7', None), 'TPS2376': ('PoE powered device controller, IEEE 802.3af', 'Texas Instruments', 'TPS2376', None),
    'ME6210A33PG': ('Linear regulator 3.3 V, SOT-89-3', 'Microne', 'ME6210A33PG', None), 'AP64351': ('Step-down converter 3.5 A, 3.8 V to 40 V', 'Diodes Incorporated', 'AP64351', 'https://www.diodes.com/assets/Datasheets/AP64351.pdf'),
    'TPS54202': ('Step-down converter 2 A, 4.5 V to 28 V, 500 kHz, SOT-23-6', 'Texas Instruments', 'TPS54202DDCR', None), 'R_4x0402': ('Resistor array, 4 x 0402', None, None, None),
    'ACS712': ('Current sensor with a Hall element, isolated, SOIC-8', 'Allegro MicroSystems', None, None), 'DS1307': ('Real-time clock, I2C, 56 bytes of RAM', 'Analog Devices', 'DS1307Z+', 'https://www.analog.com/media/en/technical-documentation/data-sheets/ds1307.pdf'),
    'BC817-40': ('NPN transistor 45 V, 500 mA', None, None, 'https://assets.nexperia.com/documents/data-sheet/BC817_SER.pdf'),
    'ST1L05APU33R': (None, 'STMicroelectronics', 'ST1L05APU33R', 'https://www.st.com/resource/en/datasheet/st1l05.pdf'), 'ST1L05BPUR': (None, 'STMicroelectronics', 'ST1L05BPUR', 'https://www.st.com/resource/en/datasheet/st1l05.pdf'),
    'LT3960': (None, None, None, 'https://www.analog.com/media/en/technical-documentation/data-sheets/lt3960.pdf'), 'BC846B-7-F': (None, None, None, 'https://www.diodes.com/assets/Datasheets/ds11108.pdf'),
    'Battery_CR1220': ('Holder of a coin cell CR1220', 'Keystone', '3000', None), 'FM24CL64B': (None, 'Infineon', 'FM24CL64B-GTR', None), 'SK6812-EC20': (None, 'Opsco', 'SK6812-EC20', None),
    'WE_150060VS73220': ('LED green, 0603, WL-SMCC', 'Würth Elektronik', '150060VS73220', 'https://www.we-online.com/components/products/datasheet/150060VS73220.pdf'), 'WS2812D-F5': (None, 'Worldsemi', 'WS2812D-F5', None),
    'MX25UW25645GXDI00': ('Flash 256 Mbit, 1.8 V, octal SPI, 200 MHz, BGA-24', 'Macronix', 'MX25UW25645GXDI00', None), 'MP8007': (None, 'Monolithic Power Systems', 'MP8007GV-Z', None), 'ST7540': (None, 'STMicroelectronics', 'ST7540', None),
    'STC3x': ('CO2 sensor based on thermal conductivity, I2C, 2.7 V to 5.5 V', 'Sensirion', 'STC31-C-R3', None), 'powerSTEP01': (None, 'STMicroelectronics', 'POWERSTEP01', None),
}
MAKERS = {'Onsemi': 'onsemi', 'ON': 'onsemi', 'DIODES': 'Diodes Incorporated', 'Winbond Elec': 'Winbond', 'Alpha & Omega Semicon': 'Alpha & Omega Semiconductor', 'Winsok Semicon': 'Winsok Semiconductor', 'Vishay Intertech': 'Vishay'}
ONE_PAD = '(footprint "{}" (layer "F.Cu") (pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu")){})'


def upright(x, y, angle, w, h):
    """A pad as it stands on the board: one turned by 90 degrees has its sides the other way round."""
    return (x, y, h, w) if round(angle) % 180 == 90 else (x, y, w, h)


def on_grid(s, step=1270000):
    """Moves a symbol whose pins are all off the grid by the same distance; lengthens single pins that end beside it."""
    off = {(p['at'][0] % step, p['at'][1] % step) for p in s['pins']}
    if len(off) == 1 and off != {(0, 0)}:
        (x, y), = off
        for p in s['pins']: p['at'] = [p['at'][0] - x, p['at'][1] - y]
        for g in s['graphics']:
            for key in ('line', 'rect'):
                if key in g: g[key] = [v - (y if i % 2 else x) for i, v in enumerate(g[key])]
            if 'circle' in g: g['circle'] = [g['circle'][0] - x, g['circle'][1] - y, g['circle'][2]]
            if 'at' in g: g['at'] = [g['at'][0] - x, g['at'][1] - y]
    for p in s['pins']:
        axis, sign = {0: (0, -1), 180: (0, 1), 90: (1, -1), 270: (1, 1)}[p['angle'] % 360]
        rest = p['at'][axis] % step
        if rest and p['at'][1 - axis] % step == 0:
            more = step - rest if sign > 0 else rest
            p['at'][axis] += sign * more; p['length'] += more


def main():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    program, gen3d, kicad, packages3d = sys.argv[1:]
    scratch = tempfile.mkdtemp()
    for library in sorted({os.path.basename(p)[:-len('.ctrllib')] for p in glob.glob(PACK + '/*.ctrllib')} | {*FOOTPRINTS}):
        path = os.path.join(PACK, library)
        if not os.path.exists(path + '.ctrllib'): raise SystemExit(f'no library {library}')
        with open(path + '.ctrllib', encoding='utf-8') as file: lib = json.load(file)
        there = {s['name']: s for s in lib['symbols']}
        for name, changes in SYMBOLS.get(library, {}).items():
            for change in changes: change(there[name])
        checked = json.load(open(os.path.join(HERE, 'checked.json'), encoding='utf-8'))
        for s in lib['symbols']:
            f = s['fields']
            for key, value in zip(('description', 'manufacturer', 'mpn', 'datasheet'), TEXTS.get(s['name'], ())):
                if value and (key == 'description' or not f.get(key)): f[key] = value
            on_grid(s)
            f.pop('checked', None)
            for with_what, names_ in checked.items():
                if s['name'] in names_: f['checked'] = with_what
            if library in ('Diode', 'Diode_Zener', 'LED') and len(s['pins']) == 2 and {p['name'] for p in s['pins']} in ({''}, {'A1', 'A2'}, {'1', '2'}):
                names(p1='K', p2='A')(s); s['hide_pin_names'] = True
            if f.get('manufacturer'): f['manufacturer'] = MAKERS.get(f['manufacturer'].strip(), f['manufacturer'].strip())
            own = (f.get('Type') or f.get('Mfg.part') or '').strip()
            if own and f.get('manufacturer') and not f.get('mpn'): f['mpn'] = own
        work, texts = os.path.join(scratch, library), {}
        have = {f['name']: f for f in lib['footprints']}

        def shape(name, lines):
            with open(os.path.join(work, name + '.txt'), 'w', encoding='utf-8') as file: file.write('\n'.join(lines) + '\n')
            subprocess.run([gen3d, os.path.join(work, name + '.txt'), os.path.join(work, name + '.step'), name], check=True, stdout=subprocess.DEVNULL)
            return f' (model "{name}.step")'

        def simple(name, size, pads):
            w, h, tall, x, y, low = (*size, *(0, 0, 0.05)[len(size) - 3:])
            lines = [f'body {x} {y} {w} {h} {low} {tall}']                                     # y down, as in the files of KiCad
            for px, py, pw, ph in pads[:60]: lines.append(f'pin {px} {py} {pw * 0.8:.3f} {ph * 0.8:.3f} 0 0.12')
            r = min(w, h) * 0.06
            lines.append(f'mark {x - w / 2 + 2.5 * r} {y - h / 2 + 2.5 * r} {r} {tall}')
            return shape(name, lines)

        os.makedirs(work)
        for address, other in FOOTPRINTS.get(library, []):
            folder, name = address.split('/')
            with open(f'{kicad}/{folder}.pretty/{name}.kicad_mod', encoding='utf-8') as file: text = file.read()
            if other:
                at = text.find('(model '); text = (text[:at] if at >= 0 else text.rstrip()[:-1]).rstrip()
                if isinstance(other, str):
                    folder, model = other.split('/'); shutil.copy(f'{packages3d}/{folder}.3dshapes/{model}.step', work); text += f' (model "{model}.step"))'
                elif isinstance(other, list): text += shape(name, other) + ')'
                else:
                    pads = [upright(*(float(v or 0) for v in m)) for m in re.findall(r'\(pad "[^"]+"[^(]*\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?[^)]*\)\s*\(size ([-\d.]+) ([-\d.]+)\)', text)]
                    text += simple(name, other, pads) + ')'
            texts[name] = (text, True)
        for name, other in MODELS.get(library, {}).items():
            if isinstance(other, str):
                folder, model = other.split('/'); shutil.copy(f'{packages3d}/{folder}.3dshapes/{model}.step', work); clause = f' (model "{model}.step")'
            elif isinstance(other, list): clause = shape(name, other)
            else: clause = simple(name, (*other[:4], -other[4], *other[5:]) if len(other) > 4 else other, [upright(p['at'][0] / 1e6, -p['at'][1] / 1e6, p.get('rotation', 0), p['size'][0] / 1e6, p['size'][1] / 1e6) for p in have[name]['pads'] if p.get('name')] if len(have[name]['pads']) < 60 else [])
            texts[name] = (ONE_PAD.format(name, clause), False)
        for name, (text, _) in texts.items():
            with open(os.path.join(work, name.replace('/', '_') + '.kicad_mod'), 'w', encoding='utf-8') as file: file.write(text)
        if texts:
            new = os.path.join(scratch, library + '.ctrllib')
            subprocess.run([program, 'convert-kicad', work, '--models', work, '--models', packages3d, '-o', new], check=True, stdout=subprocess.DEVNULL)
            with open(new, encoding='utf-8') as file: made = {f['name']: f for f in json.load(file)['footprints']}
            magic, models = read_models(path + '.ctrlmodels'); new_magic, more = read_models(new[:-len('.ctrllib')] + '.ctrlmodels')
            for name, (_, whole) in texts.items():
                f = made[name]
                if f.get('model') in more: models[f['model']] = more[f['model']]
                elif 'Jumper' not in name: print('no 3D model for', name)
                if whole:
                    f['fields'] = dict(license=LICENSE, source=f'ctrlLIBRARY, {library}; footprint of the KiCad libraries'); have[name] = f
                else: have[name].update({k: v for k, v in f.items() if k.startswith('model')})
            write_models(path + '.ctrlmodels', magic or new_magic, models)
        lib['footprints'] = sorted(have.values(), key=lambda f: f['name'])
        write_library(lib, path + '.ctrllib')
    return 0


if __name__ == '__main__':
    sys.exit(main())
