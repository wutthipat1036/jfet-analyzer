# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** โปรแกรม Python CLI ที่สร้างกราฟ Transfer Characteristic ของ N-channel JFET และหา Q-point ของ Self-Bias พร้อมตรวจPhysical Region และแจ้ง Warning เมื่อแบบจำลองไม่ครอบคลุม

**Architecture:** แยก 4 โมดูลใน `src/`: `jfet_model.py` (สมการ Shockley + ชุดข้อมูลเส้นโค้ง), `self_bias.py` (bisection + ตรวจ Region), `plotting.py` (matplotlib → PNG), `cli.py` (argparse + validation + รายงาน) หน่วยทั้งระบบเป็น mA / kΩ / V โดยใช้เอกลักษณ์ `mA × kΩ = V`

**Tech Stack:** Python 3.14, Python standard library, matplotlib, stdlib `unittest`

**Spec:** `docs/design.md`

## Global Constraints

- หน่วยทั้งระบบ: กระแส **mA**, ความต้านทาน **kΩ**, แรงดัน **V** — ห้ามแปลงเป็น A/Ω กลางทาง
- `VP` ต้อง `< 0`; ผู้ใช้พิมพ์ค่าติดลบเอง; ค่าบวก = `INVALID_INPUT`
- ช่วง `VGS` ของ Transfer ล็อกเป็น `VP..0` เสมอ
- สถานะ: `CUTOFF`, `SATURATION`, `MODEL_LIMIT`, `INVALID_INPUT`
- อินพุตผิด → พิมพ์สาเหตุทาง stderr และ exit code `2`; ห้ามคำนวณต่อ
- `MODEL_LIMIT` ยังแสดงตัวเลข แต่ต้องมี WARNING ชัดเจน
- dependency: stdlib + matplotlib เท่านั้น
- ข้อความผู้ใช้ (CLI output/error) เป็นภาษาไทย

## Review Focus

- `--vp 0` หรือ `--vp 4` → ต้องถูกปฏิเสธ ไม่ใช่หารด้วยศูนย์ใน `1 − VGS/VP`
- `--rs 0` → ต้องถูกปฏิเสธ (bisection หารด้วย `RS`)
- `--idss nan` / `--vp nan` → ต้องถูกปฏิเสธ (NaN เปรียบเทียบแล้วเป็น False ทั้งหมด)
- `--points 1` → ต้องถูกปฏิเสธ (ต้องมีอย่างน้อย 2 จุด)
- `--out` ชี้ไปโฟลเดอร์ที่ยังไม่มี → ต้องสร้างโฟลเดอร์ให้ ไม่ใช่ crash
- `VGS > 0` เรียกฟังก์ชันตรง ๆ → ต้อง raise ไม่คืนค่าเงียบ ๆ
- `IDQ`, `VGSQ`, `VDSQ` ที่แสดงต้องมาจากข้อมูลชุดเดียวกับจุด Q บนกราฟ

---

### Task 1: Transfer model + environment

**Files:**
- Create: `src/__init__.py`
- Create: `src/jfet_model.py`
- Create: `tests/test_jfet_model.py`

**Interfaces:**
- Produces:
  - `class ModelLimitError(ValueError)`
  - `id_shockley(idss_ma: float, vp_v: float, vgs_v: float) -> float` — คืน mA
  - `transfer_curve(idss_ma: float, vp_v: float, points: int) -> tuple[list[float], list[float]]` — คืน `(vgs_v, id_ma)` ยาว `points` จุด จาก `VGS = VP` ถึง `0`

- [ ] **Step 1: สร้าง venv และติดตั้ง matplotlib**

```powershell
cd "C:\Users\B6827953\Documents\GitHub\jfet-analyzer"
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --quiet matplotlib
.\.venv\Scripts\python.exe -c "import matplotlib; print(matplotlib.__version__)"
```

Expected: พิมพ์เลขเวอร์ชัน เช่น `3.10.x` (ถ้าติดตั้งไม่ผ่านบน Python 3.14 ให้ใช้ `py -3.12 -m venv .venv` แล้วติดตั้งซ้ำ)

- [ ] **Step 2: เขียนเทสต์ที่ยังไม่ผ่าน** ใน `tests/test_jfet_model.py`

```python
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
```

