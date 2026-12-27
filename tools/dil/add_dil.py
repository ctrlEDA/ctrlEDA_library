#!/usr/bin/env python3
"""Makes the pack DIL: cases DIP and DIL, and hybrid modules with the edge clip lead frames of Batten & Allen.

  tools/dil/add_dil.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

Hybrid_DIL       the board of a module: the pads on both sides of its two edges, where the lead frame is clipped on (F type, flat)
Hybrid_DIL_Case  the finished module as a case on the board that carries it
Package_DIP_THT  DIP and side-brazed CERDIP (footprints of KiCad, also with long pads)
Package_DIP_SMD  DIP with bent leads for SMD (footprints of KiCad)

The dimensions of the lead frames are those of the catalogue Dual In-Line Leadframes (F-Type) 2021. See README.md.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import add_parts  # noqa: E402
from add_parts import G, P, box  # noqa: E402

add_parts.PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'packs', 'DIL')
CATALOGUE = 'https://www.batten-allen.com/hubfs/Downloads/DIL-F-Type-2021.pdf'
MAKER = 'Batten & Allen'
SIZES = [(n, 7.62) for n in (6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 28)] + [(n, 10.16) for n in (22, 24)] + [(n, 15.24) for n in (24, 28, 32, 36, 40, 42, 48, 64)] + [(64, 22.86)]
# part: thickness of the board it is for, the range it takes, where its finger touches the board, the top break above the lower side of the board, smallest order
FRAMES = {'BA3500': (0.6, '0.62 to 0.70', 0.70, 0.66, '1 reel (50,000 leads)'), 'BA3501': (0.8, '0.79 to 0.87', 0.70, 0.84, '1 reel (50,000 leads)'),
          'BA3502': (1.0, '1.00 to 1.08', 0.70, 1.05, '1 reel (50,000 leads)'), 'BA3760': (1.6, '1.52 to 1.65', 0.85, 1.85, '500,000 leads')}
CLIP, THICK, WIDE, FINGER, NARROW, STAND, UNDER = 1.25, 0.25, 1.40, 0.60, 0.50, 2.00, 3.30     # UNDER: how much of the lead is left under the stand-off
SLACK = 0.035                       # between the edge of the board and the lead, on each side
SILVER_EDGE, PAD_LONG, PAD_WIDE = 0.30, 1.60, 1.20                      # copper stays 0.3 from the edge of the board

SYMBOLS, FOOTPRINTS, SHAPES, DRAWN = {k: [] for k in ('Hybrid_DIL', 'Hybrid_DIL_Case', 'Package_DIP_THT', 'Package_DIP_SMD')}, {k: [] for k in ('Hybrid_DIL', 'Hybrid_DIL_Case', 'Package_DIP_THT', 'Package_DIP_SMD')}, add_parts.SHAPES, add_parts.DRAWN
n = lambda v: f'{round(v, 4) + 0:g}'


def board(count, row):
    """The outside of the board of a module: the middles of the leads are to be `row` apart, and two modules in a line must not touch."""
    return round(row - THICK - 2 * SLACK, 2), round(count // 2 * 2.54 - 0.2, 2)


def places(count, x):
    """Number, side (-1 left), y (down) of every lead; pin 1 is at the upper left corner."""
    half = count // 2
    ys = [(i - (half - 1) / 2) * 2.54 for i in range(half)]
    return [(i + 1, -1, -x, y) for i, y in enumerate(ys)] + [(half + i + 1, 1, x, y) for i, y in enumerate(reversed(ys))]


def leads(count, wide, frame, x0=0.0, y0=0.0, top=0.0):
    """The leads of a module for gen3d. top: the height of the upper side of the board; x0, y0: its middle."""
    t, _, touch, high, _ = FRAMES[frame]
    low, out = top - t, []
    end = low - STAND
    head = max(low + high, top + 0.12 + THICK)               # the strip goes on up to the root of the upper finger
    for _, s, x, y in places(count, wide / 2):
        a, y = x0 + x, y0 + y
        front = [(-WIDE / 2, head), (WIDE / 2, head), (WIDE / 2, end + 0.45), (NARROW / 2, end), (NARROW / 2, end - UNDER), (-NARROW / 2, end - UNDER), (-NARROW / 2, end), (-WIDE / 2, end + 0.45)]
        face = (a, a + s * THICK)
        out.append(f'prism x {n(min(face))} {n(max(face))} ' + ' '.join(f'{n(y + p)} {n(z)}' for p, z in front))
        wave = [(0, 0.12), (0.30, 0.12), (touch, 0), (CLIP, 0.20)]
        for base, up in ((top, 1), (low, -1)):
            shape = [(a - s * u, base + up * z) for u, z in wave] + [(a - s * u, base + up * (z + THICK)) for u, z in reversed(wave)]
            out.append(f'prism y {n(y - FINGER / 2)} {n(y + FINGER / 2)} ' + ' '.join(f'{n(u)} {n(z)}' for u, z in shape))
    return out


def edges(name, count, row, frame):
    """The footprint on the board of the module. Its middle is the middle of the board."""
    wide, long = board(count, row)
    t = FRAMES[frame][0]
    out = [f'(footprint "{name}" (layer "F.Cu") (descr "Edges of a hybrid module DIL-{count}, board {n(wide)} x {n(long)} x {n(t)} mm, leads {frame} of {MAKER}") (attr smd exclude_from_pos_files)',
           f'(fp_text reference "REF**" (at 0 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
           f'(fp_text value "{name}" (at 0 {n(long / 2 + 1.2)}) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
    X, Y = wide / 2, long / 2
    out.append(f'(fp_rect (start {n(-X)} {n(-Y)}) (end {n(X)} {n(Y)}) (stroke (width 0.05) (type solid)) (fill none) (layer "Dwgs.User"))')
    # The room of the leads is a strip at each edge, joined over the upper edge of the board: the parts of the module go between them.
    a, b = X + THICK + SLACK + 0.25, X - SILVER_EDGE - PAD_LONG - 0.2
    for side in 'FB':
        ring = [(-a, -Y - 0.3), (a, -Y - 0.3), (a, Y), (b, Y), (b, -Y - 0.25), (-b, -Y - 0.25), (-b, Y), (-a, Y)]
        out.append(f'(fp_poly (pts {" ".join(f"(xy {n(x)} {n(y)})" for x, y in ring)}) (stroke (width 0.05) (type solid)) (fill none) (layer "{side}.CrtYd"))')
    for number, s, x, y in places(count, X - SILVER_EDGE - PAD_LONG / 2):
        for side in 'FB':                                      # no paste: a bump of solder would not let the clip on
            out.append(f'(pad "{number}" smd {"rect" if number == 1 else "roundrect"} (at {n(x)} {n(y)}) (size {PAD_LONG} {PAD_WIDE}) (layers "{side}.Cu" "{side}.Mask")' + (')' if number == 1 else ' (roundrect_rratio 0.2))'))
        # A plated hole at the inner end, past the finger (1.25 mm): the two pads are one net without the lead too.
        out.append(f'(pad "{number}" thru_hole circle (at {n(x - s * (PAD_LONG / 2 - 0.35))} {n(y)}) (size 0.6 0.6) (drill 0.3) (layers "*.Cu" "*.Mask"))')
        if number == 1:
            x, y = -b + 0.25, y
            out.append(f'(fp_poly (pts (xy {n(x - 0.2)} {n(y)}) (xy {n(x + 0.2)} {n(y - 0.28)}) (xy {n(x + 0.2)} {n(y + 0.28)})) (stroke (width 0.1) (type solid)) (fill yes) (layer "F.SilkS"))')
    return '\n'.join(out) + '\n)\n'


def case(name, count, row):
    """The footprint of the finished module on the board that carries it: holes as for a DIP, pin 1 at 0 0."""
    wide, long = board(count, row)
    half = count // 2
    cx, cy = row / 2, (half - 1) * 1.27
    x0, x1, y0, y1 = cx - wide / 2, cx + wide / 2, cy - long / 2, cy + long / 2
    out = [f'(footprint "{name}" (layer "F.Cu") (descr "Hybrid module DIL-{count}, rows {row} mm apart, board {n(wide)} x {n(long)} mm") (attr through_hole)',
           f'(fp_text reference "REF**" (at {n(cx)} {n(y0 - 1.1)}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
           f'(fp_text value "{name}" (at {n(cx)} {n(y1 + 1.1)}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
           f'(fp_text user "${{REFERENCE}}" (at {n(cx)} {n(cy)}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    line = lambda ax, ay, bx, by, layer, w: out.append(f'(fp_line (start {n(ax)} {n(ay)}) (end {n(bx)} {n(by)}) (stroke (width {w}) (type solid)) (layer "{layer}"))')
    sx0, sx1, sy0, sy1 = 1.16, row - 1.16, y0 - 0.12, y1 + 0.12
    for q in ((sx0, sy0, cx - 1, sy0), (cx + 1, sy0, sx1, sy0), (sx1, sy0, sx1, sy1), (sx1, sy1, sx0, sy1), (sx0, sy1, sx0, sy0)): line(*q, 'F.SilkS', 0.12)
    out.append(f'(fp_arc (start {n(cx + 1)} {n(sy0)}) (mid {n(cx)} {n(sy0 + 1)}) (end {n(cx - 1)} {n(sy0)}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
    for q in ((x0 + 1, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0 + 1), (x0, y0 + 1, x0 + 1, y0)): line(*q, 'F.Fab', 0.1)
    c = 1.05
    for q in ((-c, y0 - 0.25, row + c, y0 - 0.25), (row + c, y0 - 0.25, row + c, y1 + 0.25), (row + c, y1 + 0.25, -c, y1 + 0.25), (-c, y1 + 0.25, -c, y0 - 0.25)): line(*q, 'F.CrtYd', 0.05)
    for number, s, x, y in places(count, row / 2):
        out.append(f'(pad "{number}" thru_hole {"roundrect" if number == 1 else "circle"} (at {n(cx + x)} {n(cy + y)}) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask")' + (' (roundrect_rratio 0.15625))' if number == 1 else ')'))
    top = STAND + 1.0
    shape = ['colour 0.02 0.22 0.08', f'solid {n(cx)} {n(cy)} {n(wide)} {n(long)} {STAND} {top} 0 0'] + leads(count, wide, 'BA3502', cx, cy, top)
    for number, s, x, y in places(count, wide / 2 - SILVER_EDGE - PAD_LONG / 2):
        for z in (top, STAND - 0.035): shape.append(f'pin {n(cx + x)} {n(cy + y)} {PAD_LONG} {PAD_WIDE} {n(z)} {n(z + 0.035)}')
    shape.append(f'mark {n(x0 + 2.5)} {n(0)} 0.25 {top}')
    return '\n'.join(out) + '\n)\n', '\n'.join(shape) + '\n'


def dual(library, name, count, footprint, prefix='U', **fields):
    """A symbol with two rows: pin 1 at the upper left, the numbers run around as on the chip."""
    half = count // 2
    symbol = box(name, prefix, footprint, [(i + 1, '', P) for i in range(half)], [(count - i, '', P) for i in range(half)], half=3, **fields)
    top = symbol['graphics'][0]['rect'][1]
    symbol['graphics'] += [dict(circle=[-2 * G, top - G * 2 // 3, 300000], filled=True), dict(line=[-G // 2, top, -G // 2, top - G // 2]), dict(line=[-G // 2, top - G // 2, G // 2, top - G // 2]), dict(line=[G // 2, top - G // 2, G // 2, top])]
    SYMBOLS[library].append(symbol)


WORDS = 'dip dil dual in line'
for count, row in SIZES:
    size = f'DIL-{count}_W{row}mm'
    wide, long = board(count, row)
    for frame, (t, takes, _, _, order) in FRAMES.items():
        name = f'{size}_{frame}_{n(t)}mm'
        DRAWN[name] = (edges(name, count, row, frame), '\n'.join(leads(count, wide, frame)) + '\n')
        FOOTPRINTS['Hybrid_DIL'].append((f'Hybrid_DIL/{name}', name))
        dual('Hybrid_DIL', f'{size}_{frame}', count, name, 'J', manufacturer=MAKER, mpn=frame,
             description=f'Leads of a hybrid module DIL-{count}, rows {row} mm apart: {count} pieces of the lead frame {frame}, for a board of {n(t)} mm (takes {takes} mm). Board {n(wide)} x {n(long)} mm. Smallest order {order}',
             keywords=WORDS + ' hybrid module edge clip lead frame leadframe batten allen', datasheet=CATALOGUE)
    name = f'{size}_Hybrid'
    DRAWN[name] = case(name, count, row)
    FOOTPRINTS['Hybrid_DIL_Case'].append((f'Hybrid_DIL_Case/{name}', name))
    dual('Hybrid_DIL_Case', name, count, name, description=f'Hybrid module in a case DIL-{count}, rows {row} mm apart, board {n(wide)} x {n(long)} mm on edge clip leads', keywords=WORDS + ' hybrid module', datasheet=CATALOGUE)


# ---- the cases of KiCad ----------------------------------------------------------------------------------------------------------------------
def ceramic(text, count):
    """A side-brazed ceramic case: the size of the body is that of the footprint, the leads are brazed to its sides (JEDEC MS-015)."""
    xs, ys = [], []
    for a, b, c, d in re.findall(r'\(fp_line\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)(?:(?!\(fp_).)*?\(layer "F\.Fab"\)', text, re.S): xs += [float(a), float(c)]; ys += [float(b), float(d)]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx, cy, long = (x0 + x1) / 2, (y0 + y1) / 2, y1 - y0
    wide = 7.62 - THICK
    out = ['colour 0.30 0.24 0.27', f'solid {n(cx)} {n(cy)} {n(wide)} {n(long)} 1.0 3.0 0.3 0.3', f'pin {n(cx)} {n(cy)} 5.4 {n(min(long - 1.6, 12.7))} 3.0 3.25', f'well {n(cx)} {n(y0)} 0.8 2.5 4']
    for number, s, x, y in places(count, wide / 2):
        a, y = cx + x, (count // 2 - 1) * 1.27 + y
        front = [(-0.635, 2.6), (0.635, 2.6), (0.635, 0.9), (0.23, 0.5), (0.23, -3.3), (-0.23, -3.3), (-0.23, 0.5), (-0.635, 0.9)]
        out.append(f'prism x {n(min(a, a + s * THICK))} {n(max(a, a + s * THICK))} ' + ' '.join(f'{n(y + p)} {n(z)}' for p, z in front))
    out.append(f'mark {n(cx - 2.9)} {n(y0 + 0.8)} 0.2 3.0')
    return '\n'.join(out) + '\n'


def kicad(folder, models):
    for path in sorted(glob.glob(f'{folder}/Package_DIP.pretty/*.kicad_mod')):
        name = os.path.basename(path)[:-len('.kicad_mod')]
        found = re.fullmatch(r'(SMDIP|DIP|CERDIP)-(\d+)_W([\d.]+)mm(_Clearance8mm|_SideBrazed)?(_LongPads)?', name)
        if not found: continue
        kind, count, row, special, pads = found[1], int(found[2]), found[3], found[4], found[5]
        with open(path, encoding='utf-8') as file: text = file.read()
        own = None
        if kind == 'CERDIP':
            own = name.replace('_LongPads', '')
            SHAPES[own] = ceramic(text, count)
        elif not os.path.exists(f'{models}/{re.search(r"Package_DIP.3dshapes/[^)\s]*?(?=.wrl|.step)", text)[0]}.step'):
            continue                                         # KiCad has no 3D model of it
        library = 'Package_DIP_SMD' if kind == 'SMDIP' else 'Package_DIP_THT'
        FOOTPRINTS[library].append((f'Package_DIP/{name}', own))
        what = {'DIP': 'plastic', 'CERDIP': 'ceramic, side-brazed', 'SMDIP': 'plastic, leads bent for SMD'}[kind]
        if not pads: dual(library, name, count, name, description=f'Case DIP-{count}, {what}, rows {row} mm apart' + (', clearance 8 mm' if special == '_Clearance8mm' else ''), keywords=WORDS + ' case package')


add_parts.SYMBOLS, add_parts.FOOTPRINTS, add_parts.MODELS, add_parts.PIN_TYPES = SYMBOLS, FOOTPRINTS, {}, {}

if __name__ == '__main__':
    if len(sys.argv) == 5: kicad(sys.argv[3], sys.argv[4])
    sys.exit(add_parts.main())
