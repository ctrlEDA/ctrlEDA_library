#!/usr/bin/env python3
"""Adds the FPGA with flash inside and the bus switch that puts it on a 5 V bus: the libraries Lattice_FPGA and Gowin_FPGA and SN74CB3T16211 in the library Logic.

  tools/common/add_fpga.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

LCMXO2-640HC in QFN-48: the places, banks and second functions of the 40 I/O are those of the database of Project Trellis (MachXO2, LCMXO2-640, QFN48), the supply pins those of a published KiCad symbol of the same chip. Both name the same I/O.
Its case is that of the iCE40 UltraPlus (one drawing for both in FPGA-DS-02053), so it has the KiCad footprint of that chip.
GW1N-1 in CS30: the list UG107 of Gowin, the size of the case and the pads from UG103. That the letters of the balls are the five rows and the numbers the six columns follows from the size of the case.
GW1N-1P5 in QN48X: the lists UG174 and UG103 of Gowin; it has the case, the supply and the pins for configuration at the same places as the LCMXO2, but JTAGSEL_N is active low where JTAGENB is active high.
GW1N-UV2 in QN48 (6 x 6 mm, pins at 0.4 mm): the supply pins and the land pattern from UG103 of Gowin; the I/O from a map that others made of the list UG171, compared at 17 pins with the published schematic of a board that carries the chip.
iCE40UP5K in QFN-48 (SG48): the symbol and the footprint of KiCad; the numbers of the I/O were compared with the database of Project IceStorm.
SN74CB3T16211: the drawing "DGG, DGV or DL package" of the datasheet SCDS147.
"""
import sys

import add_parts
from add_parts import I, IO, PI, box, like
from land_patterns import border, footprint, grid, gull

QFN, QFN6, TVSOP = 'QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm', 'QFN-48-1EP_6x6mm_P0.4mm_EP4.3x4.3mm', 'TSSOP-56_4.4x11.3mm_P0.4mm'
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


GOWIN = {
    0: {37: 'IOT18B/DONE', 38: 'IOT18A/READY', 40: 'IOT16B/RECONFIG_N', 41: 'IOT16A/JTAGSEL_N', 42: 'IOT14B/SDA/GCLKC_1', 43: 'IOT14A/SCL/GCLKT_1', 44: 'IOT9B/TMS', 45: 'IOT9A/TCK', 47: 'IOT7B/TDI', 48: 'IOT7A/TDO'},
    1: {36: 'IOR1A', 35: 'IOR1B', 34: 'IOR11A/GCLKT_2', 33: 'IOR11B/GCLKC_2', 32: 'IOR13A', 31: 'IOR13B', 29: 'IOR15A', 28: 'IOR15B', 27: 'IOR17A', 26: 'IOR17B'},
    2: {14: 'IOB2A', 15: 'IOB2B', 16: 'IOB5A/SCLK', 17: 'IOB5B/SO', 18: 'IOB7A/GCLKT_4', 19: 'IOB7B/GCLKC_4', 20: 'IOB9A/GCLKT_3', 21: 'IOB9B/GCLKC_3', 23: 'IOB18A/SSPI_CS_N', 24: 'IOB18B/SI'},
    3: {2: 'IOL4A', 3: 'IOL4B', 4: 'IOL6A/GCLKT_7', 5: 'IOL6B/GCLKC_7', 7: 'IOL11A', 8: 'IOL11B', 9: 'IOL12A/GCLKT_6', 10: 'IOL12B/GCLKC_6', 11: 'IOL17A', 12: 'IOL17B'},   # banks 5, 4 and 3
}
GOWIN_SUPPLY = [(1, 'VCC/VCCX'), (25, 'VCC/VCCX'), (39, 'VCCIO0'), (46, 'VCCIO0'), (30, 'VCCIO1'), (13, 'VCCIO2'), (22, 'VCCIO2'), (6, 'VCCIO3/4/5')]
assert all(sorted(GOWIN[b]) == sorted(BANKS[b]) for b in BANKS) and [n for n, _ in GOWIN_SUPPLY] == [n for n, _ in SUPPLY]


