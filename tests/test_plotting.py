import os
import tempfile
import unittest

import matplotlib

matplotlib.use("Agg")

from src.plotting import plot_curve
from src.self_bias import solve_q_point


class PlotCurveTest(unittest.TestCase):
    def test_creates_png_and_parent_directory(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "nested", "transfer.png")
            path = plot_curve([-4, -2, 0], [0, 2, 8], q, out, 8, -4)
            self.assertEqual(path, out)
            self.assertTrue(os.path.isfile(out))
            self.assertGreater(os.path.getsize(out), 1000)


if __name__ == "__main__":
    unittest.main()
