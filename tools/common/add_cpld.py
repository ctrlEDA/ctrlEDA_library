#!/usr/bin/env python3
"""Adds the library Microchip_CPLD to the pack Common: the ATF1504 of Microchip (once Atmel), 64 macrocells, in all its cases.

  tools/common/add_cpld.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

The pins are the tables "Dedicated Pinouts" and "I/O Pinouts" of the datasheets 0950P (ATF1504AS, ATF1504ASL) and DS20006185A (ATF1504ASV, ATF1504ASVL).
"""
import sys

import add_parts
from add_parts import I, IO, P, PI, box

NC = 'no_connect'
# Macrocells 1 to 64: the pin of each; 0: the macrocell has no pin in this case.
IO_PINS = {
    'PLCC-44': [12, 0, 11, 9, 8, 0, 0, 7, 0, 0, 6, 0, 0, 5, 0, 4, 21, 0, 20, 19, 18, 0, 0, 17, 16, 0, 0, 0, 0, 14, 0, 13, 24, 0, 25, 26, 27, 0, 0, 28, 29, 0, 0, 0, 0, 31, 0, 32, 33, 0, 34, 36, 37, 0, 0, 38, 39, 0, 0, 0, 0, 40, 0, 41],
    'TQFP-44': [6, 0, 5, 3, 2, 0, 0, 1, 0, 0, 44, 0, 0, 43, 0, 42, 15, 0, 14, 13, 12, 0, 0, 11, 10, 0, 0, 0, 0, 8, 0, 7, 18, 0, 19, 20, 21, 0, 0, 22, 23, 0, 0, 0, 0, 25, 0, 26, 27, 0, 28, 30, 31, 0, 0, 32, 33, 0, 0, 0, 0, 34, 0, 35],
    'PLCC-84': [22, 21, 20, 18, 17, 16, 15, 14, 12, 11, 10, 9, 8, 6, 5, 4, 41, 40, 39, 37, 36, 35, 34, 33, 31, 30, 29, 28, 27, 25, 24, 23, 44, 45, 46, 48, 49, 50, 51, 52, 54, 55, 56, 57, 58, 60, 61, 62, 63, 64, 65, 67, 68, 69, 70, 71, 73, 74, 75, 76, 77, 79, 80, 81],
    'TQFP-100': [14, 13, 12, 10, 9, 8, 6, 4, 100, 99, 98, 97, 96, 94, 93, 92, 37, 36, 35, 33, 32, 31, 30, 29, 25, 23, 21, 20, 19, 17, 16, 15, 40, 41, 42, 44, 45, 46, 47, 48, 52, 54, 56, 57, 58, 60, 61, 62, 63, 64, 65, 67, 68, 69, 71, 73, 75, 76, 79, 80, 81, 83, 84, 85],
}
SPECIAL = {3: 'PD1', 8: 'TDI', 32: 'TMS', 35: 'PD2', 48: 'TCK', 56: 'TDO', 64: 'GCLK3'}
# GCLK1, OE1, GCLR, OE2/GCLK2 | ground | supply inside | supply of the outputs | not connected
FIXED = {
    'PLCC-44': ((43, 44, 1, 2), (10, 22, 30, 42), (3, 15, 23, 35), (), ()),
    'TQFP-44': ((37, 38, 39, 40), (4, 16, 24, 36), (9, 17, 29, 41), (), ()),
    'PLCC-84': ((83, 84, 1, 2), (7, 19, 32, 42, 47, 59, 72, 82), (3, 43), (13, 26, 38, 53, 66, 78), ()),
    'TQFP-100': ((87, 88, 89, 90), (11, 26, 38, 43, 59, 74, 86, 95), (39, 91), (3, 18, 34, 51, 66, 82), (1, 2, 5, 7, 22, 24, 27, 28, 49, 50, 53, 55, 70, 72, 77, 78)),
}
FOOTPRINT = {'PLCC-44': 'PLCC-44_16.6x16.6mm_P1.27mm', 'TQFP-44': 'TQFP-44_10x10mm_P0.8mm', 'PLCC-84': 'PLCC-84_29.3x29.3mm_P1.27mm', 'TQFP-100': 'TQFP-100_14x14mm_P0.5mm'}
SHEET = {'AS': 'https://ww1.microchip.com/downloads/en/DeviceDoc/Atmel-0950-CPLD-ATF1504AS(L)-Datasheet.pdf', 'ASV': 'https://ww1.microchip.com/downloads/en/DeviceDoc/ATF1504ASV-ATF1504ASVL-Data-Sheet-20006185A.pdf'}


