#!/usr/bin/env python3
"""Adds the library GreenPAK to the pack Common: programmable mixed-signal chips of Renesas (once Silego, Dialog).

  tools/common/add_greenpak.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

Several cases of this family are called STQFN-20 and measure 2 x 3 mm, but their pads differ (4 x 6 or 3 x 7), so every chip has the
land pattern of its own datasheet. KiCad has two of these cases; the others are drawn by land_patterns.py from the numbers below. Run repair_parts.py after it: it writes what the pins were compared with.
"""
import re
import sys

import add_parts
from add_parts import I, IO, O, P, PI, PO, box
from land_patterns import border, footprint, grid

REN, WORDS = 'Renesas', 'greenpak programmable mixed-signal matrix silego dialog cmic lut comparator'
DST = 'https://www.renesas.com/en/document/dst/'
STQFN, TSSOP = 'Renesas_UQFN-20_2x3mm_P0.4mm_LayoutBorder4x6y', 'TSSOP-20_4.4x6.5mm_P0.65mm'


def dual(chip, letter, special, text, sheet=None):
    """SLG46824 and SLG46826: 17 inputs and outputs at two supplies; the numbers of the TSSOP run the other way round."""
    n = (lambda pin: pin) if letter == 'V' else (lambda pin: 21 - pin)
    name = lambda i: f'IO{i}' + (f'/{special[i]}' if i in special else '')
    return box(f'{chip}{letter}', 'U', STQFN if letter == 'V' else TSSOP,
               [(n(8), 'SCL', I), (n(9), 'SDA', IO), None, *((n(2 + i), name(i), IO) for i in range(6)), (n(10), 'IO6', O)],
               [(n(12), 'IO7', O), (n(13), 'IO8', IO), *((n(6 + i), name(i), IO) for i in range(9, 15))],
               [(n(1), 'VDD', PI), (n(14), 'VDD2', PI)], [(n(11), 'GND', PI)], half=10, manufacturer=REN, mpn=chip + letter, description=text + (', STQFN-20 2 x 3 mm' if letter == 'V' else ', TSSOP-20'),
               keywords=WORDS + ' i2c in-system', datasheet=DST + (sheet or chip.lower()) + '-datasheet')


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


# ---- cases that KiCad has no footprint for: the land patterns of the datasheets ------------------------------------------------------------------
def case(name, size, pads, chips, tall=0.55, change=None, more=(), square=()):
    """pads: what border() gives; change: pads that differ, number -> (x, y, w, h); more: pads in the middle."""
    pads = {**pads, **(change or {})}
    full = f'Renesas_{name}'
    text = f'{name.split("_")[0]}, {size[0]:g} x {size[1]:g} x {tall:g} mm, land pattern of the datasheet: {chips}'
    add_parts.DRAWN[full] = footprint(full, text, *size, [(k, *v) if len(v) == 4 else (k, v) for k, v in pads.items()] + list(more), tall, square)
    return full


def four(number, at, size): return [(number, x * at, y * at, size, size) for x, y in ((-1, 1), (1, 1), (-1, -1), (1, -1))]


Y5, Y7 = grid(5, 0.4), grid(7, 0.4)
Q8 = case('STQFN-8_1.0x1.2mm_P0.4mm', (1.0, 1.2), border(grid(3, 0.4), [0], (0.4625, 0.375, 0.18), (0.5625, 0.375, 0.18)), 'SLG46108', change={2: (-0.40, 0, 0.50, 0.18)})
Q12A = case('STQFN-12_1.6x1.6mm_P0.4mm_SLG4612x', (1.6, 1.6), border(grid(4, 0.4), grid(2, 0.4), (0.7175, 0.465, 0.21), (0.755, 0.39, 0.21)), 'SLG46110, SLG46120, SLG46121, SLG47512')
Q12B = case('STQFN-12_1.6x1.6mm_P0.4mm_SLG46811', (1.6, 1.6), border(grid(4, 0.4), grid(2, 0.4), (0.7125, 0.475, 0.21), (0.7125, 0.475, 0.21)), 'SLG46811', change={2: (-0.6675, 0.2, 0.565, 0.21)})
Q12P = case('STQFN-12_2x2mm_P0.5mm', (2, 2), border(grid(4, 0.5), grid(2, 0.5), (0.8925, 0.515, 0.21), (0.8925, 0.515, 0.21)), 'SLG46120P', change={2: (-0.8425, 0.25, 0.615, 0.21)})
Q14A = case('STQFN-14_1.6x2.0mm_P0.4mm_SLG46140', (1.6, 2.0), border(Y5, grid(2, 0.4), (0.755, 0.39, 0.21), (0.9125, 0.475, 0.21)), 'SLG46140',
            change={1: (-0.7125, 0.8, 0.475, 0.21), 5: (-0.7125, -0.8, 0.475, 0.21), 8: (0.7125, -0.8, 0.475, 0.21), 12: (0.7125, 0.8, 0.475, 0.21)})
