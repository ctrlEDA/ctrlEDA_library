"""Draws a footprint and a simple 3D shape from the land pattern of a datasheet. Used by add_greenpak.py; it is not run by itself.

A pad is (number, x, y, w, h) in mm, or (number, [(x, y), ...]) for a copper area that is not a rectangle. y points up, as in the datasheets.
"""


def row(first, x, ys, w, h): return [(first + i, x, y, w, h) for i, y in enumerate(ys)]


def border(side, end, left, bottom, right=None, top=None):
    """Pads around a case, numbered from the upper left corner down and around. side: positions along the left and the right side, from the middle outwards
    up; end: the same along the bottom and the top. left, bottom, right, top: (distance of the pad centre from the middle, length, width)."""
    right, top = right or left, top or bottom
    down, across = sorted(side, reverse=True), sorted(end)
    pads = [(-left[0], y, left[1], left[2]) for y in down] + [(x, -bottom[0], bottom[2], bottom[1]) for x in across]
    pads += [(right[0], y, right[1], right[2]) for y in reversed(down)] + [(x, top[0], top[2], top[1]) for x in reversed(across)]
    return {i + 1: pad for i, pad in enumerate(pads)}


def grid(count, pitch): return [round((i - (count - 1) / 2) * pitch, 4) for i in range(count)]


def corners(pad):
    if len(pad) == 2: return pad[1]
    _, x, y, w, h = pad
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


