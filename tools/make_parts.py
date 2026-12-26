#!/usr/bin/env python3
"""Puts the parts of a pack into parts.json, so that ctrlEDA finds them before the pack is installed.

  tools/make_parts.py parts.json <id> <folder or .ctrllib files...>

One part is one list: name, footprint, what it is searched by. An entry of the same id is replaced.
"""
import json
import os
import sys


def rows(paths):
    found = {}
    for path in paths:
        with open(path, encoding='utf-8') as file:
            library = json.load(file)
        symbols = library.get('symbols', [])
        drawn = {symbol.get('footprint', '') for symbol in symbols}
        parts = [(symbol, symbol.get('footprint', '')) for symbol in symbols]
        # A footprint no symbol of its library uses is a part of its own.
        parts += [(footprint, '') for footprint in library.get('footprints', []) if footprint['name'] not in drawn]
        for part, footprint in parts:
            fields = part.get('fields', {})
            words = []
            for word in (part.get('value', ''), fields.get('mpn', ''), fields.get('manufacturer', ''), fields.get('description', '')):
                word = ' '.join(str(word).split())
                if word and word != part['name'] and word not in words:
                    words.append(word)
            found.setdefault(part['name'], [part['name'], footprint, ', '.join(words)[:160]])
    return [found[name] for name in sorted(found)]


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    target, pack, given = sys.argv[1], sys.argv[2], sys.argv[3:]
    paths = []
    for path in given:
        paths += sorted(os.path.join(path, name) for name in os.listdir(path) if name.endswith('.ctrllib')) if os.path.isdir(path) else [path]
    data = {'format': 1, 'packs': {}}
    if os.path.exists(target):
        with open(target, encoding='utf-8') as file:
            data = json.load(file)
    data['packs'][pack] = rows(paths)
    # One part on a line: a change of one part is a change of one line.
    with open(target, 'w', encoding='utf-8') as file:
        file.write('{"format": 1, "packs": {')
        for i, name in enumerate(sorted(data['packs'])):
            lines = ',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in data['packs'][name])
            file.write((',' if i else '') + '\n' + json.dumps(name) + ': [\n' + lines + '\n]')
        file.write('\n}}\n')
    print(f'{pack}: {len(data["packs"][pack])} parts')
    return 0


if __name__ == '__main__':
    sys.exit(main())
