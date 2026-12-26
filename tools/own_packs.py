#!/usr/bin/env python3
"""Writes the packs that lie in the folder packs/ of this repository into index.json, and their parts into parts.json.

  tools/own_packs.py <version> <address of the folder packs/>

What a pack is called stands in packs.json: id, title, description, licence. Run it after every change of a file in packs/.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    version, address = sys.argv[1], sys.argv[2].rstrip('/')
    with open(os.path.join(ROOT, 'packs.json'), encoding='utf-8') as file:
        own = json.load(file)
    index = os.path.join(ROOT, 'index.json')
    for pack in own:
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'make_index.py'), index, pack['id'], pack['title'], version,
                        pack['license'], pack['description'], address + '/' + pack['id'], os.path.join(ROOT, 'packs', pack['id'])], check=True)
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'make_parts.py'), os.path.join(ROOT, 'parts.json'), pack['id'], os.path.join(ROOT, 'packs', pack['id'])], check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