def gw1n(speed):
    bank = lambda b: [(n, t, IO) for n, t in GOWIN[b].items()]
    return box(f'GW1N-UV1P5QN48X{speed.replace("/", "-")}', 'U', QFN, [*bank(3), None, *bank(2)], [*bank(0), None, *bank(1)], [(n, t, PI) for n, t in GOWIN_SUPPLY], [(49, 'GND', PI)], half=17, manufacturer='Gowin Semiconductor', mpn=f'GW1N-UV1P5QN48X{speed}',
               description=f'FPGA with flash inside, 1584 LUT, 40 I/O, 72 kbit RAM, one supply 1.8 V, 2.5 V or 3.3 V, speed {speed}, QFN-48 7 x 7 mm', keywords='fpga gowin littlebee non-volatile instant-on jtag', datasheet='https://cdn.gowinsemi.com.cn/UG174E.pdf')


GW2 = {
    0: {3: 'IOT16A/JTAGSEL_N', 4: 'IOT14B/GCLKC_1', 5: 'IOT14A/GCLKT_1', 6: 'IOT11A/GCLKT_0', 7: 'IOT11B/GCLKC_0', 8: 'IOT9B/TMS', 9: 'IOT9A/TCK', 10: 'IOT7B/TDI', 11: 'IOT7A/TDO', 13: 'IOT2A/MODE0', 48: 'IOT16B/RECONFIG_N'},
    1: {47: 'IOR1A', 46: 'IOR1B', 45: 'IOR3A', 44: 'IOR3B', 43: 'IOR5A', 42: 'IOR5B', 41: 'IOR11A/GCLKT_2', 40: 'IOR11B/GCLKC_2', 39: 'IOR13B', 38: 'IOR13A'},
    2: {28: 'IOB5B', 29: 'IOB5A', 30: 'IOB7B/GCLKC_4', 31: 'IOB7A/GCLKT_4', 32: 'IOB13B', 33: 'IOB13A', 34: 'IOB18A', 35: 'IOB18B'},
    3: {15: 'IOL4A', 14: 'IOL4B', 16: 'IOL5A', 17: 'IOL5B', 18: 'IOL6A/GCLKT_7', 19: 'IOL6B/GCLKC_7', 20: 'IOL11A', 21: 'IOL11B', 23: 'IOL15A', 22: 'IOL15B', 27: 'IOL17A', 24: 'IOL17B'},   # banks 5, 4 and 3
}
GW2_SUPPLY = [(12, 'VCC'), (37, 'VCC/VCCIO1'), (1, 'VCCIO0'), (36, 'VCCIO2/VCCX'), (25, 'VCCIO3/4/5')]
assert sorted([n for b in GW2.values() for n in b] + [n for n, _ in GW2_SUPPLY] + [2, 26]) == list(range(1, 49))


def gw1n2():
    bank = lambda b: [(n, t, IO) for n, t in GW2[b].items()]
    return box('GW1N-UV2QN48C6-I5', 'U', QFN6, [*bank(3), None, *bank(2)], [*bank(0), None, *bank(1)], [(n, t, PI) for n, t in GW2_SUPPLY], [(2, 'VSS', PI), (26, 'VSS', PI), (49, 'EPAD', PI)], half=17, manufacturer='Gowin Semiconductor', mpn='GW1N-UV2QN48C6/I5',
               description='FPGA with flash inside, 2304 LUT, 41 I/O, 72 kbit RAM, one supply 1.8 V, 2.5 V or 3.3 V, speed C6/I5, QFN-48 6 x 6 mm', keywords='fpga gowin littlebee non-volatile instant-on jtag', datasheet='https://cdn.gowinsemi.com.cn/UG171E.pdf')


