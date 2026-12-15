import math
import unittest

from src.self_bias import MODEL_LIMIT, SATURATION, solve_q_point


class SolveQPointTest(unittest.TestCase):
    def test_reference_point_j4(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        self.assertAlmostEqual(q.idq_ma, 2.0, places=6)
        self.assertAlmostEqual(q.vgsq_v, -2.0, places=6)
        self.assertAlmostEqual(q.vdsq_v, 9.0, places=6)
        self.assertEqual(q.status, SATURATION)

    def test_low_supply_flags_model_limit_j5(self):
        q = solve_q_point(vdd_v=6, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        self.assertAlmostEqual(q.vdsq_v, 0.0, places=6)
        self.assertEqual(q.status, MODEL_LIMIT)
        self.assertIn("WARNING", q.message)

    def test_bias_equation_holds(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        self.assertAlmostEqual(q.vgsq_v, -q.idq_ma * 1, places=6)

    def test_root_stays_inside_physical_range(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        self.assertLessEqual(-4, q.vgsq_v)
        self.assertLessEqual(q.vgsq_v, 0)

    def test_vds_equals_vdd_minus_drops(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=2, idss_ma=10, vp_v=-3)
        self.assertAlmostEqual(q.vdsq_v, 15 - q.idq_ma * (2 + 2), places=6)

    def test_zero_rs_raises(self):
        with self.assertRaises(ValueError):
            solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=0, idss_ma=8, vp_v=-4)

    def test_zero_vdd_raises(self):
        with self.assertRaises(ValueError):
            solve_q_point(vdd_v=0, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)

    def test_nan_vdd_raises(self):
        with self.assertRaises(ValueError):
            solve_q_point(vdd_v=math.nan, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)


if __name__ == "__main__":
    unittest.main()