Q14B = case('STQFN-14_1.6x2.0mm_P0.4mm_SLG46855', (1.6, 2.0), border(Y5, grid(2, 0.4), (0.7175, 0.465, 0.21), (0.9175, 0.465, 0.21)), 'SLG46855', change={2: (-0.6675, 0.4, 0.565, 0.21)})
Q14C = case('STQFN-14_2.0x2.2mm_P0.4mm', (2.0, 2.2), border(Y5, grid(2, 0.4), (0.8175, 0.665, 0.21), (0.9175, 0.665, 0.21)), 'SLG46169, SLG46170, SLG46534, SLG46535, SLG46536, SLG47525')
Q14D = case('STQFN-14_1.6x2.5mm_P0.4mm', (1.6, 2.5), border(grid(4, 0.4), grid(3, 0.4), (0.6925, 0.515, 0.21), (1.1425, 0.515, 0.21)), 'SLG46116, SLG46117', change={1: (-0.6425, 0.6, 0.615, 0.21)})
M16A = case('MSTQFN-16_1.6x2.0mm_P0.4mm', (1.6, 2.0), border(Y5, grid(2, 0.4), (0.7075, 0.485, 0.20), (0.9325, 0.435, 0.20)), 'SLG46127', more=[(15, -0.2, -0.105, 0.20, 0.28), (16, 0.2, -0.105, 0.20, 0.28)])
M16B = case('MSTQFN-16_1.6x1.6mm_P0.4mm', (1.6, 1.6), border(grid(4, 0.4), grid(2, 0.4), (0.72, 0.46, 0.21), (0.72, 0.46, 0.21)), 'SLG47513', change={1: (-0.705, 0.6, 0.49, 0.28)},
            more=[(13, -0.2, 0.2, 0.24, 0.24), (14, -0.2, -0.2, 0.24, 0.24), (15, 0.2, -0.2, 0.24, 0.24), (16, 0.2, 0.2, 0.24, 0.24)])
LONG = {n: (s * (1.15 - l / 2), y, l, 0.23) for s, l, rows in ((-1, 0.485, {1: 1.2, 2: 0.8, 6: -0.8, 7: -1.2}), (-1, 0.775, {4: 0, 5: -0.4}), (-1, 0.975, {3: 0.4}),
                                                              (1, 0.485, {11: -1.2, 12: -0.8, 16: 0.8, 17: 1.2}), (1, 0.775, {13: -0.4, 14: 0, 15: 0.4})) for n, y in rows.items()}
Q20A = case('STQFN-20_2x3mm_P0.4mm_LayoutBorder3x7y', (2, 3), border(Y7, grid(3, 0.4), (0.9075, 0.485, 0.23), (1.2625, 0.775, 0.23)), 'SLG46533, SLG46537, SLG46538, SLG46620, SLG46621, SLG46721, SLG46722, SLG47528', change=LONG)
M22 = case('MSTQFN-22_2.0x2.2mm_P0.4mm', (2.0, 2.2), border(Y5, grid(3, 0.4), (0.9175, 0.465, 0.21), (1.0175, 0.465, 0.21)), 'SLG46533, SLG46537, SLG46538', more=[(17 + i, -0.3 if i < 3 else 0.3, y, 0.41, 0.21) for i, y in enumerate((0.4, 0, -0.4, -0.4, 0, 0.4))])
M20 = case('MSTQFN-20_1.6x3.0mm_P0.4mm', (1.6, 3.0), border(Y7, grid(2, 0.4), (0.705, 0.49, 0.21), (1.405, 0.49, 0.21)), 'SLG46867', tall=0.4, more=[(19, -0.15, 0.3, 0.23, 0.38), (20, 0.15, -0.3, 0.23, 0.38)])
M28 = case('MSTQFN-28_2x3mm_P0.4mm', (2, 3), border(Y7, grid(3, 0.4), (0.9175, 0.465, 0.21), (1.4175, 0.465, 0.21)), 'SLG46517', more=[(21 + i, -0.3 if i < 4 else 0.3, y, 0.41, 0.21) for i, y in enumerate((0.8, 0.4, 0, -0.4, -0.4, 0, 0.4, 0.8))])
M29 = case('MSTQFN-29_3x3mm_P0.4mm', (3, 3), border(Y7, Y5, (1.405, 0.49, 0.21), (1.405, 0.49, 0.21)), 'SLG46585', change={14: (1.30, -0.8, 0.70, 0.21), 11: (0.4, -1.30, 0.21, 0.70)},
           more=[(25, -0.67, 0, 0.28, 0.38), (26, -0.67, -0.65, 0.28, 0.38), (27, 0, -0.65, 0.28, 0.38), (28, 0.67, 0, 0.28, 0.38), (29, 0, 0.65, 0.28, 0.38)])