ICE = {
    0: {23: 'IOT_37a', 25: 'IOT_36b', 26: 'IOT_39a', 27: 'IOT_38b', 28: 'IOT_41a', 31: 'IOT_42b', 32: 'IOT_43a', 34: 'IOT_44b', 35: 'IOT_46b/G0', 36: 'IOT_48b', 37: 'IOT_45a/G1', 38: 'IOT_50b', 42: 'IOT_51a', 43: 'IOT_49a'},
    1: {9: 'IOB_16a', 10: 'IOB_18a', 11: 'IOB_20a', 12: 'IOB_22a', 13: 'IOB_24a', 14: 'IOB_32a/SPI_SO', 15: 'IOB_34a/SPI_SCK', 16: 'IOB_35b/SPI_SS', 17: 'IOB_33b/SPI_SI', 18: 'IOB_31b', 19: 'IOB_29b', 20: 'IOB_25b/G3', 21: 'IOB_23b'},
    2: {2: 'IOB_6a', 3: 'IOB_9b', 4: 'IOB_8a', 6: 'IOB_13b', 44: 'IOB_3b/G6', 45: 'IOB_5b', 46: 'IOB_0a', 47: 'IOB_2a', 48: 'IOB_4a'},
}
ICE_SUPPLY = [(5, 'VCC'), (30, 'VCC'), (29, 'VCCPLL'), (33, 'VCCIO_0'), (22, 'SPI_VCCIO1'), (1, 'VCCIO_2'), (24, 'VPP_2V5')]
OC = 'open_collector'
assert sorted([n for b in ICE.values() for n in b] + [n for n, _ in ICE_SUPPLY] + [7, 8, 39, 40, 41]) == list(range(1, 49))


def ice40(mpn, about):
    bank = lambda b: [(n, t, IO) for n, t in ICE[b].items()]
    return box(mpn, 'U', QFN, [(8, '~{CRESET_B}', I), (7, 'CDONE', OC), None, *bank(1), None, *bank(2)], [*bank(0), None, (39, 'RGB0', OC), (40, 'RGB1', OC), (41, 'RGB2', OC)], [(n, t, PI) for n, t in ICE_SUPPLY], [(49, 'GND', PI)], half=16, manufacturer='Lattice Semiconductor', mpn=mpn,
               description=f'FPGA, 5280 LUT, 39 I/O (three of them open drain), 1 Mbit + 120 kbit RAM, core 1.2 V, I/O 1.8 V to 3.3 V, once programmable memory inside, {about}, QFN-48 7 x 7 mm', keywords='fpga ice40 ultraplus up5k lattice nvcm otp',
               datasheet='https://www.latticesemi.com/view_document?document_id=51968')


CS30 = 'Gowin_CS30_WLCSP-30_2.37x2.21mm_Layout6x5_P0.4mm'
BALLS = {
    0: {'B4': 'IOT2B/MODE0'},
    1: {'A3': 'IOR2A', 'B3': 'IOR2B', 'A4': 'IOR4A', 'B1': 'IOR5A/GCLKT_2', 'B2': 'IOR5B/GCLKC_2', 'E2': 'IOR6F/SI', 'D1': 'IOR6G/SO', 'D2': 'IOR6H/SSPI_CS_N', 'C1': 'IOR7A/GCLKT_3', 'C2': 'IOR7B/GCLKC_3'},
    2: {'D3': 'IOB11A/GCLKT_4', 'E3': 'IOB11B/GCLKC_4'},
    3: {'C6': 'IOL5A/GCLKT_7', 'C5': 'IOL5B/GCLKC_7', 'C4': 'IOL6A/TMS', 'A5': 'IOL6B/TCK', 'C3': 'IOL6C/SCLK', 'B5': 'IOL6D/TDI', 'B6': 'IOL6E/TDO', 'D6': 'IOL7A/GCLKT_6', 'D5': 'IOL7B/GCLKC_6', 'E4': 'IOL10A', 'D4': 'IOL10B'},
}
BALL_SUPPLY = [('E6', 'VCC'), ('A6', 'VCCIO0/3'), ('A1', 'VCCIO1/2'), ('E1', 'VCCIO1/2')]
BALL_AT = {f'{r}{c}': (round((c - 3.5) * 0.4, 2), round((2 - i) * 0.4, 2)) for i, r in enumerate('ABCDE') for c in range(1, 7)}
assert sorted([*(b for bank in BALLS.values() for b in bank), *(b for b, _ in BALL_SUPPLY), 'A2', 'E5']) == sorted(BALL_AT)


