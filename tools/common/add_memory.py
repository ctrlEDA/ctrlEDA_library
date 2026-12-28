#!/usr/bin/env python3
"""Adds the libraries Memory_SRAM and Memory_Flash (static RAM and parallel flash for 5 V) and the small parts of the memory modules: a dual buffer with 5 V tolerant inputs, two three-state buffers, a shift register, an oscillator of 14 MHz and two regulators of 1 x 1 mm.

  tools/common/add_memory.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

AS6C62256: the pin table of the datasheet, case sTSOP. SST39SF010A, 020A and 040: the pin table of DS20005022, case TSOP 8 x 14 mm. LP5907 in X2SON: the table "Pin Functions" of the datasheet. 74LVC2G34 and SN74LVC1G125: the symbols of KiCad. SN74LV165A: the table "Pin Functions" of SCLS402. SN74AHCT1G125: the same pins as the SN74LVC1G125. SiT8008B: the table "Pin Description".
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


TSOP32 = 'TSOP-I-32_12.4x8mm_P0.5mm'
FLASH_A = {0: 20, 1: 19, 2: 18, 3: 17, 4: 16, 5: 15, 6: 14, 7: 13, 8: 3, 9: 2, 10: 31, 11: 1, 12: 12, 13: 4, 14: 5, 15: 11, 16: 10, 17: 6, 18: 9}
FLASH_D = {0: 21, 1: 22, 2: 23, 3: 25, 4: 26, 5: 27, 6: 28, 7: 29}
assert sorted([*FLASH_A.values(), *FLASH_D.values(), 7, 8, 24, 30, 32]) == list(range(1, 33))


def flash(mpn, size, lines):
    left = [(p, f'A{i}' if i < lines else 'NC', I if i < lines else 'no_connect') for i, p in FLASH_A.items()]
    return box(mpn, 'U', TSOP32, left, [*((p, f'DQ{i}', T) for i, p in FLASH_D.items()), None, (30, '~{CE}', I), (32, '~{OE}', I), (7, '~{WE}', I)], [(8, 'VDD', PI)], [(24, 'VSS', PI)], half=6,
               manufacturer='Microchip Technology', mpn=mpn, description=f'Parallel flash {size} x 8, 70 ns, 4.5 V to 5.5 V, 0 to 70 °C, TSOP-32 8 x 14 mm', keywords='flash memory nor parallel eeprom rom 5v 39sf', datasheet='https://ww1.microchip.com/downloads/aemDocuments/documents/MPD/ProductDocuments/DataSheets/SST39SF010A-SST39SF020A-SST39SF040-Data-Sheet-DS20005022.pdf')


def ldo(volts):
    return box(f'LP5907SNX-{volts}', 'U', X2SON, [(4, 'IN', PI), (3, 'EN', I)], [(1, 'OUT', PO), None], bottom=[(2, 'GND', PI), (5, 'GND', PI)], half=4, manufacturer='Texas Instruments', mpn=f'LP5907SNX-{volts}/NOPB',
               description=f'Linear regulator {volts} V, 250 mA, input 2.2 V to 5.5 V, enable, X2SON-4 1 x 1 mm', keywords='ldo linear regulator fixed positive small', datasheet='https://www.ti.com/lit/ds/symlink/lp5907.pdf')


SIT = 'Oscillator_SMD_SiT_PQFN-4Pin_2.5x2.0mm'
add_parts.SYMBOLS = {
    'Oscillator': [box('SiT8008BI-12-33E-14.000000', 'Y', SIT, [(1, 'OE', I), None], [(3, 'OUT', 'output'), None], [(4, 'VDD', PI)], [(2, 'GND', PI)], half=4, manufacturer='SiTime', mpn='SiT8008BI-12-33E-14.000000',
                       description='Oscillator 14 MHz, ±25 ppm, 3.3 V, -40 to 85 °C, output enable, 2.5 x 2 mm', keywords='oscillator mems 14mhz clock', datasheet='https://www.sitime.com/datasheet/SiT8008')],
    'Memory_SRAM': [sram('AS6C62256-55STIN', '-40 to 85 °C'), sram('AS6C62256-55STCN', '0 to 70 °C')],
    'Memory_Flash': [flash('SST39SF010A-70-4C-WHE', '128K', 17), flash('SST39SF020A-70-4C-WHE', '256K', 18), flash('SST39SF040-70-4C-WHE', '512K', 19)],
    'Logic': [box('74LVC2G34GM', 'U', XSON, [(1, '1A', I), (3, '2A', I)], [(6, '1Y', 'output'), (4, '2Y', 'output')], [(5, 'VCC', PI)], [(2, 'GND', PI)], half=4, manufacturer='Nexperia', mpn='74LVC2G34GM,115',
                  description='Dual buffer, 1.65 V to 5.5 V, inputs take 5.5 V at any supply, SOT886 (XSON6) 1 x 1.45 mm', keywords='74lvc2g34 buffer level shifter 5v tolerant', datasheet='https://assets.nexperia.com/documents/data-sheet/74LVC2G34.pdf'),
              box('SN74LVC1G125DCKR', 'U', 'SOT-353_SC-70-5', [(2, 'A', I), (1, '~{OE}', I)], [(4, 'Y', T), None], [(5, 'VCC', PI)], [(3, 'GND', PI)], half=4, manufacturer='Texas Instruments', mpn='SN74LVC1G125DCKR',
                  description='Buffer with three states, 1.65 V to 5.5 V, 5 V tolerant, SC-70-5', keywords='74lvc1g125 buffer tri-state', datasheet='https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf'),
              box('SN74AHCT1G125DCKR', 'U', 'SOT-353_SC-70-5', [(2, 'A', I), (1, '~{OE}', I)], [(4, 'Y', T), None], [(5, 'VCC', PI)], [(3, 'GND', PI)], half=4, manufacturer='Texas Instruments', mpn='SN74AHCT1G125DCKR',
                  description='Buffer with three states, 4.5 V to 5.5 V, TTL inputs (3.3 V drives them), SC-70-5', keywords='74ahct1g125 buffer level shifter 5v tri-state', datasheet='https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf'),
              box('SN74LV165APWR', 'U', 'TSSOP-16_4.4x5mm_P0.65mm', [(11, 'A', I), (12, 'B', I), (13, 'C', I), (14, 'D', I), (3, 'E', I), (4, 'F', I), (5, 'G', I), (6, 'H', I), None, (10, 'SER', I), (2, 'CLK', I), (15, 'CLK_INH', I), (1, 'SH/~{LD}', I)],
                  [(9, 'QH', 'output'), (7, '~{QH}', 'output')], [(16, 'VCC', PI)], [(8, 'GND', PI)], half=5, manufacturer='Texas Instruments', mpn='SN74LV165APWR',
                  description='Shift register, 8 parallel inputs, serial output, 2 V to 5.5 V, 5.5 V tolerant, TSSOP-16', keywords='74lv165 74hc165 shift register parallel serial inputs', datasheet='https://www.ti.com/lit/ds/symlink/sn74lv165a.pdf')],
    'Regulator_Linear': [ldo('1.2'), ldo('3.3')]}
add_parts.SHAPES = {X2SON: footprint(X2SON, '', 1.0, 1.0, [(1, -0.36, 0.325, 0.28, 0.22), (2, -0.36, -0.325, 0.28, 0.22), (3, 0.36, -0.325, 0.28, 0.22), (4, 0.36, 0.325, 0.28, 0.22)], 0.4)[1],
                    SIT: footprint(SIT, '', 2.5, 2.0, [(1, -0.8, -0.65, 0.7, 0.55), (2, 0.8, -0.65, 0.7, 0.55), (3, 0.8, 0.65, 0.7, 0.55), (4, -0.8, 0.65, 0.7, 0.55)], 0.75, one=(-0.8, -0.65))[1]}
add_parts.FOOTPRINTS = {'Oscillator': [(f'Oscillator/{SIT}', SIT)], 'Package_SO': [(f'Package_SO/{TSOP}', None), (f'Package_SO/{TSOP32}', None)], 'Package_TO_SOT': [(f'Package_TO_SOT_SMD/{XSON}', None)], 'Package_DFN_QFN': [(f'Package_SON/{X2SON}', X2SON)]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
