"""Move freshly unpacked evidence over a restored build, replacing older copies.

Windows tar can refuse to overwrite an unrelated file because it compares only a
16-bit archive ID. Unpacking into an empty folder and moving afterwards avoids it.
"""
import argparse
import json
import os
from pathlib import Path


def extended(path):
    """Allow evidence paths longer than the classic Windows limit."""
    path = os.path.abspath(path)
    return '\\\\?\\' + path if os.name == 'nt' and not path.startswith('\\\\') else path


def overlay(source, target):
    source, target = extended(source), extended(target)
    if not os.path.isdir(source) or not os.path.isdir(target):
        raise ValueError('Both the unpacked evidence and the build folder must exist.')
    moved = 0
    for folder, folders, files in os.walk(source, topdown=False):
        destination = os.path.join(target, os.path.relpath(folder, source)) if folder != source else target
        if any(os.path.islink(os.path.join(folder, name)) for name in folders + files):
            raise ValueError('Unpacked evidence contains a link: ' + folder)
        os.makedirs(destination, exist_ok=True)
        for name in files:
            os.replace(os.path.join(folder, name), os.path.join(destination, name))
            moved += 1
        os.rmdir(folder)
    if not moved:
        raise ValueError('The unpacked evidence is empty.')
    return moved


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--target', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps({'status': 'passed', 'files': overlay(args.source, args.target)}))