Q24A = case('STQFN-24_3x3mm_P0.4mm_SLG47004', (3, 3), border(grid(6, 0.4), grid(6, 0.4), (1.455, 0.39, 0.21), (1.3925, 0.515, 0.21)), 'SLG47004', change={2: (-1.3925, 0.6, 0.515, 0.21)})
Q24B = case('STQFN-24_3x3mm_P0.4mm_SLG47003', (3, 3), border(grid(6, 0.4), grid(6, 0.4), (1.435, 0.43, 0.20), (1.41, 0.48, 0.20)), 'SLG47003')
Q20B = case('STQFN-20_2x3mm_P0.4mm_SLG47001', (2, 3), border(grid(6, 0.4), grid(4, 0.4), (0.925, 0.45, 0.20), (1.4575, 0.385, 0.20)), 'SLG47001')
# The two exposed pads of the chips with a bridge: general ground above (21), ground of the power side below (22); each is two pads in the land pattern.
EP = [(21, -0.3075, 0.62, 0.415, 0.47), (21, 0.3075, 0.62, 0.415, 0.47), (22, -0.2975, -0.125, 0.395, 0.48), (22, 0.2975, -0.125, 0.395, 0.48)]
HV = border(grid(6, 0.4), grid(4, 0.4), (0.9175, 0.465, 0.21), (1.455, 0.39, 0.21))
TOP = {18: (0.2, 1.3925, 0.21, 0.515), 19: (-0.2, 1.3925, 0.21, 0.515)}
mirror = lambda points: [(-x, y) for x, y in reversed(points)]
Q20C = case('STQFN-20_2x3mm_P0.4mm_SLG47105', (2, 3), HV, 'SLG47105', change={**TOP, 8: (-0.2, -1.3775, 0.21, 0.545), 9: (0.2, -1.3775, 0.21, 0.545)}, more=EP, square=(21, 22))
P6 = [(-1.15, -1.105), (-0.765, -1.105), (-0.685, -0.995), (-0.685, -0.895), (-1.15, -0.895)]            # the inner lower corner is cut
P7 = [(-0.705, -1.65), (-0.4, -1.65), (-0.4, -1.202), (-0.653, -1.202), (-0.705, -1.273)]                # 7 and 8 are one piece of copper
Q20D = case('STQFN-20_2x3mm_P0.4mm_SLG47115', (2, 3), HV, 'SLG47115', change={**TOP, 6: P6, 11: mirror(P6), 7: P7, 10: mirror(P7), 8: (-0.2375, -1.232, 0.325, 0.836), 9: (0.2375, -1.232, 0.325, 0.836)}, more=EP, square=(8, 9, 21, 22))
Q32 = case('STQFN-32_4x4mm_P0.4mm', (4, 4), border(grid(8, 0.4), grid(8, 0.4), (1.9175, 0.465, 0.23), (1.9175, 0.465, 0.23)), 'SLG46880, SLG46881', more=four(33, 0.7375, 1.225), square=(33,))
A14S = case('STQFN-14_3.0x3.1mm_P0.65mm', (3.0, 3.1), border(grid(5, 0.65), grid(2, 0.65), (1.375, 0.55, 0.18), (1.425, 0.55, 0.18)), 'SLG46857-A', tall=0.75)
A14F = case('FCQFN-14_3x3mm_P0.65mm', (3, 3), border(grid(5, 0.65), grid(2, 0.65), (1.3675, 0.565, 0.21), (1.3675, 0.565, 0.21)), 'SLG46855-A', tall=0.5)
A20 = case('TQFN-20_3.5x3.5mm_P0.5mm', (3.5, 3.5), border(grid(5, 0.5), grid(5, 0.5), (1.6175, 0.565, 0.28), (1.6175, 0.565, 0.28)), 'SLG46625-A', tall=0.75, more=four(21, 0.575, 0.9), square=(21,))
A32 = case('TQFN-32_5x5mm_P0.5mm', (5, 5), border(grid(8, 0.5), grid(8, 0.5), (2.3675, 0.565, 0.28), (2.3675, 0.565, 0.28)), 'SLG46880-A', tall=0.75, more=four(33, 0.8625, 1.475), square=(33,))
A24 = case('TQFN-24_4x4mm_P0.5mm', (4, 4), border(grid(6, 0.5), grid(6, 0.5), (1.875, 0.55, 0.25), (1.875, 0.55, 0.25)), 'SLG47004-A', tall=0.75)


