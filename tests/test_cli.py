import contextlib
import io
import os
import tempfile
import unittest

from src.cli import main


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 2
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_defaults_run_and_write_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "curve.png")
            code, stdout, _ = run(["--out", out])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.isfile(out))
            self.assertIn("IDQ", stdout)

    def test_positive_vp_is_rejected(self):
        code, _, err = run(["--vp", "4"])
        self.assertEqual(code, 2)
        self.assertIn("VP", err)

    def test_zero_vp_is_rejected(self):
        code, _, err = run(["--vp", "0"])
        self.assertEqual(code, 2)
        self.assertIn("VP", err)

    def test_zero_rs_is_rejected(self):
        code, _, err = run(["--rs", "0"])
        self.assertEqual(code, 2)
        self.assertIn("RS", err)

    def test_nan_idss_is_rejected(self):
        code, _, err = run(["--idss", "nan"])
        self.assertEqual(code, 2)
        self.assertIn("IDSS", err)

    def test_one_point_is_rejected(self):
        code, _, _ = run(["--points", "1"])
        self.assertEqual(code, 2)

    def test_report_contains_units_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, stdout, _ = run(["--out", os.path.join(tmp, "c.png")])
            self.assertEqual(code, 0)
            self.assertIn("mA", stdout)
            self.assertIn("V", stdout)
            self.assertIn("SATURATION", stdout)

    def test_low_supply_reports_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, stdout, _ = run(["--vdd", "6", "--out", os.path.join(tmp, "c.png")])
            self.assertEqual(code, 0)
            self.assertIn("MODEL_LIMIT", stdout)
            self.assertIn("WARNING", stdout)


if __name__ == "__main__":
    unittest.main()