def gw1n1():
    bank = lambda b: [(n, t, IO) for n, t in BALLS[b].items()]
    return box('GW1N-LV1CS30C6-I5', 'U', CS30, [*bank(1), None, *bank(2)], [*bank(3), None, *bank(0)], [(n, t, PI) for n, t in BALL_SUPPLY], [('A2', 'VSS', PI), ('E5', 'VSS', PI)], half=11, manufacturer='Gowin Semiconductor', mpn='GW1N-LV1CS30C6/I5',
               description='FPGA with flash inside, 1152 LUT, 24 I/O, 72 kbit RAM, core 1.2 V, I/O 1.2 V to 3.3 V, WLCSP-30 2.37 x 2.21 mm, balls at 0.4 mm', keywords='fpga gowin littlebee small wlcsp non-volatile jtag', datasheet='https://cdn.gowinsemi.com.cn/UG107E.pdf')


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
    'Lattice_FPGA': [machxo2(f'LCMXO2-640HC-{speed}SG48{grade}', f'speed {speed}, {"0 to 85" if grade == "C" else "-40 to 100"} °C at the junction') for speed in (4, 5, 6) for grade in 'CI'] + [ice40('ICE40UP5K-SG48I', 'tray'), ice40('ICE40UP5K-SG48ITR', 'reel')],
    'Gowin_FPGA': [gw1n1(), gw1n('C7/I6'), gw1n('C6/I5'), gw1n2()],
    'Regulator_Linear': [like(('Regulator_Linear', 'AP2112K-3.3TRG1'), 'AP2112K-1.2TRG1', 'SOT-25-5', manufacturer='Diodes Incorporated', mpn='AP2112K-1.2TRG1', description='Linear regulator 1.2 V, 600 mA, input 2.5 V to 6 V, enable, SOT-25-5',
                              keywords='ldo linear regulator fixed positive', datasheet='https://www.diodes.com/assets/Datasheets/AP2112.pdf')],
    'Logic': [cb3t16211('SN74CB3T16211DGVR', TVSOP, 'TVSOP-56 4.4 x 11.3 mm'), cb3t16211('SN74CB3T16211DGGR', 'TSSOP-56_6.1x14mm_P0.5mm', 'TSSOP-56 6.1 x 14 mm')]}
side = border(grid(12, 0.5), grid(12, 0.5), (3.3, 0.4, 0.25), (3.3, 0.4, 0.25))
side6 = border(grid(12, 0.4), grid(12, 0.4), (2.8, 0.4, 0.2), (2.8, 0.4, 0.2))
add_parts.SHAPES = {QFN: footprint(QFN, '', 7, 7, [(k, *v) for k, v in side.items()] + [(49, 0, 0, 5.6, 5.6)], 0.9)[1],
                    QFN6: footprint(QFN6, '', 6, 6, [(k, *v) for k, v in side6.items()] + [(49, 0, 0, 4.3, 4.3)], 0.85)[1],
                    TVSOP: gull(56, 4.4, 11.3, 1.05, 6.4, 0.6, 0.18, 0.13, 0.4)}
balls = footprint(CS30, 'WLCSP-30, 2.37 x 2.21 x 0.6 mm, 6 x 5 balls at 0.4 mm, UG103 of Gowin', 2.37, 2.21, [(n, x, y, 0.2, 0.2) for n, (x, y) in BALL_AT.items()], 0.615)
add_parts.DRAWN[CS30] = (balls[0].replace('(roundrect_rratio 0.25)', '(roundrect_rratio 0.5)'), balls[1])
add_parts.FOOTPRINTS = {'Package_BGA': [(f'Package_BGA/{CS30}', CS30)], 'Package_DFN_QFN': [(f'Package_DFN_QFN/{QFN}', QFN), (f'Package_DFN_QFN/{QFN6}', QFN6)], 'Package_SO': [(f'Package_SO/{TVSOP}', TVSOP), ('Package_SO/TSSOP-56_6.1x14mm_P0.5mm', None)]}
add_parts.MODELS = {}
# Types of pins that were wrong in the library: everything was an input.
add_parts.PIN_TYPES = {'Logic': [('SN74LVC1G04DCKR', '1', 'no_connect'), ('SN74LVC1G04DCKR', '3', PI), ('SN74LVC1G04DCKR', '4', 'output'), ('SN74LVC1G04DCKR', '5', PI),
                                 *(('TMUX1511PWR', n, I) for n in ('1', '4', '10', '13')), *(('TMUX1511PWR', n, IO) for n in ('2', '3', '5', '6', '8', '9', '11', '12')), ('TMUX1511PWR', '7', PI), ('TMUX1511PWR', '14', PI)]}

if __name__ == '__main__': sys.exit(add_parts.main())
