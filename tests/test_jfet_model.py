import math
import unittest

from src.jfet_model import ModelLimitError, id_shockley, transfer_curve


class IdShockleyTest(unittest.TestCase):
    def test_at_vgs_zero_returns_idss(self):
        self.assertAlmostEqual(id_shockley(8, -4, 0), 8.0, places=9)

    def test_at_pinch_off_returns_zero(self):
        self.assertAlmostEqual(id_shockley(8, -4, -4), 0.0, places=9)

    def test_below_pinch_off_is_cutoff(self):
        self.assertAlmostEqual(id_shockley(8, -4, -6), 0.0, places=9)

    def test_quarter_point_matches_hand_calculation(self):
        # 8*(1 - (-2)/(-4))**2 = 2 mA
        self.assertAlmostEqual(id_shockley(8, -4, -2), 2.0, places=9)

    def test_positive_vgs_raises(self):
        with self.assertRaises(ModelLimitError):
            id_shockley(8, -4, 1)

    def test_positive_vp_raises(self):
        with self.assertRaises(ModelLimitError):
            id_shockley(8, 4, -2)

    def test_zero_idss_raises(self):
        with self.assertRaises(ModelLimitError):
            id_shockley(0, -4, -2)

    def test_nan_idss_raises(self):
        with self.assertRaises(ModelLimitError):
            id_shockley(math.nan, -4, -2)


class TransferCurveTest(unittest.TestCase):
    def test_curve_spans_vp_to_zero(self):
        vgs, idi = transfer_curve(8, -4, 5)
        self.assertEqual(len(vgs), 5)
        self.assertEqual(len(idi), 5)
        self.assertAlmostEqual(vgs[0], -4.0, places=9)
        self.assertAlmostEqual(vgs[-1], 0.0, places=9)
        self.assertEqual([round(v, 9) for v in vgs], [-4.0, -3.0, -2.0, -1.0, 0.0])

    def test_curve_values_match_shockley(self):
        _, idi = transfer_curve(8, -4, 5)
        self.assertEqual([round(i, 9) for i in idi], [0.0, 0.5, 2.0, 4.5, 8.0])

    def test_curve_is_monotonic(self):
        _, idi = transfer_curve(8, -4, 101)
        self.assertEqual(idi, sorted(idi))

    def test_points_below_two_raises(self):
        with self.assertRaises(ModelLimitError):
            transfer_curve(8, -4, 1)


if __name__ == "__main__":
    unittest.main()