# ---- the other chips: the pins in the order of their numbers, as the datasheet names them -----------------------------------------------------
def kind(name):
    for pattern, what in ((r'NC$', 'no_connect'), (r'(VDD|VIN|DC_VIN|LDO.*_VIN|A?GND|PGND)', PI), (r'(VOUT|LDO.*_VOUT|DC_SW)', PO), (r'(GPO|HV_GPO|OA\d_OUT|DC_INT|DC_CCM)', O), (r'(GPI\d?(/|$)|IO\d/GPI|SCL|OA\d[+-]|SENSE|DC_VOSNS|PWR_SW)', I), (r'(RH|TP$)', P)):
        if re.match(pattern, name): return what
    return IO


def chip(name, footprint, pins, text, supply='', words='', sheet=None):
    names = pins.split() if isinstance(pins, str) else pins
    count = sum(bool(re.match(r'(GPIO|IO\d|SCL/GPIO|SDA/GPIO)', n)) and kind(n) != I or n.startswith('SCL/GPIO') for n in names)
    pads = [(i + 1, n, kind(n)) for i, n in enumerate(names)]
    top = [p for p in pads if re.match(r'(VDD|DC_VIN)', p[1])]
    bottom = [p for p in pads if re.match(r'(A?GND|PGND|TP$)', p[1])]
    rest = [p for p in pads if p not in top and p not in bottom]
    first = [p for p in rest if re.match(r'(VIN|LDO.*_VIN|DC_VOSNS|PWR_SW|OA\d[+-]|SENSE)', p[1])]
    last = [p for p in rest if re.match(r'(VOUT|LDO.*_VOUT|DC_|OA\d_OUT|HV_)', p[1]) and p not in first]
    none = [p for p in rest if p[2] == 'no_connect']
    bus = sorted((p for p in rest if re.search(r'(^|/)(SCL|SDA)', p[1])), key=lambda p: 'SDA' in p[1])
    io = [p for p in rest if p not in first + last + none + bus]
    gpi = [p for p in io if p[2] == I]
    io = [p for p in io if p not in gpi]
    if all(re.match(r'(IO|GPIO|GPO|RH)\d', p[1]) for p in io): io.sort(key=lambda p: (['RH', 'IO', 'GPIO', 'GPO'].index(re.match(r'[A-Z]+', p[1])[0]), int(re.search(r'\d+', p[1])[0]), p[1]))
    groups = [g for g in (first, bus, gpi) if g]
    left = [q for g in groups for q in (*g, None)]
    right = [*last, None] if last else []
    half_rows = max(0, min(len(io), -(-(len(io) + len(right) + len(none) - len(left)) // 2)))
    left, right = left + io[:half_rows], right + io[half_rows:] + ([None] if none and len(io) > half_rows else []) + none
    while left and left[-1] is None: left.pop()
    while right and right[-1] is None: right.pop()
    wide = lambda side: max([len(p[1]) for p in side if p] or [0])
    a, b, n = wide(left), wide(right), max(len(top), len(bottom))              # a letter is half of the unit wide; the names of the supplies stand between
    half = max(6, -(-(a + b) * 26 // 100) + 2, -(-max(a, b) // 2) + n + 1)
    packed = footprint.replace('Renesas_', '').split('_')
    text = f'GreenPAK: {text}' + (f', {count} I/O' if count else '') + (f', {supply}' if supply else '') + f', {packed[0]} {packed[1].replace("x", " x ").replace("mm", " mm")}'
    number = re.sub(r'(\d{5}).*', r'\1', name).lower()
    return box(name, 'U', footprint, left, right, top, bottom, half=half, manufacturer=REN, mpn=name, description=text, keywords=(WORDS + ' ' + words).strip(), datasheet=DST + (sheet or number) + ('' if sheet and 'datasheet' in sheet else '-datasheet'))


G = 'GPIO'
V17, V23 = '1.71 V to 5.5 V', '2.3 V to 5.5 V'
OTP = 'programmable matrix, written once'
P620 = ['VDD', 'GPI/RESET/ADC_CLK', 'GPIO/ACMP4+', 'GPIO/ACMP5+', 'GPIO/ACMP5-', 'GPIO/ACMP0..4+', 'GPIO/ACMP0-/ACMP1-/PGA_OUT', 'GPIO/PGA+', 'GPIO/PGA-', 'GPIO/ACMP0..4-', 'GND',
        'GPIO/ACMP1+', 'GPIO/ACMP2+/ACMP3+', 'GPIO/ACMP2-', 'GPIO/ACMP3+/ACMP4+', G, G, 'GPIO/VREF1_OUT', 'GPIO/VREF0_OUT', G]
P620V = P620[:15] + ['GPIO/AIN_MUX'] + P620[16:]
P621 = P620V[:13] + ['VDD2'] + P620V[14:]
P533 = 'VDD IO0/GPI IO1 IO2 IO3 IO4/ACMP0+ IO5/ACMP0- IO6/SCL IO7/SDA IO8/ACMP1+ GND IO9/ACMP- IO10/ACMP2+/ACMP3+ IO11/ACMP2-/ACMP3- IO12/ACMP3+ IO13/XTAL0 IO14/XTAL1/EXT_CLK0 IO15/VREF0/EXT_CLK1 IO16/VREF0 IO17/EXT_CLK2'
P533M = 'IO0/GPI IO1 IO2 IO3 IO4/ACMP0+ IO5/ACMP0- IO7/SDA IO8/ACMP1+ NC NC IO10/ACMP2+/ACMP3+ IO11/ACMP2-/ACMP3- IO13/XTAL0 IO14/XTAL1/EXT_CLK0 IO16/VREF0 VDD IO17/EXT_CLK2 IO15/VREF0/EXT_CLK1 IO6/SCL GND IO9/ACMP- IO12/ACMP3+'
to538 = lambda pins: pins.replace('IO11/ACMP2-/ACMP3-', 'VDD2').replace('IO15/VREF0', 'IO15/VREF1')
P534 = 'VDD GPI GPIO GPIO/ACMP0+ GPIO/ACMP0-/EXT_VREF SCL/GPIO SDA/GPIO GPIO/ACMP1+ GND GPIO/ACMP1-/EXT_VREF GPIO GPIO GPIO GPIO/EXT_CLK'
P855 = 'VDD GPI0/SLA0 GPIO0/SCL GPIO1/SDA GPIO2/EXT_VREF0/SLA1 GPIO3 GPO0/EXT_VREF1 GND GPIO4/ACMP0H+/SLA2 GPIO5/ACMP1H+/SLA3 GPIO6/ACMP2L+ GPIO7/ACMP3L+ GPIO8/VREF0_OUT/TS_OUT GPIO9/VREF1_OUT'
P880 = ('GPO0/ACMP4F_IN1 GPIO0/ACMP4F_IN2 GPIO1/ACMP4F_IN3 GPIO2/VREFO1 GPI0/EXT_CLK2 GPI1/EXT_CLK1/VREF_IN GPI2/SDA GPI3/SCL GPIO3 GPIO4 GPIO5 GPO1 GPO2 GND VDD2 GPO3 '
        'GPO4 GPIO6 GPIO7 GPIO8/ACMP4F_IN7 GPI4/XTAL_IN/EXT_CLK0 GPI5/XTAL_OUT/EXT_CLK3 GPI6/ACMP4F_IN4 GPI7/ACMP4F_IN5 GPIO9/ACMP4F_IN6/VREFO0 GPIO10/ACMP0H GPIO11/ACMP1H GPO5/ACMP2L GPO6/ACMP3L GND VDD GPO7/ACMP4F_IN0 TP')
P004 = ('VDDA AGND OA0- OA0+ OA0_OUT/ACMP0L+ RH0_A RH0_B RH1_A RH1_B SCL SDA IO0/ACMP0L-/ACMP1L-/VREF0_OUT VDD GND IO1/CHOP_ACMP+/VREF1_OUT/SLA0 IO2/ACMP0L+/SLA1 IO3/AS_1_A/ACMP1L+/SLA2 '
        'IO4/AS_1_B/CHOP_ACMP-/SLA3 IO5/AS_0_B IO6/AS_0_A/HD_BUFF_OUT GPI0/IN_AMP_OUT OA1_OUT/ACMP1L+ OA1+ OA1-').replace('GPI0/', 'I0/')
P512 = 'VDD GPI/SLA0 GPIO0/SCL GPIO1/SDA GPIO2/EXT_OSC1 GPIO3/EXT_VREF0/SLA1 GND GPIO4/EXT_VREF1/SLA2 GPIO5/VREF_OUT/TS_OUT GPIO6/ACMP0H+ GPIO7/ACMP1H+ GPIO8/SLA3/EXT_OSC0'
P528 = 'VDD IO0/GPI IO1/ACMP3+ IO2/ACMP2+ IO3 IO4/ACMP0+ IO5/ACMP3+/ACMP0- IO6/SCL IO7/SDA IO8/ACMP1+ GND IO9/ACMP- IO10 VDD2 IO12 IO13/SCL_LV IO14/SDA_LV/EXT_CLK0 IO15/VREF1_OUT/EXT_CLK1 IO16/VREF0_OUT IO17/EXT_CLK2'.split()
P116 = 'GPI GPIO/ACMP0+ GPIO/ACMP0- PWR_SW_ON VIN NC VOUT AGND GND GPIO GPIO/POR GPIO/VREF GPIO/EXT_CLK VDD'
P120 = 'VDD GPI GPIO/ACMP0+ GPIO/ACMP0- GPIO GPIO/ACMP1+ GND GPIO GPIO GPIO/VREF GPIO GPIO/EXT_CLK'
P110 = P120.split(); P110[4] = P110[10] = 'NC'
P121 = P120.split(); P121[10] = 'VDD2'
P535 = P534.split(); P535[10] = 'VDD2'
P105 = ('VDD GPIO0/VREF_OUT/TS_OUT GPI/EXT_VREF0/SLA0 GND_HV SENSE_A VDD2_A HV_GPO0_HD HV_GPO1_HD HV_GPO2_HD HV_GPO3_HD VDD2_B SENSE_B GND_HV GPIO1/SLA1/EXT_CLK0 SCL/GPIO2 SDA/GPIO3 '
        'GPIO4/EXT_VREF1/SLA2/EXT_CLK1 GND GPIO5/ACMP0H GPIO6/SLA3/ACMP1H GND GND_HV')
P115 = ('VDD GPIO0/VREF_OUT/TS_OUT GPI/EXT_VREF0/SLA0 GND_HV SENSE VDD2 HV_GPO0_HD HV_GPO0_HD HV_GPO1_HD HV_GPO1_HD VDD2 SENSE GND_HV GPIO1/SLA1/EXT_CLK0 SCL/GPIO2 SDA/GPIO3 '
        'GPIO4/EXT_VREF1/SLA2 GND GPIO5/ACMP0H GPIO6/SLA3/ACMP1H GND GND_HV')
SM, AUTO = 'programmable matrix with a state machine', 'AEC-Q100 for vehicles'
add_parts.SYMBOLS['GreenPAK'] += [
    chip('SLG46108V', Q8, ['VDD', 'GPI', G, G, 'GND', G, G, G], OTP + ', the smallest one', V17),
    chip('SLG46110V', Q12A, P110, OTP, V17), chip('SLG46120V', Q12A, P120, OTP, V17), chip('SLG46120P', Q12P, P120, OTP, V17), chip('SLG46121V', Q12A, P121, OTP + ', second supply', V17),
    chip('SLG46140V', Q14A, 'VDD GPI GPIO GPIO/ACMP0-/PGA_OUT GPIO/ACMP1- GPIO/PGA+ GPIO/PGA- GND GPIO/ACMP1+ GPIO/ACMP0+ GPIO/AIN_MUX GPIO GPIO GPIO', OTP + ', ADC', V17, 'adc'),
    chip('SLG46116V', Q14D, P116, OTP + ', P-FET power switch', V17, 'load switch'), chip('SLG46117V', Q14D, P116, OTP + ', P-FET power switch', V17, 'load switch'),
    chip('SLG46127M', M16A, 'GPIO/ACMP0- GPIO/ACMP1+ GND VIN0 VOUT0 NC AGND VOUT1 VIN1 GPIO/VREF GPIO/EXT_CLK VDD GPI GPIO/ACMP0+ PWR_SW_ON0 PWR_SW_ON1', OTP + ', two P-FET power switches', V17, 'load switch'),
    chip('SLG46169V', Q14C, 'VDD GPI GPIO GPIO GPIO/ACMP0+ GPIO/ACMP0- GPIO GPIO/ACMP1+ GND GPIO GPIO GPIO GPIO/VREF GPIO/EXT_CLK', OTP, V17),
    chip('SLG46170V', Q14C, 'VDD GPI GPIO GPIO GPIO GPIO GPIO GPIO GND GPIO GPIO GPIO GPIO GPIO/EXT_CLK', OTP, V17),
    chip('SLG46534V', Q14C, P534, SM, V17, 'i2c'), chip('SLG46535V', Q14C, P535, SM + ', second supply', V17, 'i2c'), chip('SLG46536V', Q14C, P534, SM, V17, 'i2c'),
    *(chip(f'SLG{n}{c}', Q20A if c == 'V' else M22, f(P533 if c == 'V' else P533M), SM + (', second supply' if n == 46538 else ''), V17, 'i2c') for n, f in ((46533, str), (46537, str), (46538, to538)) for c in 'VM'),
    chip('SLG46517M', M28, 'GND IO10/ACMP2+/ACMP3+ IO11/ACMP2-/ACMP3- IO13/XTAL0 IO15/EXT_CLK1 VIN0 VOUT0 NC NC AGND VOUT1 VIN1 VDD IO0 IO2 IO3 IO4/ACMP0+ IO5/ACMP0- IO7/SDA IO8/ACMP1+ IO9/ACMP- IO12/ACMP3+ '
         'IO14/XTAL1/EXT_CLK0 PWR_SW_ON0 PWR_SW_ON1 IO1 NC IO6/SCL', SM + ', two P-FET power switches of 44 mohm and 2 A', V17, 'i2c load switch'),
    chip('SLG46620V', Q20A, P620V, OTP + ', ADC, two DAC', V17, 'adc dac spi'), chip('SLG46620G', TSSOP, P620V, OTP + ', ADC, two DAC', V17, 'adc dac spi'),
    chip('SLG46621V', Q20A, P621, OTP + ', ADC, two DAC, second supply', V17, 'adc dac spi'),
    chip('SLG46620-AG', TSSOP, P620, OTP + ', ADC, two DAC, ' + AUTO, '', 'adc dac automotive', 'slg46620a'), chip('SLG46625-AP', A20, P620 + ['TP'], OTP + ', ' + AUTO, '', 'automotive', 'slg46625a'),
    chip('SLG46721V', Q20A, 'VDD GPI GPIO GPIO GPIO GPIO/ACMP0+ GPIO/ACMP0- GPIO GPIO GPIO/ACMP1+ GND GPIO/EXT_VREF GPIO/ACMP2+ GPIO/ACMP2- GPIO/ACMP3+ GPIO GPIO GPIO/VREF1 GPIO/VREF0 GPIO/EXT_CLK', OTP, V17),
    chip('SLG46722V', Q20A, ['VDD', 'GPI', *[G] * 8, 'GND', *[G] * 8, 'GPIO/EXT_CLK'], OTP, V17),
    chip('SLG46585M', M29, 'AGND0 IO5/ACMP2+ IO6/ACMP3+ GND IO1/ACMP0+ AGND1 DC_INT NC NC DC_VOSNS DC_SW PGND PGND DC_VIN IO2/ACMP1+ VDD SCL SDA IO4/EXT_VREF LDO0_VOUT LDO0,1_VIN LDO2_VOUT LDO2,3_VIN LDO3_VOUT IO0/EXT_CLK '
         'DC_CCM NC IO3/GPI LDO1_VOUT', SM + ', four regulators and a step-down converter', '2.5 V to 5.5 V', 'i2c ldo regulator dcdc buck'),
    chip('SLG46811V', Q12B, 'VDD GPI/SLA0/EXT_CLK0 GPIO0/SCL GPIO1/SDA GPIO2 GPIO3/SLA1/EXT_VREF GND GPIO4/SLA2/ACMP_IN0 GPIO5/ACMP_IN1 GPIO6/ACMP_IN2 GPIO7/ACMP_IN3/SLA3/EXT_CLK1 GPIO8', OTP, V23, 'i2c'),
    chip('SLG46855V', Q14B, P855, OTP, V23, 'i2c'), chip('SLG46855-AP', A14F, P855, OTP + ', ' + AUTO, '', 'i2c automotive', 'slg46855a'), chip('SLG46857-AP', A14S, P855, OTP + ', ' + AUTO, '', 'i2c automotive', 'slg46857a'),
    dual('SLG46827-A', 'G', D26, T.format(4).replace('GreenPAK:', 'GreenPAK, AEC-Q100 for vehicles:'), 'slg46827a'),
    chip('SLG46867M', M20, 'VDD GPI0/SLA0 GPIO0/SCL GPIO1/SDA GPIO2/EXT_VREF0/SLA1 VIN0 VOUT0 NC AGND VOUT1 VIN1 GND GPIO4/ACMP0H+/SLA2 GPIO5/ACMP1H+/SLA3 GPIO6/ACMP2L+ GPIO7/ACMP3L+ GPIO8/VREF0_OUT/TS_OUT GPIO9/VREF1_OUT '
         'GPIO3/PWR_SW_ON0 GPO0/PWR_SW_ON1', OTP + ', two P-FET power switches of 44 mohm and 2 A', V23, 'i2c load switch'),
    chip('SLG46880V', Q32, P880, SM + ', second supply', V23, 'i2c', 'slg4688081'), chip('SLG46881V', Q32, P880, SM + ', second supply', V23, 'i2c', 'slg4688081'),
    chip('SLG46880-AP', A32, P880, SM + ', second supply, ' + AUTO, '', 'i2c automotive', 'slg46880a'),
    chip('SLG47001V', Q20B, 'GPI0/SLA0 VDD GND RH0_A/GPI1 RH0_B/GPI2 OA0+ OA0- OA0_OUT/ACMP_IN4 OA1_OUT/ACMP_IN5 OA1- OA1+ RH1_B/GPI3/ACMP_IN6 RH1_A/GPI4/ACMP_IN7 VDDA GPIO0/ACMP_IN0/EXT_OSC0/ASW_A GPIO1/ACMP_IN1/EXT_OSC1/ASW_B '
         'GPIO2/ACMP_IN2/SLA1/AMUX_OUT SCL/GPIO4 SDA/GPIO5 GPIO3/ACMP_IN3/BUFF_OUT', OTP + ', two operational amplifiers, two rheostats', V23, 'i2c opamp digital potentiometer analogpak', 'slg47001-03'),
    chip('SLG47003V', Q24B, 'GPIO6 GPIO1/ACMP_IN1/EXT_OSC1/ASW_B GPIO0/ACMP_IN0/EXT_OSC0/ASW_A VDDA RH1_A/GPI4/ACMP_IN7 RH1_B/GPI3/ACMP_IN6 OA1+ OA1- OA1_OUT/ACMP_IN5 OA0_OUT/ACMP_IN4 OA0- OA0+ RH0_B/GPI2 RH0_A/GPI1 GND VDD GPI0/SLA0 '
         'GPIO9/ACMP_IN9 GPIO3/ACMP_IN3/BUFF_OUT GPIO8/ACMP_IN8 SDA/GPIO5 SCL/GPIO4 GPIO7 GPIO2/ACMP_IN2/SLA1/AMUX_OUT', OTP + ', two operational amplifiers, two rheostats', V23, 'i2c opamp digital potentiometer analogpak', 'slg47001-03'),
    chip('SLG47004V', Q24A, P004, 'programmable matrix, written many times in the circuit, two operational amplifiers, two rheostats', '2.4 V to 5.5 V', 'i2c opamp digital potentiometer analogpak'),
    chip('SLG47004-AP', A24, P004, 'programmable matrix, two operational amplifiers, two rheostats, ' + AUTO, '', 'i2c opamp digital potentiometer analogpak automotive', 'slg47004-datasheet-0'),
    chip('SLG47105V', Q20C, P105, 'programmable matrix with four outputs for motors, supply of the outputs 3 V to 13.2 V', '2.3 V to 5.5 V', 'i2c motor driver h-bridge half-bridge hvpak'),
    chip('SLG47115V', Q20D, P115, 'programmable matrix with two outputs for motors, supply of the outputs 4.5 V to 26.4 V', '2.3 V to 5.5 V', 'i2c motor driver h-bridge half-bridge hvpak'),
    chip('SLG47512V', Q12A, P512, OTP + ', for low voltages', '1 V to 1.65 V', 'i2c low voltage', 'slg4751213'), chip('SLG47513M', M16B, P512 + ' GPIO9 GPIO10 GPIO11 GPIO12', OTP + ', for low voltages', '1 V to 1.65 V', 'i2c low voltage', 'slg4751213'),
    chip('SLG47528V', Q20A, P528, OTP + ', second supply', '', 'i2c', 'slg4752528'), chip('SLG47525V', Q14C, [P528[i] for i in (0, 1, 3, 5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 19)], OTP + ', second supply', '', 'i2c', 'slg4752528'),
]

add_parts.FOOTPRINTS = {'Package_DFN_QFN': [(f'Package_DFN_QFN/{n}', n) for n in (STQFN, 'Renesas_UQFN-16_2x2mm_P0.4mm', *add_parts.DRAWN)]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
