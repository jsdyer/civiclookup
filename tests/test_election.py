import json
from pathlib import Path
import unittest
from scripts.refresh_election import split_candidate

ROOT=Path(__file__).resolve().parents[1]/'web'


class ElectionTests(unittest.TestCase):
    def test_party(self):
        self.assertEqual(split_candidate('Yasir Naqvi ** Liberal/Libéral'), ('Yasir Naqvi','Liberal'))
        with self.assertRaises(ValueError):
            split_candidate('Unknown party')

    def test_all_districts(self):
        data=json.loads((ROOT/'data/election-2025.json').read_text())
        census=json.loads((ROOT/'federal-riding-profiles/records.json').read_text())
        records=data['districts']
        self.assertEqual(set(records),{row[2] for row in census['rows']})
        self.assertEqual(len(records),343)
        self.assertEqual(sum(len(d['candidates']) for d in records.values()),1959)
        for d in records.values():
            counts=[row[2] for row in d['candidates']]
            self.assertEqual(counts,sorted(counts,reverse=True))
            self.assertEqual(sum(counts),d['valid'])
            self.assertAlmostEqual(100*(d['valid']+d['rejected'])/d['electors'],d['turnout'],delta=.051)
        self.assertEqual(records['35079']['candidates'][0],['Yasir Naqvi','Liberal',51026])
