import json
import threading
import unittest
import urllib.error
import urllib.request

from src.web import create_server


class WebServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_port
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_root_serves_html_page(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/") as resp:
            self.assertEqual(resp.status, 200)
            body = resp.read().decode("utf-8")
            self.assertIn("JFET Analyzer", body)
            self.assertIn("transferSvg", body)

    def test_api_analyze_default_j4(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/analyze") as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertAlmostEqual(data["qpoint"]["idq_ma"], 2.0, places=6)
            self.assertAlmostEqual(data["qpoint"]["vgsq_v"], -2.0, places=6)
            self.assertAlmostEqual(data["qpoint"]["vdsq_v"], 9.0, places=6)
            self.assertEqual(data["qpoint"]["status"], "SATURATION")

    def test_api_analyze_low_vdd_j5_model_limit(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/analyze?vdd=6") as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(data["qpoint"]["status"], "MODEL_LIMIT")
            self.assertIn("WARNING", data["qpoint"]["message"])

    def test_api_plot_png_returns_png(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/plot.png") as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("Content-Type"), "image/png")
            body = resp.read()
            self.assertTrue(body.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_api_analyze_rejects_positive_vp_j6(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/analyze?vp=4")
        try:
            self.assertEqual(ctx.exception.code, 400)
            payload = json.loads(ctx.exception.read().decode("utf-8"))
            self.assertEqual(payload["status"], "INVALID_INPUT")
        finally:
            ctx.exception.close()


if __name__ == "__main__":
    unittest.main()
