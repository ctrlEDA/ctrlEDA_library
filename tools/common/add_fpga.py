#!/usr/bin/env python3
"""Adds the FPGA with flash inside and the bus switch that puts it on a 5 V bus: the library Lattice_FPGA and SN74CB3T16211 in the library Logic.

  tools/common/add_fpga.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

LCMXO2-640HC in QFN-48: the places, banks and second functions of the 40 I/O are those of the database of Project Trellis (MachXO2, LCMXO2-640, QFN48), the supply pins those of a published KiCad symbol of the same chip. Both name the same I/O.
Its case is that of the iCE40 UltraPlus (one drawing for both in FPGA-DS-02053), so it has the KiCad footprint of that chip.
SN74CB3T16211: the drawing "DGG, DGV or DL package" of the datasheet SCDS147.
"""
import sys

import add_parts
from add_parts import I, IO, PI, box
from land_patterns import border, footprint, grid, gull

QFN, TVSOP = 'QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm', 'TSSOP-56_4.4x11.3mm_P0.4mm'
BANKS = {
    0: {37: 'PT11D/DONE', 38: 'PT11C/INITN', 40: 'PT10D/PROGRAMN', 41: 'PT10C/JTAGENB', 42: 'PT9D/SDA/PCLKC0_0', 43: 'PT9C/SCL/PCLKT0_0', 44: 'PT7D/TMS', 45: 'PT7C/TCK', 47: 'PT7B/TDI', 48: 'PT7A/TDO'},
    1: {36: 'PR3C', 35: 'PR3D', 34: 'PR5C/PCLKT1_0', 33: 'PR5D/PCLKC1_0', 32: 'PR6C', 31: 'PR6D', 29: 'PR7A', 28: 'PR7B', 27: 'PR7C', 26: 'PR7D'},
    2: {14: 'PB4A/CSSPIN', 15: 'PB4B', 16: 'PB6A/MCLK/CCLK', 17: 'PB6B/SO/SPISO', 18: 'PB6C/PCLKT2_0', 19: 'PB6D/PCLKC2_0', 20: 'PB10C/PCLKT2_1', 21: 'PB10D/PCLKC2_1', 23: 'PB14C/SN', 24: 'PB14D/SI/SISPI'},
    3: {2: 'PL2A', 3: 'PL2B', 4: 'PL2C/PCLKT3_2', 5: 'PL2D/PCLKC3_2', 7: 'PL3A', 8: 'PL3B', 9: 'PL5A/PCLKT3_1', 10: 'PL5B/PCLKC3_1', 11: 'PL6A', 12: 'PL6B'},
}
SUPPLY = [(1, 'VCC'), (25, 'VCC'), (39, 'VCCIO0'), (46, 'VCCIO0'), (30, 'VCCIO1'), (13, 'VCCIO2'), (22, 'VCCIO2'), (6, 'VCCIO3')]
assert sorted([n for b in BANKS.values() for n in b] + [n for n, _ in SUPPLY]) == list(range(1, 49))


def machxo2(mpn, about):
    bank = lambda b: [(n, t, IO) for n, t in BANKS[b].items()]
    return box(mpn, 'U', QFN, [*bank(3), None, *bank(2)], [*bank(0), None, *bank(1)], [(n, t, PI) for n, t in SUPPLY], [(49, 'GND', PI)], half=17, manufacturer='Lattice Semiconductor', mpn=mpn,
               description=f'FPGA with flash inside, 640 LUT, 40 I/O, 18 kbit RAM, one supply 2.5 V or 3.3 V, {about}, QFN-48 7 x 7 mm', keywords='fpga cpld machxo2 lattice non-volatile instant-on jtag',
               datasheet='https://www.latticesemi.com/view_document?document_id=38834')


def cb3t16211(mpn, footprint, case):
    a = {**{i + 1: n for i, n in enumerate([2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14])}}, {**{i + 1: n for i, n in enumerate([15, 16, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28])}}
    b = {**{i + 1: n for i, n in enumerate([54, 53, 52, 51, 50, 48, 47, 46, 45, 44, 43, 42])}}, {**{i + 1: n for i, n in enumerate([41, 40, 39, 37, 36, 35, 34, 33, 32, 31, 30, 29])}}
    assert sorted([*a[0].values(), *a[1].values(), *b[0].values(), *b[1].values(), 1, 8, 17, 19, 38, 49, 55, 56]) == list(range(1, 57))
    side = lambda pins, s: [(n, f'1{s}{i}', IO) for i, n in pins[0].items()] + [None] + [(n, f'2{s}{i}', IO) for i, n in pins[1].items()]
    symbol = box(mpn, 'U', footprint, [(56, '~{1OE}', I), (55, '~{2OE}', I), None, *side(a, 'A')], [None, None, None, *side(b, 'B')], [(17, 'VCC', PI)], [(n, 'GND', PI) for n in (8, 19, 38, 49)], half=6, manufacturer='Texas Instruments', mpn=mpn,
                 description=f'Bus switch, 2 x 12 channels, supply 2.3 V to 3.6 V, 5 V tolerant, shifts 5 V down to the supply, about 5 ohm, {case}', keywords='fet bus switch level shifter translator 5v tolerant cb3t 16211', datasheet='https://www.ti.com/lit/ds/symlink/sn74cb3t16211.pdf')
    symbol['pins'].append(dict(number='1', name='NC', type='no_connect', length=0, at=[0, 0], angle=0, hidden=True))
    return symbol


add_parts.SYMBOLS = {
    'Lattice_FPGA': [machxo2(f'LCMXO2-640HC-{speed}SG48{grade}', f'speed {speed}, {"0 to 85" if grade == "C" else "-40 to 100"} °C at the junction') for speed in (4, 5, 6) for grade in 'CI'],
    'Logic': [cb3t16211('SN74CB3T16211DGVR', TVSOP, 'TVSOP-56 4.4 x 11.3 mm'), cb3t16211('SN74CB3T16211DGGR', 'TSSOP-56_6.1x14mm_P0.5mm', 'TSSOP-56 6.1 x 14 mm')]}
side = border(grid(12, 0.5), grid(12, 0.5), (3.3, 0.4, 0.25), (3.3, 0.4, 0.25))
add_parts.SHAPES = {QFN: footprint(QFN, '', 7, 7, [(k, *v) for k, v in side.items()] + [(49, 0, 0, 5.6, 5.6)], 0.9)[1],
                    TVSOP: gull(56, 4.4, 11.3, 1.05, 6.4, 0.6, 0.18, 0.13, 0.4)}
add_parts.FOOTPRINTS = {'Package_DFN_QFN': [(f'Package_DFN_QFN/{QFN}', QFN)], 'Package_SO': [(f'Package_SO/{TVSOP}', TVSOP), ('Package_SO/TSSOP-56_6.1x14mm_P0.5mm', None)]}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
