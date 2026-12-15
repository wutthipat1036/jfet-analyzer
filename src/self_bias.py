"""Self-bias Q-point solver and physical region check (units: mA, kOhm, V)."""

from __future__ import annotations

from dataclasses import dataclass
import math

from src.jfet_model import id_shockley

SATURATION = "SATURATION"
MODEL_LIMIT = "MODEL_LIMIT"


@dataclass(frozen=True)
class QPoint:
    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    status: str
    message: str


def _validate_circuit_params(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> None:
    if not math.isfinite(vdd_v) or vdd_v <= 0.0:
        raise ValueError("ค่า VDD ต้องเป็นจำนวนจริงที่มากกว่า 0 V")
    if not math.isfinite(rd_kohm) or rd_kohm < 0.0:
        raise ValueError("ค่า RD ต้องเป็นจำนวนจริงที่ไม่ติดลบ (>= 0 kΩ)")
    if not math.isfinite(rs_kohm) or rs_kohm <= 0.0:
        raise ValueError("ค่า RS ต้องเป็นจำนวนจริงที่มากกว่า 0 kΩ")
    if not math.isfinite(idss_ma) or idss_ma <= 0.0:
        raise ValueError("ค่า IDSS ต้องเป็นจำนวนจริงที่มากกว่า 0 mA")
    if not math.isfinite(vp_v) or vp_v >= 0.0:
        raise ValueError("ค่า VP ต้องเป็นจำนวนจริงที่ติดลบ (< 0 V)")


def solve_q_point(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
    tol: float = 1e-9,
    max_iter: int = 200,
) -> QPoint:
    """Solve self-bias Q-point on [VP, 0] via bisection and verify saturation region."""
    _validate_circuit_params(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
    if not math.isfinite(tol) or tol <= 0.0:
        raise ValueError("ค่า tol ต้องมากกว่า 0")
    if max_iter < 1:
        raise ValueError("ค่า max_iter ต้องอย่างน้อย 1")

    def residual(vgs_v: float) -> float:
        return id_shockley(idss_ma, vp_v, vgs_v) + (vgs_v / rs_kohm)

    low = vp_v
    high = 0.0
    mid = 0.5 * (low + high)

    for _ in range(max_iter):
        mid = 0.5 * (low + high)
        val = residual(mid)
        if abs(val) <= tol or (high - low) <= tol:
            break
        if val < 0.0:
            low = mid
        else:
            high = mid

    vgsq_v = mid
    idq_ma = id_shockley(idss_ma, vp_v, vgsq_v)
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)
    vds_sat_v = vgsq_v - vp_v

    if vdsq_v >= vds_sat_v:
        status = SATURATION
        message = (
            f"อยู่ในย่านอิ่มตัว (Saturation): "
            f"VDSQ ({vdsq_v:.3f} V) >= VGSQ - VP ({vds_sat_v:.3f} V)"
        )
    else:
        status = MODEL_LIMIT
        message = (
            f"WARNING: VDSQ ({vdsq_v:.3f} V) < VGSQ - VP ({vds_sat_v:.3f} V) "
            "อยู่นอกย่าน Saturation แบบจำลอง Shockley ไม่ครอบคลุม ห้ามใช้เป็น Q-point"
        )

    return QPoint(
        idq_ma=idq_ma,
        vgsq_v=vgsq_v,
        vdsq_v=vdsq_v,
        status=status,
        message=message,
    )
