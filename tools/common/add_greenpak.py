#!/usr/bin/env python3
"""Adds the library GreenPAK to the pack Common: programmable mixed-signal chips of Renesas (once Silego, Dialog).

  tools/common/add_greenpak.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

Several cases of this family are called STQFN-20 and measure 2 x 3 mm, but their pads differ (4 x 6 or 3 x 7). A chip is added only when
the land pattern of its own case is known. Run repair_parts.py after it: it writes what the pins were compared with.
"""
import sys

import add_parts
from add_parts import I, IO, O, P, PI, PO, box

REN, WORDS = 'Renesas', 'greenpak programmable mixed-signal matrix silego dialog cmic lut comparator'
DST = 'https://www.renesas.com/en/document/dst/'
STQFN, TSSOP = 'Renesas_UQFN-20_2x3mm_P0.4mm_LayoutBorder4x6y', 'TSSOP-20_4.4x6.5mm_P0.65mm'


def dual(chip, letter, special, text):
    """SLG46824 and SLG46826: 17 inputs and outputs at two supplies; the numbers of the TSSOP run the other way round."""
    n = (lambda pin: pin) if letter == 'V' else (lambda pin: 21 - pin)
    name = lambda i: f'IO{i}' + (f'/{special[i]}' if i in special else '')
    return box(f'{chip}{letter}', 'U', STQFN if letter == 'V' else TSSOP,
               [(n(8), 'SCL', I), (n(9), 'SDA', IO), None, *((n(2 + i), name(i), IO) for i in range(6)), (n(10), 'IO6', O)],
               [(n(12), 'IO7', O), (n(13), 'IO8', IO), *((n(6 + i), name(i), IO) for i in range(9, 15))],
               [(n(1), 'VDD', PI), (n(14), 'VDD2', PI)], [(n(11), 'GND', PI)], half=10, manufacturer=REN, mpn=chip + letter, description=text + (', STQFN-20 2 x 3 mm' if letter == 'V' else ', TSSOP-20'),
               keywords=WORDS + ' i2c in-system', datasheet=DST + chip.lower() + '-datasheet')


def ldo(chip, right, left, text):
    """SLG46580, SLG46582 and SLG46583: nine inputs and outputs and regulators."""
    return box(chip + 'V', 'U', STQFN, [*left, None, (1, 'IO0/EXT_CLK', IO), (2, 'IO1/ACMP0+', IO), (3, 'IO2', IO), (4, 'IO3', IO), (5, 'IO4/ACMP1+', IO), (6, 'IO5', I), (10, 'IO6/EXT_VREF', IO), (18, 'IO7/ACMP2+', IO), (19, 'IO8/ACMP3+', IO)],
               [*right, None, (8, 'SCL', I), (9, 'SDA', IO)], [(7, 'VDD', PI)], [(17, 'AGND', PI), (20, 'GND', PI)], half=11, manufacturer=REN, mpn=chip + 'V',
               description=f'GreenPAK: programmable matrix with a state machine and {text}, 2.3 V to 5.5 V, I2C, STQFN-20 2 x 3 mm', keywords=WORDS + ' ldo regulator state machine i2c', datasheet=DST + 'slg465808283-datasheet')


SLA = {i: f'SLA{i - 2}' for i in range(2, 6)}
D26 = {1: 'EXT_VREF', **SLA, 9: 'VREF_OUT1', 10: 'VREF_OUT0', 11: 'ACMP3L+', 12: 'ACMP2L+', 13: 'ACMP1H+', 14: 'ACMP0H+'}
D24 = {1: 'EXT_VREF', **SLA, 9: 'VREF_OUT', 11: 'ACMP1L+', 12: 'ACMP0L+'}
T = 'GreenPAK: programmable matrix, 17 I/O, {} comparators, written many times in the circuit over I2C, 2.3 V to 5.5 V, second supply from 1.71 V'
add_parts.SYMBOLS = {'GreenPAK': [
    *(dual('SLG46826', c, D26, T.format(4)) for c in 'VG'), *(dual('SLG46824', c, D24, T.format(2)) for c in 'VG'),
    ldo('SLG46580', [(11, 'LDO0_VOUT', PO), (13, 'LDO1_VOUT', PO), (14, 'LDO2_VOUT', PO), (16, 'LDO3_VOUT', PO)], [(12, 'LDO0,1_VIN', PI), (15, 'LDO2,3_VIN', PI)], 'four regulators of 150 mA'),
    ldo('SLG46582', [(11, 'LDO0_VOUT', PO), (13, 'LDO0_VOUT', P), (14, 'LDO1_VOUT', PO), (16, 'LDO1_VOUT', P)], [(12, 'LDO0_VIN', PI), (15, 'LDO1_VIN', PI)], 'two regulators of 300 mA'),
    ldo('SLG46583', [(11, 'LDO_VOUT', PO), (13, 'LDO_VOUT', P), (14, 'LDO_VOUT', P), (16, 'LDO_VOUT', P)], [(12, 'LDO_VIN', PI), (15, 'LDO_VIN', PI)], 'a regulator of 600 mA'),
    box('SLG47011V', 'U', 'Renesas_UQFN-16_2x2mm_P0.4mm', [(3, 'GPI', I), *((4 + i, f'GPIO{i}', IO) for i in range(6))], [(10 + i, f'GPIO{6 + i}', IO) for i in range(7)], [(1, 'VDD', PI)], [(2, 'GND', PI)], half=6,
        manufacturer=REN, mpn='SLG47011V', description='GreenPAK: programmable matrix with a 14-bit ADC and a 12-bit DAC, 13 I/O and an input, 1.71 V to 3.6 V, I2C and SPI, STQFN-16 2 x 2 mm', keywords=WORDS + ' adc dac spi i2c', datasheet=DST + 'slg47011-datasheet'),
]}
add_parts.FOOTPRINTS = {'Package_DFN_QFN': [(f'Package_DFN_QFN/{n}', n) for n in (STQFN, 'Renesas_UQFN-16_2x2mm_P0.4mm')]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
