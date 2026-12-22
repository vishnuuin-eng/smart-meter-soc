import json, pathlib, unittest
D = pathlib.Path(__file__).parent
class T(unittest.TestCase):
    def test_caps(self):
        r = json.loads((D/'requests.json').read_text())
        self.assertEqual(sum(x.get('cap_decks',0) for x in r['requests']), 41)
        self.assertEqual(r['phase_b147'], 'HOLD')
        self.assertEqual(r['execution_in_pack'], 0)
    def test_files(self):
        for f in ['REPORT.md','AUTH_OP1.md','AUTH_SCREEN14.md','AUTH_CHV26.md','AUTH_HOSTBUILD.md']:
            t = (D/f).read_text()
            self.assertIn('HOLD', t); self.assertGreater(len(t), 500)
if __name__ == '__main__': unittest.main()
