'''Find duplicate files by size and content hash.'''

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

CHUNK_SIZE = 1024 * 256


@dataclass
class FileEntry:
    path: Path
    size: int


@dataclass
class DuplicateGroup:
    digest: str
    size: int
    paths: list[Path] = field(default_factory=list)

    @property
    def reclaimable(self) -> int:
        return self.size * (len(self.paths) - 1)


def iter_files(root, min_bytes):
    root = Path(root)
    if not root.is_dir():
        return
    for path in sorted(root.rglob('*')):
        try:
            if path.is_symlink() or not path.is_file():
                continue
            size = path.stat().st_size
        except OSError:
            continue
        if size >= min_bytes:
            yield FileEntry(path=path, size=size)


def group_by_size(entries):
    buckets = {}
    for entry in entries:
        buckets.setdefault(entry.size, []).append(entry)
    return {size: items for size, items in buckets.items() if len(items) > 1}


def hash_file(path, chunk_size=CHUNK_SIZE):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def group_by_hash(size_groups):
    buckets = {}
    for size, entries in size_groups.items():
        for entry in entries:
            try:
                digest = hash_file(entry.path)
            except OSError:
                continue
            buckets.setdefault((size, digest), []).append(entry.path)
    groups = []
    for (size, digest), paths in buckets.items():
        if len(paths) > 1:
            groups.append(DuplicateGroup(digest=digest, size=size, paths=sorted(paths)))
    groups.sort(key=lambda group: (-group.reclaimable, str(group.paths[0])))
    return groups


def find_duplicates(root, min_bytes=1):
    entries = list(iter_files(root, min_bytes))
    return group_by_hash(group_by_size(entries))


def human_bytes(count):
    units = ['B', 'KiB', 'MiB', 'GiB', 'TiB']
    value = float(count)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == 'B':
                return '{} B'.format(int(value))
            return '{:.1f} {}'.format(value, unit)
        value /= 1024
    return '{} B'.format(int(count))


def build_report(groups):
    total = sum(group.reclaimable for group in groups)
    return {
        'groups': [
            {
                'sha256': group.digest,
                'size': group.size,
                'reclaimable': group.reclaimable,
                'paths': [str(path) for path in group.paths],
            }
            for group in groups
        ],
        'group_count': len(groups),
        'reclaimable_bytes': total,
        'reclaimable_human': human_bytes(total),
    }


def render_text(report):
    lines = []
    for group in report['groups']:
        lines.append('{} bytes x {} copies ({})'.format(
            group['size'], len(group['paths']), group['sha256'][:12]
        ))
        for path in group['paths']:
            lines.append('  ' + path)
    lines.append('')
    lines.append('groups: {}'.format(report['group_count']))
    lines.append('reclaimable: {} ({} bytes)'.format(
        report['reclaimable_human'], report['reclaimable_bytes']
    ))
    return '\n'.join(lines)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog='dedupe',
        description='Group duplicate files and report reclaimable space.',
    )
    parser.add_argument('root', type=Path, help='directory to scan')
    parser.add_argument(
        '--min-bytes',
        type=int,
        default=1,
        help='ignore files smaller than this (default: 1)',
    )
    parser.add_argument('--json', action='store_true', help='emit JSON instead of text')
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    root = args.root.expanduser()
    if not root.is_dir():
        print('not a directory: {}'.format(root), file=sys.stderr)
        return 2
    if args.min_bytes < 0:
        print('--min-bytes must be zero or greater', file=sys.stderr)
        return 2
    report = build_report(find_duplicates(root, args.min_bytes))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
