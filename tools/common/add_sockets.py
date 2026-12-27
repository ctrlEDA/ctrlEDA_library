#!/usr/bin/env python3
"""Adds the library Socket to the pack Common: sockets for chips in DIP and PLCC cases and ZIF sockets.

  tools/common/add_sockets.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

DIP     Assmann WSW, series AR (turned contacts: footprint and 3D model of KiCad) and LC (stamped contacts: the same holes, 3D shape from the catalogue)
PLCC    Assmann WSW A-CCS, through-hole (holes of KiCad, they agree with the catalogue) and SMD (land pattern of the drawing ASS 2455 CO)
ZIF     3M Textool (footprints of KiCad, 3D shape from the drawing 3U-0010-0999-3)
"""
import re
import sys

import add_parts
from add_parts import G, P, box
from land_patterns import footprint, grid

ASSMANN, MMM = 'Assmann WSW', '3M'
CATALOGUE = 'https://media.elv.com/file/251928_data.pdf'
DRAWING = 'https://static6.arrow.com/aropdfconversion/2a9710eb82bec9412da2977602fa31623c19dc4/ass_2455_co.pdf'
TEXTOOL = 'https://multimedia.3m.com/mws/media/494546O/3mtm-dip-sockets-100-2-54-mm-ts0365.pdf'
WORDS = 'ic socket holder dip dil dual in line'
SHAPES, DRAWN, FOOTPRINTS, SYMBOLS = add_parts.SHAPES, add_parts.DRAWN, [], []