def cpld(mpn, case, text, sheet, split):
    """split: the supply of the outputs has pins of its own (5 V chips with 84 and 100 pins)."""
    fast, ground, inside, outputs, free = FIXED[case]
    cell = {mc + 1: number for mc, number in enumerate(IO_PINS[case]) if number}
    assert sorted([*cell.values(), *fast, *ground, *inside, *outputs, *free]) == list(range(1, int(case.split('-')[1]) + 1)), case
    name = lambda mc: f'MC{mc}' + (f'/{SPECIAL[mc]}' if mc in SPECIAL else '')
    block = lambda first: [(cell[mc], name(mc), IO) for mc in range(first, first + 16) if mc in cell and SPECIAL.get(mc) not in ('TDI', 'TMS', 'TCK', 'TDO')]
    jtag = [(cell[mc], name(mc), IO) for mc in (48, 8, 32, 56)]
    left = [*((n, t, I) for n, t in zip(fast, ('GCLK1', 'OE1', 'GCLR', 'OE2/GCLK2'))), None, *block(1), None, *block(17)]
    supply = [(n, ('VCCINT' if split else 'VCC'), PI) for n in inside] + [(n, ('VCCIO' if split else 'VCC'), PI) for n in outputs]
    pins = f"{sum(1 for _ in cell)} I/O and 4 inputs"
    symbol = box(mpn, 'U', FOOTPRINT[case], left, [*jtag, None, *block(33), None, *block(49)], supply, [(n, 'GND', PI) for n in ground], half=len(supply) + 7, manufacturer='Microchip', mpn=mpn,
                 description=f'CPLD, 64 macrocells, {pins}, {text}, programmed in the circuit over JTAG, {case}', keywords='cpld programmable logic atmel atf1504 jtag macrocell epm7064 max7000', datasheet=sheet)
    # Pins that are not connected inside the case lie in the box and are not shown.
    symbol['pins'] += [dict(number=str(n), name='NC', type=NC, length=0, at=[0, 0], angle=0, hidden=True) for n in free]
    return symbol


A, V = SHEET['AS'], SHEET['ASV']
CHIPS = [(f'ATF1504AS-10{code}', case, '5 V, 10 ns', A, len(case) > 7 or '84' in case) for code, case in (('AU44', 'TQFP-44'), ('JU44', 'PLCC-44'), ('JU84', 'PLCC-84'), ('AU100', 'TQFP-100'))]
CHIPS += [(f'ATF1504AS-7{code}', case, '5 V, 7.5 ns, 0 to 70 °C', A, '100' in case) for code, case in (('AX44', 'TQFP-44'), ('JX44', 'PLCC-44'), ('AX100', 'TQFP-100'))]
CHIPS += [(f'ATF1504ASL-25{code}', case, '5 V, 25 ns, low power', A, '100' in case) for code, case in (('AU44', 'TQFP-44'), ('JU44', 'PLCC-44'), ('AU100', 'TQFP-100'))]
CHIPS += [(f'ATF1504ASV-15{code}', case, '3.0 V to 3.6 V, 15 ns', V, False) for code, case in (('AU44', 'TQFP-44'), ('JU44', 'PLCC-44'), ('AU100', 'TQFP-100'))]
CHIPS += [(f'ATF1504ASVL-20{code}', case, '3.0 V to 3.6 V, 20 ns, low power', V, False) for code, case in (('AU44', 'TQFP-44'), ('JU44', 'PLCC-44'), ('AU100', 'TQFP-100'))]
add_parts.SYMBOLS = {'Microchip_CPLD': [cpld(*chip) for chip in CHIPS]}


def plcc(count, body, over, contact):
    """PLCC from the drawings 44J and 84J of the datasheet (JEDEC MS-018): the middles of the limits. body: D1, over: D across the leads, contact: D2 between the lines
    where the leads touch the board. The other dimensions are the same in both: A 4.38, A1 2.67, B 0.74, B1 0.43, thickness 0.254, the corner 1.14, the others 0.5."""
    side, lines = count // 4, ['black', f'mould {body} {body} 0.75 2.54 4.38 5 1.14 0.5 1.14', f'dimple 0 {-body / 2 + 2.3:.3f} 0.6 0.1']
    for i in range(side):
        at, far = (i - (side - 1) / 2) * 1.27, contact / 2
        for x, y, turn in ((far, at, 0), (at, -far, 90), (-far, at, 180), (at, far, 270)):
            lines.append(f'jlead {x:.3f} {y:.3f} {turn} 0.74 0.43 0.254 {(over - contact) / 2:.3f} 2.67 1.6 0.3')
    return '\n'.join(lines) + '\n'


MODEL = {'PLCC-44': plcc(44, 16.586, 17.526, 15.494), 'PLCC-84': plcc(84, 29.312, 30.226, 28.194)}
add_parts.SHAPES = {FOOTPRINT[case]: text for case, text in MODEL.items()}
add_parts.FOOTPRINTS = {'Package_QFP': [(f'Package_QFP/{FOOTPRINT[c]}', None) for c in ('TQFP-44', 'TQFP-100')], 'Package_LCC': [(f'Package_LCC/{FOOTPRINT[c]}', FOOTPRINT[c]) for c in MODEL]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
