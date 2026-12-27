#!/usr/bin/env python3
"""Adds the library Memory_SRAM (static RAM for 5 V) and the small parts of the memory modules: a dual buffer with 5 V tolerant inputs, a three-state buffer and two regulators of 1 x 1 mm.

  tools/common/add_memory.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

AS6C62256: the pin table of the datasheet, case sTSOP. LP5907 in X2SON: the table "Pin Functions" of the datasheet. 74LVC2G34 and SN74LVC1G125: the symbols of KiCad.
"""
import sys

import add_parts
from add_parts import I, PI, PO, box
from land_patterns import footprint

T = 'tri_state'
TSOP, XSON, X2SON = 'TSOP-I-28_11.8x8mm_P0.55mm', 'SOT-886', 'Texas_X2SON-4_1x1mm_P0.65mm'
ADDRESS = {0: 17, 1: 16, 2: 15, 3: 14, 4: 13, 5: 12, 6: 11, 7: 10, 8: 4, 9: 3, 10: 28, 11: 2, 12: 9, 13: 5, 14: 8}
DATA = {0: 18, 1: 19, 2: 20, 3: 22, 4: 23, 5: 24, 6: 25, 7: 26}
assert sorted([*ADDRESS.values(), *DATA.values(), 1, 6, 7, 21, 27]) == list(range(1, 29))


def sram(mpn, about):
    return box(mpn, 'U', TSOP, [(p, f'A{i}', I) for i, p in ADDRESS.items()], [*((p, f'DQ{i}', T) for i, p in DATA.items()), None, (27, '~{CE}', I), (1, '~{OE}', I), (6, '~{WE}', I), None, None, None], [(7, 'VCC', PI)], [(21, 'VSS', PI)], half=6,
               manufacturer='Alliance Memory', mpn=mpn, description=f'Static RAM 32K x 8, 55 ns, 2.7 V to 5.5 V, {about}, sTSOP-28 8 x 13.4 mm', keywords='sram memory 62256 async low power 5v', datasheet='https://www.alliancememory.com/wp-content/uploads/AS6C62256-23-March-2016-rev1.2.pdf')


def ldo(volts):
    return box(f'LP5907SNX-{volts}', 'U', X2SON, [(4, 'IN', PI), (3, 'EN', I)], [(1, 'OUT', PO), None], bottom=[(2, 'GND', PI), (5, 'GND', PI)], half=4, manufacturer='Texas Instruments', mpn=f'LP5907SNX-{volts}/NOPB',
               description=f'Linear regulator {volts} V, 250 mA, input 2.2 V to 5.5 V, enable, X2SON-4 1 x 1 mm', keywords='ldo linear regulator fixed positive small', datasheet='https://www.ti.com/lit/ds/symlink/lp5907.pdf')


add_parts.SYMBOLS = {
    'Memory_SRAM': [sram('AS6C62256-55STIN', '-40 to 85 °C'), sram('AS6C62256-55STCN', '0 to 70 °C')],
    'Logic': [box('74LVC2G34GM', 'U', XSON, [(1, '1A', I), (3, '2A', I)], [(6, '1Y', 'output'), (4, '2Y', 'output')], [(5, 'VCC', PI)], [(2, 'GND', PI)], half=4, manufacturer='Nexperia', mpn='74LVC2G34GM,115',
                  description='Dual buffer, 1.65 V to 5.5 V, inputs take 5.5 V at any supply, SOT886 (XSON6) 1 x 1.45 mm', keywords='74lvc2g34 buffer level shifter 5v tolerant', datasheet='https://assets.nexperia.com/documents/data-sheet/74LVC2G34.pdf'),
              box('SN74LVC1G125DCKR', 'U', 'SOT-353_SC-70-5', [(2, 'A', I), (1, '~{OE}', I)], [(4, 'Y', T), None], [(5, 'VCC', PI)], [(3, 'GND', PI)], half=4, manufacturer='Texas Instruments', mpn='SN74LVC1G125DCKR',
                  description='Buffer with three states, 1.65 V to 5.5 V, 5 V tolerant, SC-70-5', keywords='74lvc1g125 buffer tri-state', datasheet='https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf')],
    'Regulator_Linear': [ldo('1.2'), ldo('3.3')]}
add_parts.SHAPES = {X2SON: footprint(X2SON, '', 1.0, 1.0, [(1, -0.36, 0.325, 0.28, 0.22), (2, -0.36, -0.325, 0.28, 0.22), (3, 0.36, -0.325, 0.28, 0.22), (4, 0.36, 0.325, 0.28, 0.22)], 0.4)[1]}
add_parts.FOOTPRINTS = {'Package_SO': [(f'Package_SO/{TSOP}', None)], 'Package_TO_SOT': [(f'Package_TO_SOT_SMD/{XSON}', None)], 'Package_DFN_QFN': [(f'Package_SON/{X2SON}', X2SON)]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