def footprint(name, description, width, height, pads, tall, square=(), one=None):
    """The text of the .kicad_mod file and the text of the 3D shape. square: numbers of pads without rounded corners (exposed pads). one: the place of the mark of pin 1, if it is not at the upper left corner."""
    n = lambda v: f'{round(v, 4):g}'
    at = lambda x, y: f'{n(x)} {n(-y)}'
    boxes = [(min(x for x, _ in c), min(y for _, y in c), max(x for x, _ in c), max(y for _, y in c)) for c in map(corners, pads)]
    X, Y = width / 2, height / 2
    cx, cy = max([X, *(max(-b[0], b[2]) for b in boxes)]) + 0.25, max([Y, *(max(-b[1], b[3]) for b in boxes)]) + 0.25
    out = [f'(footprint "{name}" (layer "F.Cu") (descr "{description}") (attr smd)',
           f'(fp_text reference "REF**" (at 0 {n(-cy - 0.8)}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
           f'(fp_text value "{name}" (at 0 {n(cy + 0.8)}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    line = lambda a, b, layer, w: out.append(f'(fp_line (start {at(*a)}) (end {at(*b)}) (stroke (width {w}) (type solid)) (layer "{layer}"))')
    poly = lambda points, layer, w, fill: out.append(f'(fp_poly (pts {" ".join(f"(xy {at(*p)})" for p in points)}) (stroke (width {w}) (type solid)) (fill {fill}) (layer "{layer}"))')
    # The silkscreen: the ends of the upper and the lower edge that no pad reaches, and a triangle at pin 1.
    sx, sy, free = X + 0.11, Y + 0.16, 0.06 + 0.15
    for s in (1, -1):
        near = [b for b in boxes if (b[3] if s > 0 else -b[1]) > sy - free]
        reach = max([-min(b[0] for b in near), max(b[2] for b in near)]) + free if near else 0
        if one and s > 0: reach = max(reach, 0.5)              # the mark of pin 1 stands in this edge
        if sx - reach > 0.1:
            line((reach, s * sy), (sx, s * sy), 'F.SilkS', 0.12)
            if s < 0 or one: line((-sx, s * sy), (-reach, s * sy), 'F.SilkS', 0.12)
    tx, ty = one or (min(-X, boxes[0][0]) + 0.1, max(sy, boxes[0][3] + 0.21))
    poly([(tx, ty), (tx - 0.2, ty + 0.28), (tx + 0.2, ty + 0.28)], 'F.SilkS', 0.12, 'yes')
    for a, b in (((-cx, cy), (cx, cy)), ((cx, cy), (cx, -cy)), ((cx, -cy), (-cx, -cy)), ((-cx, -cy), (-cx, cy))): line(a, b, 'F.CrtYd', 0.05)
    cut = min(1, width / 4)
    poly([(-X + cut, Y), (X, Y), (X, -Y), (-X, -Y), (-X, Y - cut)], 'F.Fab', 0.1, 'no')
    out.append(f'(fp_text user "${{REFERENCE}}" (at 0 0) (layer "F.Fab") (effects (font (size {n(min(1, width / 4))} {n(min(1, width / 4))}) (thickness {n(min(0.15, width / 26))}))))')
    for pad in pads:
        layers = '(layers "F.Cu" "F.Mask" "F.Paste")'
        if len(pad) == 2:                      # the anchor is a small square inside the copper: around the middle of the longest inner cut
            ax, ay = anchor(pad[1])
            out.append(f'(pad "{pad[0]}" smd custom (at {at(ax, ay)}) (size 0.1 0.1) {layers} (options (clearance outline) (anchor rect)) (primitives (gr_poly (pts '
                       + ' '.join(f'(xy {at(x - ax, y - ay)})' for x, y in pad[1]) + ') (width 0) (fill yes))))')
        else:
            shape = 'rect' if pad[0] in square else 'roundrect'
            out.append(f'(pad "{pad[0]}" smd {shape} (at {at(pad[1], pad[2])}) (size {n(pad[3])} {n(pad[4])}) {layers}' + (')' if shape == 'rect' else ' (roundrect_rratio 0.25))'))
    # The 3D shape: the body and the part of every pad that lies under it.
    shape = ['black', f'body 0 0 {n(width)} {n(height)} 0.02 {n(tall)}']
    for b in boxes:
        x0, y0, x1, y1 = max(b[0], -X - 0.01), max(b[1], -Y - 0.01), min(b[2], X + 0.01), min(b[3], Y + 0.01)
        shape.append(f'pin {at((x0 + x1) / 2, (y0 + y1) / 2)} {n(x1 - x0)} {n(y1 - y0)} 0 {n(min(0.15, tall / 3))}')
    shape.append(f'mark {at(-X + width * 0.16, Y - width * 0.16)} {n(width * 0.05)} {n(tall)}')
    return '\n'.join(out) + '\n)\n', '\n'.join(shape) + '\n'


def anchor(points):
    """A point well inside the area: the middle of the widest place on horizontal cuts."""
    best = (0, 0, 0)
    low, high = min(y for _, y in points), max(y for _, y in points)
    for i in range(1, 20):
        y = low + (high - low) * i / 20
        cuts = sorted(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in zip(points, points[1:] + points[:1]) if (a[1] > y) != (b[1] > y))
        for x0, x1 in zip(cuts[::2], cuts[1::2]):
            best = max(best, (round(x1 - x0, 6) - abs(i - 10) * 1e-3, (x0 + x1) / 2, y))
    return round(best[1], 4), round(best[2], 4)


def gull(count, width, length, tall, over, foot, lead, thick, pitch=0.5):
    """The 3D shape of a body with bent leads on two sides, from the middles of the limits of the drawing. over: across the leads, foot: the length that lies on the board."""
    n, half = lambda v: f'{v:.4g}', count // 2
    middle, low = tall / 2 + 0.03, 0.1
    out = ['black', f'mould {width} {length} {low} {n(middle)} {tall} 10 0.05 0.05 0', f'dimple {n(-width / 2 + 0.45)} {n(-length / 2 + 0.45)} 0.18 0.05']
    a, heel, t = width / 2 - 0.15, over / 2 - foot, thick
    rise = min(heel + 0.02, over / 2 - foot * 0.9)
    knee = (width / 2 + rise) / 2
    profile = [(a, middle + t / 2), (knee, middle + t / 2), (rise + t, t), (over / 2, t), (over / 2, 0), (rise, 0), (knee - t * 0.8, middle - t / 2), (a, middle - t / 2)]
    for i in range(half):
        y = (i - (half - 1) / 2) * pitch
        for s in (-1, 1): out.append(f'prism y {n(y - lead / 2)} {n(y + lead / 2)} ' + ' '.join(f'{n(s * u)} {n(z)}' for u, z in profile))
    return '\n'.join(out) + '\n'
