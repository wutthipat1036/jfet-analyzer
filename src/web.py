"""Lightweight Python stdlib web server for the JFET Analyzer web page."""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from src.jfet_model import ModelLimitError, id_shockley, transfer_curve
from src.plotting import render_plot_png_bytes
from src.self_bias import solve_q_point

WEB_INDEX_PATH = Path(__file__).resolve().parent.parent / "web" / "index.html"


def analyze_payload(
    idss_ma: float = 8.0,
    vp_v: float = -4.0,
    vdd_v: float = 15.0,
    rd_kohm: float = 2.0,
    rs_kohm: float = 1.0,
    points: int = 101,
    vgs_test_v: float = -2.0,
) -> dict:
    """Run transfer curve and self-bias analysis and return JSON-serializable dict."""
    vgs_v, id_ma = transfer_curve(idss_ma, vp_v, points)
    qpoint = solve_q_point(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)

    try:
        test_id_ma: float | None = id_shockley(idss_ma, vp_v, vgs_test_v)
        test_status = "CUTOFF" if vgs_test_v <= vp_v else "ACTIVE"
        test_message = ""
    except ModelLimitError as exc:
        test_id_ma = None
        test_status = "MODEL_LIMIT"
        test_message = str(exc)

    return {
        "qpoint": {
            "idq_ma": qpoint.idq_ma,
            "vgsq_v": qpoint.vgsq_v,
            "vdsq_v": qpoint.vdsq_v,
            "status": qpoint.status,
            "message": qpoint.message,
        },
        "transfer_test": {
            "vgs_v": vgs_test_v,
            "id_ma": test_id_ma,
            "status": test_status,
            "message": test_message,
        },
        "curve": {
            "vgs_v": vgs_v,
            "id_ma": id_ma,
        },
    }


def _parse_float(query: dict[str, list[str]], key: str, default: float) -> float:
    raw = query.get(key, [str(default)])[0]
    return float(raw)


def _parse_int(query: dict[str, list[str]], key: str, default: int) -> int:
    raw = query.get(key, [str(default)])[0]
    return int(raw)


class JfetWebHandler(BaseHTTPRequestHandler):
    """Serve web/index.html and /api/analyze JSON endpoint."""

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            if not WEB_INDEX_PATH.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "web/index.html not found")
                return
            html = WEB_INDEX_PATH.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path == "/api/analyze":
            query = parse_qs(parsed.query)
            try:
                result = analyze_payload(
                    idss_ma=_parse_float(query, "idss", 8.0),
                    vp_v=_parse_float(query, "vp", -4.0),
                    vdd_v=_parse_float(query, "vdd", 15.0),
                    rd_kohm=_parse_float(query, "rd", 2.0),
                    rs_kohm=_parse_float(query, "rs", 1.0),
                    points=_parse_int(query, "points", 101),
                    vgs_test_v=_parse_float(query, "vgs", -2.0),
                )
            except (ModelLimitError, ValueError) as exc:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"status": "INVALID_INPUT", "error": str(exc)},
                )
                return
            self._send_json(HTTPStatus.OK, result)
            return

        if parsed.path == "/api/plot.png":
            query = parse_qs(parsed.query)
            try:
                idss_ma = _parse_float(query, "idss", 8.0)
                vp_v = _parse_float(query, "vp", -4.0)
                vdd_v = _parse_float(query, "vdd", 15.0)
                rd_kohm = _parse_float(query, "rd", 2.0)
                rs_kohm = _parse_float(query, "rs", 1.0)
                points = _parse_int(query, "points", 101)
                vgs_v, id_ma = transfer_curve(idss_ma, vp_v, points)
                qpoint = solve_q_point(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
                png_bytes = render_plot_png_bytes(
                    vgs_v,
                    id_ma,
                    qpoint,
                    idss_ma,
                    vp_v,
                    rs_kohm=rs_kohm,
                )
            except (ModelLimitError, ValueError) as exc:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"status": "INVALID_INPUT", "error": str(exc)},
                )
                return
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(png_bytes)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(png_bytes)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not found")


def create_server(host: str = "127.0.0.1", port: int = 8050) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), JfetWebHandler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve JFET Analyzer web page")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8050, help="Bind port (default: 8050)")
    args = parser.parse_args(argv)

    server = create_server(args.host, args.port)
    print(f"JFET Analyzer Web App running at http://{args.host}:{server.server_port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
