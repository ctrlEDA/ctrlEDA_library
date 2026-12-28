#!/usr/bin/env python3
"""Adds the library TI_TPLD to the pack Common: the small programmable logic devices of Texas Instruments, TPLD801 to TPLD2001, in all their cases.

  tools/common/add_tpld.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

The pins are the tables 4-1 of the datasheets, the land patterns their drawings DRL0008A, DGS0020A, DYY0014A, RWB0012A, RWS0012A and RJY0020A.
"""
import sys

import add_parts
from add_parts import I, IO, PI, box
from land_patterns import border, footprint, grid, gull

RWB, RWS, RJY = 'Texas_RWB0012A_X2QFN-12_1.6x1.6mm_P0.4mm', 'Texas_RWS0012A_X2QFN-12_1.6x1.6mm_P0.4mm', 'Texas_RJY0020A_UQFN-20_2x3mm_P0.4mm'
DGS20, DYY = 'Texas_DGS0020A_TSSOP-20_3x5.1mm_P0.5mm', 'Texas_DYY0014A_SOT-23-THN-14_2x4.2mm_P0.5mm'

# ---- the cases --------------------------------------------------------------------------------------------------------------------------------
# RWB and RWS are the same copper: two long pads on two sides, four short ones on the others; the numbers begin at another corner.
SHORT, LONG = (0.75, 0.50, 0.20), (0.65, 0.70, 0.20)
# RJY: 7 pads on the long sides, 3 on the short ones. The two at each end of the long sides are short, to leave room for the pads of the short sides.
side = border(grid(7, 0.4), grid(3, 0.4), (0.80, 0.80, 0.20), (1.30, 0.80, 0.20))
for number in (1, 2, 6, 7, 11, 12, 16, 17): side[number] = (0.95 if number > 10 else -0.95, side[number][1], 0.50, 0.20)
for name, size, pads, tall in ((RWB, (1.6, 1.6), border(grid(2, 0.4), grid(4, 0.4), LONG, SHORT), 0.4), (RWS, (1.6, 1.6), border(grid(4, 0.4), grid(2, 0.4), SHORT, LONG), 0.4), (RJY, (2, 3), side, 0.55)):
    text = f'{name.split("_")[2]}, {size[0]:g} x {size[1]:g} x {tall:g} mm, drawing {name.split("_")[1]} of Texas Instruments'
    add_parts.DRAWN[name] = footprint(name, text, *size, [(k, *v) for k, v in pads.items()], tall)


