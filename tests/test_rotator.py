import csv
import tempfile
import unittest
from pathlib import Path

from logrot.cli import main
from logrot.rotator import archives_for, prune, rotate_file
from logrot.store import RotationStore


class RotationTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.db = self.dir / 'history.sqlite3'
        self.store = RotationStore(self.db)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def make_log(self, size=4096, name='access.log'):
        path = self.dir / name
        path.write_bytes(b'x' * size)
        return path


class RotateFileTest(RotationTestCase):
    def test_small_file_is_ignored(self):
        path = self.make_log(size=64)
        self.assertIsNone(rotate_file(path, 1024, 3, self.store))
        self.assertEqual(path.read_bytes(), b'x' * 64)

    def test_large_file_is_gzipped_and_truncated(self):
        path = self.make_log(size=4096)
        result = rotate_file(path, 1024, 3, self.store)
        self.assertEqual(result['bytes'], 4096)
        self.assertEqual(path.read_bytes(), b'')
        self.assertTrue(Path(result['archive']).is_file())

    def test_retention_keeps_newest_archives(self):
        path = self.make_log(size=4096)
        for _ in range(4):
            rotate_file(path, 1024, 2, self.store)
            path.write_bytes(b'y' * 4096)
        self.assertEqual(len(archives_for(path)), 2)

    def test_prune_rejects_zero_keep(self):
        path = self.make_log(size=16)
        with self.assertRaises(ValueError):
            prune(path, 0)

    def test_history_rows_are_recorded(self):
        path = self.make_log(size=2048)
        rotate_file(path, 1024, 3, self.store)
        rows = self.store.recent(5)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][2], 2048)
        self.assertEqual(self.store.count(), 1)


class CliTest(RotationTestCase):
    def test_dry_run_leaves_files_alone(self):
        path = self.make_log(size=4096)
        code = main([
            '--dir', str(self.dir),
            '--max-bytes', '1024',
            '--db', str(self.db),
            '--dry-run',
        ])
        self.assertEqual(code, 0)
        self.assertEqual(path.stat().st_size, 4096)
        self.assertEqual(self.store.count(), 0)

    def test_report_writes_csv(self):
        path = self.make_log(size=4096)
        rotate_file(path, 1024, 3, self.store)
        destination = self.dir / 'rotations.csv'
        code = main([
            '--dir', str(self.dir),
            '--db', str(self.db),
            '--report', str(destination),
        ])
        self.assertEqual(code, 0)
        with destination.open(newline='', encoding='utf-8') as handle:
            rows = list(csv.reader(handle))
        self.assertEqual(rows[0], ['source', 'archive', 'bytes', 'rotated_at'])
        self.assertEqual(len(rows), 2)


class GuardTest(RotationTestCase):
    def test_zero_keep_exits_two(self):
        code = main(['--dir', str(self.dir), '--db', str(self.db), '--keep', '0'])
        self.assertEqual(code, 2)

    def test_zero_max_bytes_exits_two(self):
        code = main(['--dir', str(self.dir), '--db', str(self.db), '--max-bytes', '0'])
        self.assertEqual(code, 2)
