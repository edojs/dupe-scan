import tempfile
import unittest
from pathlib import Path

import dedupe


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


class TempTreeTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)


class IterFilesTest(TempTreeTest):
    def test_skips_small_files(self):
        write(self.root / 'small.txt', b'x')
        write(self.root / 'big.txt', b'x' * 32)
        entries = list(dedupe.iter_files(self.root, min_bytes=16))
        self.assertEqual([entry.path.name for entry in entries], ['big.txt'])

    def test_missing_root_yields_nothing(self):
        self.assertEqual(list(dedupe.iter_files(self.root / 'nope', 1)), [])


class GroupBySizeTest(TempTreeTest):
    def test_only_sizes_with_more_than_one_file(self):
        write(self.root / 'a.txt', b'abcd')
        write(self.root / 'b.txt', b'wxyz')
        write(self.root / 'c.txt', b'q')
        entries = list(dedupe.iter_files(self.root, 1))
        buckets = dedupe.group_by_size(entries)
        self.assertEqual(sorted(buckets), [4])
        self.assertEqual(len(buckets[4]), 2)


class FindDuplicatesTest(TempTreeTest):
    def test_groups_identical_content_only(self):
        write(self.root / 'one/profile.sh', b'export PATH=/bin\n')
        write(self.root / 'two/profile.sh', b'export PATH=/bin\n')
        write(self.root / 'three/profile.sh', b'export PATH=/usr/bin\n')
        groups = dedupe.find_duplicates(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0].paths), 2)
        self.assertEqual(groups[0].reclaimable, len(b'export PATH=/bin\n'))

    def test_min_bytes_filters_groups(self):
        write(self.root / 'a.txt', b'tiny')
        write(self.root / 'b.txt', b'tiny')
        self.assertEqual(dedupe.find_duplicates(self.root, min_bytes=16), [])


class ReportTest(TempTreeTest):
    def test_human_bytes(self):
        self.assertEqual(dedupe.human_bytes(0), '0 B')
        self.assertEqual(dedupe.human_bytes(2048), '2.0 KiB')

    def test_build_report_counts_reclaimable(self):
        write(self.root / 'a.bin', b'z' * 100)
        write(self.root / 'b.bin', b'z' * 100)
        write(self.root / 'c.bin', b'z' * 100)
        report = dedupe.build_report(dedupe.find_duplicates(self.root))
        self.assertEqual(report['group_count'], 1)
        self.assertEqual(report['reclaimable_bytes'], 200)


class MainTest(TempTreeTest):
    def test_missing_directory_returns_two(self):
        self.assertEqual(dedupe.main([str(self.root / 'missing')]), 2)

    def test_negative_min_bytes_returns_two(self):
        self.assertEqual(dedupe.main([str(self.root), '--min-bytes', '-1']), 2)