rows = {k: v for k, v in border(grid(7, 0.5), [], (1.5, 1.05, 0.30), (0, 0, 0)).items()}
add_parts.DRAWN[DYY] = (footprint(DYY, 'SOT-23-THN-14, 2 x 4.2 x 1.1 mm, drawing DYY0014A of Texas Instruments', 2.0, 4.2, [(k, *v) for k, v in rows.items()], 1.1)[0], gull(14, 2.0, 4.2, 1.05, 3.26, 0.48, 0.21, 0.14))
add_parts.SHAPES[DGS20] = gull(20, 3.0, 5.1, 1.0, 4.9, 0.55, 0.22, 0.15)
add_parts.FOOTPRINTS = {'Package_SO': [(f'Package_SO/{DGS20}', DGS20), (f'Package_SO/{DYY}', DYY)], 'Package_DFN_QFN': [(f'Package_DFN_QFN/{name}', name) for name in (RWB, RWS, RJY)], 'Package_TO_SOT': [('Package_TO_SOT_SMD/SOT-583-8', None)]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

# ---- the chips ----------------------------------------------------------------------------------------------------------------------------------
N1 = {1: 'GPIO1/ACMP0+', 2: 'GPIO2/VREF', 4: 'GPIO4/ACMP1+', 5: 'GPIO5', 6: 'GPIO6', 7: 'GPIO7/VREF_OUT', 9: 'GPIO9/OSC'}
N2 = {1: 'GPIO1/SCLK/SCL', 2: 'GPIO2/SDI/SDA', 3: 'GPIO3/SEL', 4: 'GPIO4/SDO/VREF', 5: 'GPIO5/nCS/ACMP0', 6: 'GPIO6/ACMP1', 7: 'GPIO7/ACMP2', 8: 'GPIO8/ACMP3/CLK1', 9: 'GPIO9'}
N20 = {1: 'GPIO1/SEL/ACMP2', 2: 'GPIO2/ACMP3', 3: 'GPIO3', 4: 'GPIO4/ACMP0', 5: 'GPIO5/nCS', 6: 'GPIO6/SCLK/SCL', 7: 'GPIO7/SDI/SDA', 8: 'GPIO8/SDO', 9: 'GPIO9/VREF', 10: 'GPIO10/MACMP0', 11: 'GPIO11/MACMP1',
       12: 'GPIO12/MACMP2', 13: 'GPIO13/MACMP3', 14: 'GPIO14/CLK0', 15: 'GPIO15/CLK1', 16: 'GPIO16/ACMP1', 17: 'GPIO17/CLK2'}
R2 = {i: i + 2 for i in range(1, 5)} | {i: i + 3 for i in range(5, 10)}                # the pin of GPIOi in RWS; RWB counts two more
RB = {i: (p + 1) % 12 + 1 for i, p in R2.items()}
SMALL = [('RWB', RWB, 'X2QFN-12 1.6 x 1.6 mm'), ('RWS', RWS, 'X2QFN-12 1.6 x 1.6 mm')]


def tpld(chip, code, case, words, names, pins, gpi, vcc, gnd, free=(), low='1.71', about='', clock=''):
    count, half = int(case.split()[0].split('-')[-1]), -(-len(names) // 2)
    assert sorted([*pins.values(), gpi, vcc, gnd, *free]) == list(range(1, count + 1)), chip + code
    io = [(pins[i], names[i], IO) for i in sorted(names)]
    wide = max(len(t) for t in names.values())
    symbol = box(f'{chip}{code}R', 'U', words, [(gpi, 'GPI/VPP' + clock, I), None, *io[:half]], [None, None, *io[half:]], [(vcc, 'VCC', PI)], [(gnd, 'GND', PI)], half=max(7, -(-wide * 2 * 26 // 100) + 2), manufacturer='Texas Instruments', mpn=f'{chip}{code}R',
                 description=f'TPLD: programmable logic, {len(names)} I/O and an input{about}, {low} V to 5.5 V, once programmable, {case}', keywords='tpld pld programmable logic device ti lut flip-flop counter comparator otp interconnect studio',
                 datasheet=f'https://www.ti.com/lit/ds/symlink/{chip.lower()}.pdf')
    symbol['pins'] += [dict(number=str(n), name='NC', type='no_connect', length=0, at=[0, 0], angle=0, hidden=True) for n in free]
    return symbol


CHIPS = [tpld('TPLD801', 'DRL', 'SOT-583-8', 'SOT-583-8', {1: 'GPIO1/OSC', 2: 'GPIO2', 3: 'GPIO3', 4: 'GPIO4', 5: 'GPIO5'}, {1: 1, 2: 2, 3: 3, 4: 5, 5: 6}, 7, 8, 4, low='1.65')]
CHIPS += [tpld('TPLD1201', 'DGS', 'VSSOP-10 3 x 3 mm', 'VSSOP-10_3x3mm', N1, {1: 2, 2: 3, 4: 4, 5: 6, 6: 7, 7: 8, 9: 9}, 1, 10, 5, about=', 2 comparators')]
for code, foot, case in SMALL:
    pins, shift = (R2, 0) if code == 'RWS' else (RB, 2)
    at = lambda p: (p + shift - 1) % 12 + 1
    CHIPS.append(tpld('TPLD1201', code, case, foot, N1, {i: pins[i] for i in N1}, at(2), at(1), at(7), free=(pins[3], pins[8]), about=', 2 comparators'))
    CHIPS.append(tpld('TPLD1202', code, case, foot, N2, pins, at(2), at(1), at(7), about=', comparator with 4 channels, I2C and SPI', clock='/CLK0'))
CHIPS.append(tpld('TPLD1202', 'DYY', 'SOT-23-THN-14 2 x 4.2 mm', DYY, N2, {i: i + 2 if i < 5 else i + 4 for i in range(1, 10)}, 2, 14, 7, free=(1, 8), about=', comparator with 4 channels, I2C and SPI', clock='/CLK0'))
G20 = {i: i + 2 if i < 9 else i + 3 for i in range(1, 18)}
for code, foot, case in (('DGS', DGS20, 'VSSOP-20 3 x 5.1 mm'), ('RJY', RJY, 'UQFN-20 2 x 3 mm')): CHIPS.append(tpld('TPLD2001', code, case, foot, N20, G20, 2, 1, 11, about=', comparators, I2C and SPI'))
add_parts.SYMBOLS = {'TI_TPLD': sorted(CHIPS, key=lambda s: s['name'])}

if __name__ == '__main__': sys.exit(add_parts.main())