- [ ] **Step 3: รันเทสต์ให้เห็นว่าล้มเหลว**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'src.jfet_model'`

- [ ] **Step 4: เขียน `src/jfet_model.py`**

`id_shockley` ต้องตรวจ `IDSS > 0`, `VP < 0`, `VGS ≤ 0` ก่อน (ใช้ `not (x > 0)` เพื่อจับ NaN ด้วย) แล้วจึงคำนวณ `IDSS*(1 - VGS/VP)**2`; ถ้า `VGS <= VP` คืน `0.0` (Cutoff) `transfer_curve` สร้าง `points` จุดแบบเชิงเส้นจาก `VP` ถึง `0`

- [ ] **Step 5: รันเทสต์ให้ผ่าน**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Expected: 12 tests, OK

- [ ] **Step 6: Commit**

```bash
git add src tests .gitignore
git commit -m "feat: JFET transfer model with Shockley equation"
```

---

### Task 2: Self-bias solver

**Files:**
- Create: `src/self_bias.py`
- Create: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: `id_shockley`, `ModelLimitError` จาก Task 1
- Produces:
  - `SATURATION: str`, `MODEL_LIMIT: str`
  - `@dataclass(frozen=True) class QPoint` — `idq_ma`, `vgsq_v`, `vdsq_v`, `status`, `message`
  - `solve_q_point(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float, tol: float = 1e-9, max_iter: int = 200) -> QPoint`

- [ ] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน** ใน `tests/test_self_bias.py`

```python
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
```

- [ ] **Step 2: รันเทสต์ให้เห็นว่าล้มเหลว**

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_self_bias -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'src.self_bias'`

- [ ] **Step 3: เขียน `src/self_bias.py`**

bisection บน `g(vgs) = id_shockley(idss, vp, vgs) + vgs/rs_kohm` ช่วง `[vp, 0]`; ตรวจ `VDD > 0`, `RD ≥ 0`, `RS > 0`, `IDSS > 0`, `VP < 0` ก่อน (raise `ValueError`); หลังได้รากคำนวณ `VDSQ = VDD - IDQ*(RD+RS)` แล้วเทียบ `VDSQ >= VGSQ - VP` → `SATURATION` มิฉะนั้น `MODEL_LIMIT` พร้อมข้อความที่มีคำว่า `WARNING`

- [ ] **Step 4: รันเทสต์ให้ผ่าน**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Expected: 19 tests, OK

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat: self-bias Q-point solver with region check"
```

---

### Task 3: Transfer curve plot

**Files:**
- Create: `src/plotting.py`
- Create: `tests/test_plotting.py`

**Interfaces:**
- Consumes: `QPoint` จาก Task 2
- Produces: `plot_curve(vgs_v: list[float], id_ma: list[float], qpoint: QPoint, out_path: str, idss_ma: float, vp_v: float) -> str` — คืน path ของไฟล์ที่เขียน

- [ ] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน** ใน `tests/test_plotting.py`

```python
import os
import tempfile
import unittest

import matplotlib

matplotlib.use("Agg")

from src.plotting import plot_curve
from src.self_bias import solve_q_point


class PlotCurveTest(unittest.TestCase):
    def test_creates_png_and_parent_directory(self):
        q = solve_q_point(vdd_v=15, rd_kohm=2, rs_kohm=1, idss_ma=8, vp_v=-4)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "nested", "transfer.png")
            path = plot_curve([-4, -2, 0], [0, 2, 8], q, out, 8, -4)
            self.assertEqual(path, out)
            self.assertTrue(os.path.isfile(out))
            self.assertGreater(os.path.getsize(out), 1000)
```

- [ ] **Step 2: รันเทสต์ให้เห็นว่าล้มเหลว**

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_plotting -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'src.plotting'`

- [ ] **Step 3: เขียน `src/plotting.py`**

ใช้ `matplotlib.use("Agg")`, สร้าง figure เดียว: เส้นโค้ง `ID (mA)` vs `VGS (V)`, marker จุด Q ที่ `(vgsq_v, idq_ma)`, ชื่อเรื่องมี `IDSS`/`VP`/สถานะ, `os.makedirs(os.path.dirname(path), exist_ok=True)` ก่อน `savefig`, ปิด figure ด้วย `plt.close(fig)`

- [ ] **Step 4: รันเทสต์ให้ผ่าน**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Expected: 20 tests, OK

- [ ] **Step 5: Commit**

```bash
git add src/plotting.py tests/test_plotting.py
git commit -m "feat: plot transfer characteristic with Q-point"
```

---

### Task 4: CLI + validation + report

**Files:**
- Create: `src/cli.py`
- Create: `tests/test_cli.py`

