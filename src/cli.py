"""CLI entry point for N-channel JFET DC Transfer and Self-Bias analyzer."""

from __future__ import annotations

import argparse
import math
import sys

from src.jfet_model import ModelLimitError, transfer_curve
from src.plotting import plot_curve
from src.self_bias import solve_q_point


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jfet-analyzer",
        description="วิเคราะห์ N-channel JFET แบบ DC (Transfer Curve + Self-Bias Q-point)",
    )
    parser.add_argument("--idss", type=float, default=8.0, help="กระแส IDSS (mA), ต้อง > 0 (default: 8)")
    parser.add_argument("--vp", type=float, default=-4.0, help="แรงดัน VP (V), ต้อง < 0 (default: -4)")
    parser.add_argument("--vdd", type=float, default=15.0, help="แรงดัน VDD (V), ต้อง > 0 (default: 15)")
    parser.add_argument("--rd", type=float, default=2.0, help="ความต้านทาน RD (kOhm), ต้อง >= 0 (default: 2)")
    parser.add_argument("--rs", type=float, default=1.0, help="ความต้านทาน RS (kOhm), ต้อง > 0 (default: 1)")
    parser.add_argument(
        "--points",
        type=int,
        default=101,
        help="จำนวนจุดบนเส้นโค้งช่วง VP..0, ต้อง >= 2 (default: 101)",
    )
    parser.add_argument(
        "--out",
        type=str,
        default="outputs/transfer_curve.png",
        help="path ของไฟล์กราฟ PNG (default: outputs/transfer_curve.png)",
    )
    return parser


def validate_args(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if not math.isfinite(args.idss) or args.idss <= 0.0:
        parser.error("INVALID_INPUT: ค่า IDSS ต้องเป็นตัวเลขที่มากกว่า 0 mA")
    if not math.isfinite(args.vp) or args.vp >= 0.0:
        parser.error("INVALID_INPUT: ค่า VP ต้องเป็นตัวเลขที่ติดลบ (< 0 V) เช่น --vp -4")
    if not math.isfinite(args.vdd) or args.vdd <= 0.0:
        parser.error("INVALID_INPUT: ค่า VDD ต้องเป็นตัวเลขที่มากกว่า 0 V")
    if not math.isfinite(args.rd) or args.rd < 0.0:
        parser.error("INVALID_INPUT: ค่า RD ต้องเป็นตัวเลขที่ไม่ติดลบ (>= 0 kΩ)")
    if not math.isfinite(args.rs) or args.rs <= 0.0:
        parser.error("INVALID_INPUT: ค่า RS ต้องเป็นตัวเลขที่มากกว่า 0 kΩ")
    if args.points < 2:
        parser.error("INVALID_INPUT: จำนวนจุด (--points) ต้องเป็นจำนวนเต็มตั้งแต่ 2 ขึ้นไป")


def _configure_utf8_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_streams()
    parser = build_parser()
    args = parser.parse_args(argv)
    validate_args(args, parser)

    try:
        vgs_v, id_ma = transfer_curve(args.idss, args.vp, args.points)
        qpoint = solve_q_point(args.vdd, args.rd, args.rs, args.idss, args.vp)
    except (ModelLimitError, ValueError) as exc:
        print(f"INVALID_INPUT: {exc}", file=sys.stderr)
        return 2

    saved_path = plot_curve(
        vgs_v,
        id_ma,
        qpoint,
        args.out,
        args.idss,
        args.vp,
        rs_kohm=args.rs,
    )

    print("=== รายงานผลการวิเคราะห์ N-Channel JFET (DC Self-Bias) ===")
    print(f"พารามิเตอร์อุปกรณ์ : IDSS = {args.idss:.3f} mA, VP = {args.vp:.3f} V")
    print(f"พารามิเตอร์วงจร    : VDD = {args.vdd:.3f} V, RD = {args.rd:.3f} kΩ, RS = {args.rs:.3f} kΩ")
    print(f"ช่วง Transfer     : VGS = {args.vp:.3f} V ถึง 0.000 V ({args.points} จุด)")
    print("------------------------------------------------------------")
    print(f"IDQ  = {qpoint.idq_ma:.3f} mA")
    print(f"VGSQ = {qpoint.vgsq_v:.3f} V")
    print(f"VDSQ = {qpoint.vdsq_v:.3f} V")
    print(f"Status: {qpoint.status}")
    print(f"หมายเหตุ: {qpoint.message}")
    print(f"บันทึกกราฟ PNG ที่: {saved_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
