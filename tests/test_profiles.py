import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import build, ROOT


class ProfileTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copytree(ROOT / 'web', self.root / 'web')
        for file in ['tool.json', 'README.md']:
            shutil.copy(ROOT / file, self.root)
        self.dist = self.root / 'dist'
        self.collection = self.dist / 'federal-riding-profiles'

    def test_selected_routes_and_benchmarks(self):
        expected = {
            'abbotsford-south-langley': ('59001', 'Sukhman Gill', '5,147', '66.7%', '2.4 percentage points below', '116,385', '$81,000'),
            'langley-township-fraser-heights': ('59017', 'Tako Van Popta', '5,540', '70.6%', '1.4 percentage points above', '117,005', '$111,000'),
            'halifax': ('12006', 'Shannon Miedema', '22,947', '72.6%', '0.2 percentage points above', '98,880', '$69,500'),
            'dartmouth-cole-harbour': ('12005', 'Darren Fisher', '26,810', '71.5%', '0.9 percentage points below', '105,020', '$79,000'),
        }
        build(self.root)
        self.assertEqual({p.parent.name for p in self.collection.glob('*/index.html')}, set(expected))
        home = (self.dist / 'index.html').read_text()
        directory = (self.collection / 'index.html').read_text()
        for slug, facts in expected.items():
            with self.subTest(slug=slug):
                page = (self.collection / slug / 'index.html').read_text()
                code = facts[0]
                self.assertIn(f'href="./federal-riding-profiles/{slug}/"', home)
                self.assertIn(f'href="./{slug}/"', directory)
                self.assertIn(f'rel="canonical" href="https://coolcode.ca/civiclookup/federal-riding-profiles/{slug}/"', page)
                for value in [*facts, '2023 Representation Order', '2021 Census', '2020 · CAD', 'April 28, 2025',
                              f'#riding={code}', f'd={code}&amp;lang=e', f'DGUIDlist=2023A0004{code}']:
                    self.assertIn(value, page)
                self.assertEqual(page.count('<h1>'), 1)
                self.assertEqual(page.count('class="elected"'), 1)
                self.assertEqual(page.count('class="track"'), 5 if code == '12006' else 6)
                self.assertEqual(page.count('/assets/tool-finder.js'), 1)

    def test_reject_reversed_order_and_mismatched_census(self):
        def rename(data):
            riding = next(row for row in data['rows'] if row[2] == '59001')
            riding[0] = 'Langley'

        for filename, change in [
            ('data/election-2025.json', lambda data: data['districts']['12006']['candidates'].reverse()),
            ('federal-riding-profiles/records.json', rename),
        ]:
            path = self.root / 'web' / filename
            content = path.read_text()
            data = json.loads(content)
            change(data)
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                build(self.root)
            path.write_text(content)
