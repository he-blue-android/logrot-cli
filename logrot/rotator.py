"""size based rotation: gzip a closed file, truncate it, prune old archives."""

import gzip
import shutil
from datetime import datetime, timezone
from pathlib import Path

STAMP_FORMAT = '%Y%m%dT%H%M%SZ'


def timestamp(now=None):
    moment = now or datetime.now(timezone.utc)
    return moment.strftime(STAMP_FORMAT)


def archive_name(source, stamp, index):
    return source.with_name(f'{source.name}.{stamp}.{index:03d}.gz')


def next_archive(source, stamp):
    index = 0
    while archive_name(source, stamp, index).exists():
        index += 1
    return archive_name(source, stamp, index)


def gzip_copy(source, target):
    with source.open('rb') as raw, gzip.open(target, 'wb') as packed:
        shutil.copyfileobj(raw, packed)
    return target.stat().st_size


def archives_for(source):
    source = Path(source)
    return sorted(source.parent.glob(f'{source.name}.*.gz'))


def prune(source, keep):
    if keep < 1:
        raise ValueError('keep must be at least 1')
    removed = []
    for path in archives_for(source)[:-keep]:
        path.unlink()
        removed.append(str(path))
    return removed


def rotate_file(source, max_bytes, keep, store, now=None):
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    size = source.stat().st_size
    if size < max_bytes:
        return None
    stamp = timestamp(now)
    target = next_archive(source, stamp)
    packed_bytes = gzip_copy(source, target)
    source.write_bytes(b'')
    store.record(source, target, size, stamp)
    return {
        'archive': str(target),
        'bytes': size,
        'packed_bytes': packed_bytes,
        'pruned': prune(source, keep),
    }
