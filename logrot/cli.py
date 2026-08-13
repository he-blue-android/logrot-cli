"""command line entry point for logrot."""

import argparse
import csv
import sys
from pathlib import Path

from .rotator import rotate_file
from .store import RotationStore

DEFAULT_DB = '.logrot.sqlite3'
DEFAULT_MAX_BYTES = 10 * 1024 * 1024


def build_parser():
    parser = argparse.ArgumentParser(
        prog='logrot',
        description='rotate nginx access logs by size and keep a sqlite history',
    )
    parser.add_argument('--dir', default='/var/log/nginx', help='directory holding the logs')
    parser.add_argument('--glob', default='*.log', help='pattern used to find logs')
    parser.add_argument('--max-bytes', type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument('--keep', type=int, default=7, help='archives to keep per log')
    parser.add_argument('--db', default=DEFAULT_DB, help='sqlite file for the history')
    parser.add_argument('--dry-run', action='store_true', help='print candidates and exit')
    parser.add_argument('--report', metavar='CSV', help='dump recent history as csv and exit')
    return parser


def write_report(store, destination, limit=50):
    rows = store.recent(limit)
    with open(destination, 'w', newline='', encoding='utf-8') as handle:
        writer = csv.writer(handle)
        writer.writerow(['source', 'archive', 'bytes', 'rotated_at'])
        writer.writerows(rows)
    return len(rows)


def rotate_dir(args, store):
    rotated = 0
    for source in sorted(Path(args.dir).glob(args.glob)):
        if args.dry_run:
            size = source.stat().st_size
            if size >= args.max_bytes:
                print(f'would rotate {source} ({size} bytes)')
                rotated += 1
            continue
        result = rotate_file(source, args.max_bytes, args.keep, store)
        if result is None:
            continue
        rotated += 1
        print(f"{result['archive']} {result['bytes']} -> {result['packed_bytes']}")
    return rotated


def run(args):
    if args.keep < 1:
        print('logrot: --keep must be at least 1', file=sys.stderr)
        return 2
    if args.max_bytes < 1:
        print('logrot: --max-bytes must be positive', file=sys.stderr)
        return 2
    store = RotationStore(args.db)
    try:
        if args.report:
            count = write_report(store, args.report)
            print(f'wrote {count} rows to {args.report}')
            return 0
        base = Path(args.dir)
        if not base.is_dir():
            print(f'logrot: no such directory: {base}', file=sys.stderr)
            return 2
        rotate_dir(args, store)
        return 0
    finally:
        store.close()


def main(argv=None):
    return run(build_parser().parse_args(argv))


if __name__ == '__main__':
    sys.exit(main())
