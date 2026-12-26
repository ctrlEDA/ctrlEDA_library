"""Reading, writing and dividing library files of ctrlEDA (.ctrllib and the .ctrlmodels beside it)."""
import json
import os
import struct


def read_models(path):
    """(magic, {name: the packed model}) of a .ctrlmodels file; the models stay packed."""
    if not os.path.exists(path):
        return None, {}
    with open(path, 'rb') as file:
        data = file.read()
    count, = struct.unpack_from('<I', data, 8)
    at, models = 12, {}
    for _ in range(count):
        length, = struct.unpack_from('<H', data, at)
        name = data[at + 2:at + 2 + length].decode()
        offset, size = struct.unpack_from('<QI', data, at + 2 + length)
        models[name] = data[offset:offset + size]
        at += 14 + length
    return data[:8], models


def write_models(path, magic, models):
    at = 12 + sum(14 + len(name.encode()) for name in models)
    with open(path, 'wb') as file:
        file.write(magic + struct.pack('<I', len(models)))
        for name in sorted(models):
            file.write(struct.pack('<H', len(name.encode())) + name.encode() + struct.pack('<QI', at, len(models[name])))
            at += len(models[name])
        for name in sorted(models):
            file.write(models[name])


def write_library(lib, path):
    """In the program's own layout: one line for each footprint and each symbol."""
    item = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8') as out:
        out.write('{\n "format": "ctrlboard-library",\n "version": 1,\n "units": "nm",\n "footprints": [\n')
        out.write(',\n'.join('  ' + item(f) for f in lib['footprints']))
        out.write('\n ],\n "symbols": [\n')
        out.write(',\n'.join('  ' + item(s) for s in lib['symbols']))
        out.write('\n ]\n}\n')


def divide(source, folder, library_of_symbol, library_of_footprint):
    """Writes the library file `source` as several libraries into `folder`; the two functions name the library of a part.
    library_of_footprint(footprint, libraries of the symbols that use it)."""
    with open(source, encoding='utf-8') as file:
        lib = json.load(file)
    magic, models = read_models(source[:-len('.ctrllib')] + '.ctrlmodels')
    parts, users = {}, {}
    for symbol in lib['symbols']:
        name = library_of_symbol(symbol)
        parts.setdefault(name, {'footprints': [], 'symbols': []})['symbols'].append(symbol)
        users.setdefault(symbol.get('footprint', ''), []).append(name)
    for footprint in lib['footprints']:
        name = library_of_footprint(footprint, users.get(footprint['name'], []))
        parts.setdefault(name, {'footprints': [], 'symbols': []})['footprints'].append(footprint)
    os.makedirs(folder, exist_ok=True)
    for name, part in parts.items():
        for thing in part['footprints'] + part['symbols']:
            fields = thing.setdefault('fields', {})
            if fields.get('source', 'ctrlLIBRARY').startswith('ctrlLIBRARY'):
                fields['source'] = 'ctrlLIBRARY, ' + name
        write_library(part, os.path.join(folder, name + '.ctrllib'))
        wanted = {f['model']: models[f['model']] for f in part['footprints'] if f.get('model') in models}
        if wanted:
            write_models(os.path.join(folder, name + '.ctrlmodels'), magic, wanted)
    return sorted(parts)