**Interfaces:**
- Consumes: `transfer_curve` (Task 1), `solve_q_point` (Task 2), `plot_curve` (Task 3)
- Produces: `build_parser() -> argparse.ArgumentParser`, `validate_args(args, parser) -> None`, `main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: เขียนเทสต์ที่ยังไม่ผ่าน** ใน `tests/test_cli.py`

```python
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

    def test_zero_rs_is_rejected(self):
        code, _, err = run(["--rs", "0"])
        self.assertEqual(code, 2)

    def test_nan_idss_is_rejected(self):
        code, _, err = run(["--idss", "nan"])
        self.assertEqual(code, 2)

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
```

- [ ] **Step 2: รันเทสต์ให้เห็นว่าล้มเหลว**

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_cli -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'src.cli'`

- [ ] **Step 3: เขียน `src/cli.py`**

`argparse` default: `--idss 8`, `--vp -4`, `--vdd 15`, `--rd 2`, `--rs 1`, `--points 101`, `--out outputs/transfer_curve.png` — `validate_args` เรียก `parser.error(...)` (ซึ่ง exit 2) เมื่อ `IDSS`, `VDD`, `RS`, `POINTS` ไม่ผ่านกติกา หรือ `VP ≥ 0` / `RD < 0`; `main` เรียก `transfer_curve` → `solve_q_point` → `plot_curve` แล้วพิมพ์ตารางรายงานภาษาไทยที่มีหน่วยและสถานะ ลงท้ายด้วย path ของ PNG

- [ ] **Step 4: รันเทสต์ให้ผ่าน**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Expected: 27 tests, OK

- [ ] **Step 5: รันโปรแกรมจริง** และตรวจค่า AC-04

```powershell
.\.venv\Scripts\python.exe -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
```

Expected: `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `SATURATION`, มีไฟล์ `outputs/transfer_curve.png`

- [ ] **Step 6: Commit**

```powershell
git add src/cli.py tests/test_cli.py outputs/transfer_curve.png
git commit -m "feat: CLI with validation, report and plot output"
```

---

### Task 5: Documentation and validation table

**Files:**
- Modify: `README.md`
- Create: `docs/validation.md`

**Interfaces:**
- Consumes: คำสั่ง run จาก Task 4

- [ ] **Step 1: รัน 6 case และจดผลจริง**

รันทีละคำสั่ง (J1–J6) ด้วย `--out` ชี้ไปที่โฟลเดอร์ชั่วคราว เพื่อไม่ทับกราฟหลัก แล้วจดค่าที่โปรแกรมพิมพ์จริง:

```powershell
.\.venv\Scripts\python.exe -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --out "$env:TEMP\j1.png"
.\.venv\Scripts\python.exe -m src.cli --vdd 6 --out "$env:TEMP\j5.png"
.\.venv\Scripts\python.exe -m src.cli --vp 4 --out "$env:TEMP\j6.png"
```

Expected: J1/J4 ให้ `SATURATION`, J5 ให้ `MODEL_LIMIT` + WARNING, J6 exit code 2

- [ ] **Step 2: เขียน `docs/validation.md`**

ตาราง `Case | Input | Expected | Observed | PASS/FAIL` อย่างน้อย 4 แถว (J1, J3, J4, J5) บวก J2, J6 และแสดงการแทนค่าในสมการ 1 กรณี Transfer (J3) กับ 1 กรณี Self-Bias (J4) พร้อมอธิบายว่า bisection ให้รากเดียวบน `[VP, 0]` จึงไม่ต้องเลือกราก

- [ ] **Step 3: เขียน `README.md`**

ติดตั้ง (venv + matplotlib), คำสั่งรัน, ตัวอย่าง output, สมการที่ใช้, หน่วย, ความหมายของ 4 สถานะ, โครงสร้างไฟล์, และ Out-of-Scope

- [ ] **Step 4: รันเทสต์ทั้งหมดและตรวจไฟล์กราฟ**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

Expected: OK และ `outputs/transfer_curve.png` มีอยู่จริง

- [ ] **Step 5: Commit และ Push**

```bash
git add -A
git commit -m "lab5: README and validation evidence"
git push origin main
```

---

### Task 6: Final verification

- [ ] **Step 1: ตรวจ AC ทุกข้อด้วยคำสั่งจริง**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . 2>&1 | Select-Object -Last 4
.\.venv\Scripts\python.exe -m src.cli --vp 4 ; Write-Output "exit=$LASTEXITCODE"
```

Expected: เทสต์ OK และคำสั่งที่สอง `exit=2` พร้อมข้อความภาษาไทย

- [ ] **Step 2: ตรวจว่า repo สะอาดและ push แล้ว**

```powershell
git status -sb
git log --oneline -1
git rev-parse HEAD
```