def dual(name, count, case, **fields):
    """A socket with two rows: pin 1 at the upper left, the numbers run around as on the chip."""
    half = count // 2
    symbol = box(name, 'XU', case, [(i + 1, '', P) for i in range(half)], [(count - i, '', P) for i in range(half)], half=3, **fields)
    top = symbol['graphics'][0]['rect'][1]
    symbol['graphics'] += [dict(circle=[-2 * G, top - G * 2 // 3, 300000], filled=True), dict(line=[-G // 2, top, -G // 2, top - G // 2]), dict(line=[-G // 2, top - G // 2, G // 2, top - G // 2]), dict(line=[G // 2, top - G // 2, G // 2, top])]
    SYMBOLS.append(symbol)


# ---- DIP --------------------------------------------------------------------------------------------------------------------------------------
def stamped(count, row):
    """The series LC: A long, B wide, 5.16 high, on feet of 0.3; the leads 0.6 x 0.15 reach 3.3 under it."""
    half, length, wide = count // 2, count // 2 * 2.54, row + 2.54
    x, y = row / 2, (half - 1) * 1.27
    out = ['black', f'solid {x} {y} {wide} {length} 0.3 5.16 0.2 0.2', f'well {x} {y - length / 2} 0.9 2.5 6']
    inner = row - 3.1                                          # between the rows
    out.append(f'hollow {x} {y} {inner} {length + 1} 4.16 6')
    bars = 2 if row > 10 and count >= 24 else 1                # the big ones have a bar in the middle
    room = (length - 2 * 1.9 - (bars - 1) * 2.4) / bars
    for i in range(bars): out.append(f'hollow {x} {y - length / 2 + 1.9 + room / 2 + i * (room + 2.4):.3f} {inner} {room:.3f} 0 6')
    for i in range(half):
        for side, turn in ((0, 1), (row, -1)):
            at = i * 2.54
            out += [f'hollow {side + turn * 0.1:.3f} {at} 2 1.5 1.5 6', f'pin {side - turn * 0.7:.3f} {at} 0.15 1.1 1.6 4.8', f'pin {side + turn * 0.85:.3f} {at} 0.15 1.1 1.6 4.8',
                    f'pin {side + turn * 0.1:.3f} {at} 1.7 1.1 1.5 1.7', f'pin {side} {at} 0.15 0.6 -3.3 1.6']
    return '\n'.join(out) + '\n'


for series in ('LC', 'AR'):
    for count, row in [(n, 7.62) for n in (6, 8, 10, 14, 16, 18, 20, 24, 28)] + [(n, 15.24) for n in (24, 28, 32, 40)]:
        if series == 'LC' and count == 10: continue            # not in the series
        narrow = '/7' if row < 10 and count > 20 else ''
        kicad = f'DIP-{count}_W{row}mm_Socket'
        what = f'Socket for DIP-{count}, rows {row} mm apart, through-hole'
        name = f'DIP-{count}_Socket' + ('_W7.62mm' if narrow else '')
        if series == 'AR':
            FOOTPRINTS.append((f'Package_DIP/{kicad}', None))
            dual(name + '_Turned', count, kicad, manufacturer=ASSMANN, mpn=f'AR {count:02}-HZL{narrow}-TT', description=what + ', turned contacts, 3 A', keywords=WORDS + ' machined precision round', datasheet=CATALOGUE)
        else:
            own = kicad + '_Stamped'
            SHAPES[own] = stamped(count, row)
            FOOTPRINTS.append((f'Package_DIP/{kicad}', own, own))
            dual(name, count, own, manufacturer=ASSMANN, mpn=f'A {count:02}-LC' + ('/7-T' if narrow else '-TT'), description=what + ', stamped contacts, 1 A', keywords=WORDS + ' low cost', datasheet=CATALOGUE)


# ---- PLCC -------------------------------------------------------------------------------------------------------------------------------------
def frame(across, down, wide, high, z0, z1, floor, x0=0, y0=0, holes=False):
    """The body of a PLCC socket. across, down: contacts on the upper and on the left side; wide, high: outside. The chip (JEDEC MS-018) is 4.83 mm wider than its row of leads."""
    room_x, room_y = (across - 1) * 1.27 + 4.83 + 0.2, (down - 1) * 1.27 + 4.83 + 0.2
    out = ['black', f'solid {x0} {y0} {wide} {high} {z0} {z1} 1.9 0.6', f'hollow {x0} {y0} {room_x:.3f} {room_y:.3f} {floor} {z1 + 1}']
    for sx, sy, turn in ((1, -1, 45), (-1, 1, 45)):            # the slots for the tool that takes the chip out
        out.append(f'hollow {x0 + sx * room_x / 2:.3f} {y0 + sy * room_y / 2:.3f} 3 1.2 {floor} {z1 + 1} {turn}')
    if holes and across > 5:
        for sx in (-1, 1):
            for sy in (-1, 1): out.append(f'well {x0 + sx * room_x / 6:.3f} {y0 + sy * room_y / 6:.3f} {min(room_x, room_y) / 9:.3f} {z0 - 1} {z1}')
    for i in range(across):
        at = x0 + (i - (across - 1) / 2) * 1.27
        for s in (1, -1):
            wall = room_y / 2
            out += [f'hollow {at:.3f} {y0 + s * (wall + 0.5):.3f} 0.8 1.2 {floor} {z1 + 1}', f'pin {at:.3f} {y0 + s * (wall + 0.75):.3f} 0.55 0.2 {floor} {z1 - 0.7:.2f}', f'pin {at:.3f} {y0 + s * (wall + 0.35):.3f} 0.55 0.75 {z1 - 2.1:.2f} {z1 - 1.8:.2f}']
    for i in range(down):
        at = y0 + (i - (down - 1) / 2) * 1.27
        for s in (1, -1):
            wall = room_x / 2
            out += [f'hollow {x0 + s * (wall + 0.5):.3f} {at:.3f} 1.2 0.8 {floor} {z1 + 1}', f'pin {x0 + s * (wall + 0.75):.3f} {at:.3f} 0.2 0.55 {floor} {z1 - 0.7:.2f}', f'pin {x0 + s * (wall + 0.35):.3f} {at:.3f} 0.75 0.55 {z1 - 2.1:.2f} {z1 - 1.8:.2f}']
    out.append(f'mark {x0} {y0 - room_y / 2 + 1.6:.3f} 0.4 {floor}')
    return out


def around(across, down):
    """The numbers on the four sides of a PLCC: 1 is in the middle of the upper side, they run to the left."""
    count, first = 2 * (across + down), (across + 1) // 2
    top = list(range(first, 0, -1)) + list(range(count, count - (across - first), -1))
    left = list(range(first + 1, first + 1 + down))
    bottom = list(range(left[-1] + 1, left[-1] + 1 + across))
    return top, left, bottom, list(range(bottom[-1] + down, bottom[-1], -1))


def plcc(count, across, down, thru, smd):
    """thru, smd: the outside of the socket with leads and of the SMD one, (wide, high)."""
    top, left, bottom, right = around(across, down)
    kicad, land = f'PLCC-{count}_THT-Socket', f'PLCC-{count}_SMD-Socket_Assmann_A-CCS'
    # Through-hole: the shape stands where the holes are; the first hole is at 0 0.
    holes = lambda: {k: tuple(map(float, at.split()[:2])) for k, at in re.findall(r'\(pad "(\d+)" \w+ \w+\s*\(at ([^)]*)\)', open(f'{sys.argv[3]}/Package_LCC.pretty/{kicad}.kicad_mod', encoding='utf-8').read())}
    if len(sys.argv) == 5:
        pads = holes()
        x0, y0 = ((min(v) + max(v)) / 2 for v in zip(*pads.values()))
        for row, axis, n in ((top, 0, across), (bottom, 0, across), (left, 1, down), (right, 1, down)):      # every hole lies at its contact
            for i, number in enumerate(row):
                off = pads[str(number)][axis] - (x0, y0)[axis] - (i - (n - 1) / 2) * 1.27
                assert abs(off) < 1.3, (kicad, number, off)
        shape = frame(across, down, *thru, 1.2, 8.0, 3.2, x0, y0, holes=True)
        shape += [f'pin {x} {y} 0.5 0.3 -3.35 1.3' for x, y in pads.values()]
        shape += [f'body {x0 + sx * (thru[0] / 2 - 1.2):.3f} {y0 + sy * (thru[1] / 2 - 1.2):.3f} 1.2 1.2 0 1.3' for sx in (1, -1) for sy in (1, -1)]
        SHAPES[kicad] = '\n'.join(shape) + '\n'
    FOOTPRINTS.append((f'Package_LCC/{kicad}', kicad))
    # SMD: pads 0.76 x 1.78, their middle 1.70 mm out of the last contact of the other side
    px, py = (across - 1) * 0.635 + 1.70, (down - 1) * 0.635 + 1.70
    at = {**{n: (x, py, 0.76, 1.78) for n, x in zip(top, grid(across, 1.27))}, **{n: (x, -py, 0.76, 1.78) for n, x in zip(bottom, grid(across, 1.27))},
          **{n: (-px, -y, 1.78, 0.76) for n, y in zip(left, grid(down, 1.27))}, **{n: (px, -y, 1.78, 0.76) for n, y in zip(right, grid(down, 1.27))}}
    text, _ = footprint(land, f'Socket for PLCC-{count}, SMD, land pattern of the drawing ASS 2455 CO', *smd, [(n, *at[n]) for n in sorted(at)], 4.6, square=tuple(at), one=(0, smd[1] / 2 + 0.3))
    shape = frame(across, down, *smd, 0.15, 4.6, 1.1)
    shape.append(f'hollow 0 0 {2 * px + 1.9:.3f} {2 * py + 1.9:.3f} 0 0.45')
    shape += [f'pin {x:.3f} {-y:.3f} {w - 0.3:.2f} {h - 0.3:.2f} 0 0.2' for x, y, w, h in at.values()]
    DRAWN[land] = (text, '\n'.join(shape) + '\n')
    FOOTPRINTS.append((f'Package_LCC/{land}', land))
    pins = lambda row: [(n, '', P) for n in row]
    for case, end, how, sheet in ((kicad, 'T', 'through-hole', CATALOGUE), (land, 'SM', 'SMD', DRAWING)):
        symbol = box(f'PLCC-{count}_Socket_' + ('THT' if end == 'T' else 'SMD'), 'XU', case, pins(left), pins(right), pins(top), pins(bottom), half=across + 1, manufacturer=ASSMANN, mpn=f'A-CCS {count:03}-Z-{end}',
                     description=f'Socket for PLCC-{count}, {how}, 1 A', keywords='ic socket holder plcc chip carrier', datasheet=sheet)
        symbol['graphics'].append(dict(circle=[0 if across % 2 else -G, symbol['graphics'][0]['rect'][1] - G * 2 // 3, 300000], filled=True))
        SYMBOLS.append(symbol)


for row in ((20, 5, 5, (15.50, 15.50), (15.70, 15.70)), (28, 7, 7, (18.05, 18.05), (18.19, 18.19)), (32, 7, 9, (18.05, 20.60), (18.19, 20.80)), (44, 11, 11, (23.50, 23.50), (23.25, 23.25)),
            (52, 13, 13, (25.88, 25.88), (25.80, 25.80)), (68, 17, 17, (31.66, 31.66), (30.85, 30.85)), (84, 21, 21, (36.66, 36.66), (35.90, 35.90))): plcc(*row)


# ---- ZIF --------------------------------------------------------------------------------------------------------------------------------------
def zif(row, half, long, wide):
    """Textool: the body 11.9 high, its end with the lever 10.5 before the first contact; the lever is drawn down, 12.2 out of the body."""
    x, y, reach = row / 2, long / 2 - 10.5, (half - 1) * 2.54
    out = ['colour 0.02 0.16 0.06', f'solid {x} {y:.3f} {wide} {long} 8 11.9 1 1', f'solid {x} {y:.3f} {wide - 1.2:.3f} {long - 1:.3f} 0.6 8 0.6 0.6']
    for side in (0, row):
        out.append(f'hollow {side} {reach / 2:.3f} 3.3 {reach + 2:.3f} 9.4 13')
        for i in range(half): out += [f'pin {side - 0.45} {i * 2.54:.3f} 2.2 0.3 9 11.5', f'pin {side + 0.45} {i * 2.54 + 0.5:.3f} 2.2 0.3 9 11.5', f'pin {side} {i * 2.54:.3f} 0.76 0.3 -2.8 0.8']
    out += [f'well {x} {y + s * (long / 2 - 2.6):.3f} 1.5 11.2 13' for s in (1, -1)]
    left = x - wide / 2 + 1.0
    out += [f'pin {left:.3f} -12.8 1.2 6.4 5.4 6.6', f'solid {left:.3f} -19.1 4.6 7.2 3.7 8.3 1.4 1.4', f'hollow {left:.3f} -9.5 1.6 4 5 13']
    return '\n'.join(out) + '\n'


for count, row, span, code, long, wide in (
        (14, 7.62, 'W4.3mm_W5.08mm_W7.62mm_W10.16mm_W10.9mm', '214-3339', 32.5, 15.0), (16, 7.62, 'W4.3mm_W5.08mm_W7.62mm_W10.16mm_W10.9mm', '216-3340', 35.3, 15.2), (18, 7.62, 'W4.3mm_W5.08mm_W7.62mm_W10.16mm_W10.9mm', '218-3341', 37.8, 15.0),
        (20, 7.62, 'W4.3mm_W5.08mm_W7.62mm_W10.16mm_W10.9mm', '220-3342', 40.2, 15.0), (22, 10.16, 'W6.9mm_W7.62mm_W10.16mm_W12.7mm_W13.5mm', '222-3343', 43.1, 17.8), (24, 7.62, 'W4.3mm_W5.08mm_W7.62mm_W10.16mm_W10.9mm', '224-5248', 45.3, 15.2),
        (28, 10.16, 'W6.9mm_W7.62mm_W10.16mm_W12.7mm_W13.5mm', '228-4817', 50.5, 17.8), (40, 25.4, 'W22.1mm_W22.86mm_W25.4mm_W27.94mm_W28.7mm', '240-3639', 65.5, 33.0),
        # not in this drawing: the outside as the footprint of KiCad has it
        (24, 15.24, 'W11.9mm_W12.7mm_W15.24mm_W17.78mm_W18.5mm', '224-1275', 45.24, 22.9), (28, 15.24, 'W11.9mm_W12.7mm_W15.24mm_W17.78mm_W18.5mm', '228-1277', 50.34, 22.9), (32, 15.24, 'W11.9mm_W12.7mm_W15.24mm_W17.78mm_W18.5mm', '232-1285', 55.44, 22.9),
        (40, 15.24, 'W11.9mm_W12.7mm_W15.24mm_W17.78mm_W18.5mm', '240-1280', 65.54, 22.9), (42, 15.24, 'W11.9mm_W12.7mm_W15.24mm_W17.78mm_W18.5mm', '242-1281', 68.14, 22.9)):
    case = f'DIP_Socket-{count}_{span}_3M_{code}-00-0602J'
    SHAPES[case] = zif(row, count // 2, long, wide)
    FOOTPRINTS.append((f'Socket/{case}', case))
    dual(f'ZIF-{count}_W{row}mm', count, case, manufacturer=MMM, mpn=f'{code}-00-0602J', description=f'ZIF socket for DIP-{count}, takes rows {row} mm apart, with a lever, through-hole', keywords=WORDS + ' zif zero insertion force textool programmer test', datasheet=TEXTOOL)

add_parts.SYMBOLS, add_parts.FOOTPRINTS, add_parts.MODELS, add_parts.PIN_TYPES = {'Socket': SYMBOLS}, {'Socket': FOOTPRINTS}, {}, {}

if __name__ == '__main__': sys.exit(add_parts.main())
