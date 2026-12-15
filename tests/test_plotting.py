import os
import tempfile
import unittest

import matplotlib

matplotlib.use("Agg")

from src.plotting import plot_curve, render_plot_png_bytes
from src.self_bias import solve_q_point


class PlotCurveTest(unittest.TestCase):
    def test_creates_png_and_parent_directory(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "nested", "transfer.png")
            path = plot_curve([-4, -2, 0], [0, 2, 8], q, out, 8, -4, rs_kohm=1)
            self.assertEqual(path, out)
            self.assertTrue(os.path.isfile(out))
            self.assertGreater(os.path.getsize(out), 1000)

    def test_render_plot_png_bytes_returns_valid_png(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        png = render_plot_png_bytes([-4, -2, 0], [0, 2, 8], q, 8, -4, rs_kohm=1)
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertGreater(len(png), 1000)


if __name__ == "__main__":
    unittest.main()
