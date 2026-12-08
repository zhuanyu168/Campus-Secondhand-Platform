import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from handoff_snapshot import decode, encode, load_snapshot, verify_assets
from migration_common import ROOT


class HandoffSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT/'data/handoff/demo_snapshot.json'
        self.snapshot = json.loads(self.path.read_text(encoding='utf-8'))

    def invalid_snapshot(self, change):
        change(self.snapshot)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'bad.json'
            path.write_text(json.dumps(self.snapshot),encoding='utf-8')
            with self.assertRaises(ValueError):
                load_snapshot(path)

    def test_complete_verified_demo_and_assets(self):
        snapshot, rows = load_snapshot(self.path)
        verify_assets(snapshot,self.path)
        self.assertEqual(sum(map(len,rows.values())),35)
        self.assertEqual(len(snapshot['uploads']),1)

    def test_exact_values_roundtrip(self):
        values = [None,0,4294967295,Decimal('0.10'),Decimal('99999999.99'),
            dt.datetime(2020,1,2,3,4,5),"中文，换行\n单引号 ' 与百分号 95%"]
        self.assertEqual([decode(encode(value)) for value in values],values)

    def test_changed_field_is_rejected(self):
        self.invalid_snapshot(lambda s: s['tables']['goods']['rows'][0].__setitem__(3,'changed'))

    def test_missing_row_is_rejected(self):
        self.invalid_snapshot(lambda s: s['tables']['goods']['rows'].pop())

    def test_duplicate_primary_key_is_rejected(self):
        self.invalid_snapshot(lambda s: s['tables']['user']['rows'][1].__setitem__(0,s['tables']['user']['rows'][0][0]))

    def test_extra_table_is_rejected(self):
        self.invalid_snapshot(lambda s: s['tables'].__setitem__('unexpected',{}))

    def test_short_row_is_rejected(self):
        self.invalid_snapshot(lambda s: s['tables']['category']['rows'][0].pop())

    def test_invalid_next_sequence_value_is_rejected(self):
        self.invalid_snapshot(lambda s: s['tables']['goods'].__setitem__('next_id',1))

    def test_upload_traversal_is_rejected(self):
        self.snapshot['uploads'][0]['path'] = '../outside.png'
        with self.assertRaises(ValueError):
            verify_assets(self.snapshot,self.path)

    def test_unknown_encoded_type_is_rejected(self):
        with self.assertRaises(ValueError):
            decode({'sql':'DROP TABLE user'})


if __name__ == '__main__':
    unittest.main()
