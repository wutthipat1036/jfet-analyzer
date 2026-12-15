"""JFET Shockley transfer characteristic model (units: mA, V)."""

from __future__ import annotations

import math


class ModelLimitError(ValueError):
    """Raised when JFET parameters or operating point fall outside model bounds."""


def _validate_device_params(idss_ma: float, vp_v: float) -> None:
    if not math.isfinite(idss_ma) or idss_ma <= 0.0:
        raise ModelLimitError("ค่า IDSS ต้องเป็นจำนวนจริงที่มากกว่า 0 mA")
    if not math.isfinite(vp_v) or vp_v >= 0.0:
        raise ModelLimitError("ค่า VP ของ N-channel JFET ต้องเป็นจำนวนจริงที่ติดลบ (< 0 V)")


def id_shockley(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Compute drain current ID (mA) for an N-channel JFET using Shockley's equation."""
    _validate_device_params(idss_ma, vp_v)
    if not math.isfinite(vgs_v):
        raise ModelLimitError("ค่า VGS ต้องเป็นจำนวนจริง (V)")
    if vgs_v > 0.0:
        raise ModelLimitError("VGS > 0 อยู่นอกขอบเขตของแบบจำลอง")
    if vgs_v <= vp_v:
        return 0.0
    ratio = 1.0 - (vgs_v / vp_v)
    return idss_ma * ratio * ratio


def transfer_curve(
    idss_ma: float,
    vp_v: float,
    points: int = 101,
) -> tuple[list[float], list[float]]:
    """Generate (vgs_v, id_ma) points across [VP, 0] for the transfer curve."""
    _validate_device_params(idss_ma, vp_v)
    if isinstance(points, bool) or not isinstance(points, int) or points < 2:
        raise ModelLimitError("จำนวนจุด (--points) ต้องเป็นจำนวนเต็มตั้งแต่ 2 ขึ้นไป")

    vgs_values: list[float] = []
    id_values: list[float] = []
    span = -vp_v
    steps = points - 1
    for i in range(points):
        vgs = 0.0 if i == steps else vp_v + span * (i / steps)
        vgs_values.append(vgs)
        id_values.append(id_shockley(idss_ma, vp_v, vgs))
    return vgs_values, id_values
