"""Transfer characteristic and self-bias Simple Plot renderer."""

from __future__ import annotations

import io
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.self_bias import SATURATION, QPoint


def _build_figure(
    vgs_v: list[float],
    id_ma: list[float],
    qpoint: QPoint,
    idss_ma: float,
    vp_v: float,
    rs_kohm: float | None = None,
):
    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    ax.plot(vgs_v, id_ma, color="#1f77b4", linewidth=2.2, label="DC Transfer: Shockley Curve")

    y_top = max(id_ma) * 1.12
    if rs_kohm is not None and rs_kohm > 0:
        vgs_start = max(vp_v, -y_top * rs_kohm)
        ax.plot(
            [vgs_start, 0.0],
            [-vgs_start / rs_kohm, 0.0],
            color="#4d7fa9",
            linestyle="-.",
            linewidth=1.6,
            label=f"DC Self-Bias Line (RS={rs_kohm:g} kOhm)",
        )

    q_color = "#2ca02c" if qpoint.status == SATURATION else "#d62728"
    ax.scatter(
        [qpoint.vgsq_v],
        [qpoint.idq_ma],
        color=q_color,
        s=75,
        zorder=5,
        label=f"Q-point ({qpoint.vgsq_v:.3f} V, {qpoint.idq_ma:.3f} mA)",
    )
    ax.axvline(qpoint.vgsq_v, color=q_color, linestyle="--", linewidth=1.0, alpha=0.6)
    ax.axhline(qpoint.idq_ma, color=q_color, linestyle="--", linewidth=1.0, alpha=0.6)

    ax.annotate(
        f"Q ({qpoint.vgsq_v:.3f} V, {qpoint.idq_ma:.3f} mA)\n"
        f"VDSQ={qpoint.vdsq_v:.3f} V [{qpoint.status}]",
        xy=(qpoint.vgsq_v, qpoint.idq_ma),
        xytext=(12, 10),
        textcoords="offset points",
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "white", "edgecolor": q_color, "alpha": 0.9},
    )

    ax.set_xlabel("Gate-Source Voltage, VGS (V)")
    ax.set_ylabel("Drain Current, ID (mA)")
    ax.set_title(
        f"Simple Plot: N-Channel JFET Transfer & Self-Bias "
        f"(IDSS={idss_ma:g} mA, VP={vp_v:g} V)"
    )
    ax.grid(True, linestyle=":", alpha=0.7)
    ax.set_xlim(min(vgs_v), max(vgs_v))
    ax.set_ylim(bottom=0.0, top=y_top)
    ax.legend(loc="upper left")
    fig.tight_layout()
    return fig


def plot_curve(
    vgs_v: list[float],
    id_ma: list[float],
    qpoint: QPoint,
    out_path: str,
    idss_ma: float,
    vp_v: float,
    rs_kohm: float | None = None,
) -> str:
    """Plot ID (mA) vs VGS (V) with the solved Q-point and save as PNG."""
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    fig = _build_figure(vgs_v, id_ma, qpoint, idss_ma, vp_v, rs_kohm=rs_kohm)
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def render_plot_png_bytes(
    vgs_v: list[float],
    id_ma: list[float],
    qpoint: QPoint,
    idss_ma: float,
    vp_v: float,
    rs_kohm: float | None = None,
) -> bytes:
    """Render the Simple Plot PNG directly to bytes for HTTP responses."""
    buf = io.BytesIO()
    fig = _build_figure(vgs_v, id_ma, qpoint, idss_ma, vp_v, rs_kohm=rs_kohm)
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()
