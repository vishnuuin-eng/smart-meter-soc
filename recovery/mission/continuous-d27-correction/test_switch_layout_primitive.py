import unittest, math
from switch_layout_primitive import ron_budget, gate_area_um2, layout_cell_um2
class T(unittest.TestCase):
    def test_corrected_arithmetic(self):
        self.assertAlmostEqual(ron_budget(500e-9,2e-12),30147,delta=5)
        self.assertAlmostEqual(ron_budget(500e-9,0.25e-12),241176,delta=40)
        self.assertGreater(ron_budget(500e-9,2e-12)/30,1000)
    def test_area_sensitivity(self):
        self.assertAlmostEqual(gate_area_um2(2,5.3),2.555,places=3)
        self.assertGreater(gate_area_um2(140,373)/gate_area_um2(2,5.3),70)
        self.assertEqual(layout_cell_um2(2,5.3,4),gate_area_um2(2,5.3)*4)
    def test_abstain(self):
        for bad in [(0,2e-12),(500e-9,0),(500e-9,2e-12,1.5),(float('nan'),2e-12)]:
            with self.assertRaises(ValueError): ron_budget(*bad)
        with self.assertRaises(ValueError): layout_cell_um2(1,1,0.5)
if __name__=="__main__": unittest.main()
