# validation.md — jfet-analyzer (Lab 05)

บันทึกการตรวจสอบความถูกต้องของโปรแกรม `jfet-analyzer` เทียบกับการคำนวณมือตามสมการ Shockley และวงจร Self-Bias (หน่วยทั้งระบบ: **mA / kΩ / V** โดย `mA × kΩ = V`)

---

## 1. ตารางผลการทดสอบ (J1–J6)

| Case | Input | Expected | Observed | PASS/FAIL |
|---|---|---|---|---|
| **J1** | `IDSS = 8 mA`, `VP = -4 V`, `VGS = 0 V` (`id_shockley(8, -4, 0)`) | `ID = 8.000 mA` (เท่ากับ `IDSS`) | `8.000 mA` | **PASS** |
| **J2** | `IDSS = 8 mA`, `VP = -4 V`, `VGS = -4 V` (`id_shockley(8, -4, -4)`) | `ID = 0.000 mA` (ย่าน `CUTOFF`) | `0.000 mA` | **PASS** |
| **J3** | `IDSS = 8 mA`, `VP = -4 V`, `VGS = -2 V` (`id_shockley(8, -4, -2)`) | `ID = 2.000 mA` | `2.000 mA` | **PASS** |
| **J4** | `--idss 8 --vp -4 --vdd 15 --rd 2 --rs 1` | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `SATURATION`, สร้าง `outputs/transfer_curve.png` | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `Status: SATURATION`, บันทึกกราฟที่ `outputs/transfer_curve.png` | **PASS** |
| **J5** | `--idss 8 --vp -4 --vdd 6 --rd 2 --rs 1` | `VDSQ = 0.000 V < VGSQ - VP = 2.000 V` → `MODEL_LIMIT` + `WARNING` | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 0.000 V`, `Status: MODEL_LIMIT`, `WARNING: VDSQ (0.000 V) < VGSQ - VP (2.000 V) ...` | **PASS** |
| **J6a** | `--vp 4` (อินพุต `VP ≥ 0` ผ่าน CLI) | `INVALID_INPUT`, แจ้งว่า `VP` ต้องติดลบ, exit code `2` | `INVALID_INPUT: ค่า VP ต้องเป็นตัวเลขที่ติดลบ (< 0 V) เช่น --vp -4`, `exit=2` | **PASS** |
| **J6b** | `id_shockley(8, -4, 1)` (`VGS > 0` เรียกฟังก์ชันตรง) | raise `ModelLimitError` แจ้งอยู่นอกขอบเขตแบบจำลอง | `ModelLimitError: VGS > 0 อยู่นอกขอบเขตของแบบจำลอง` | **PASS** |

---

## 2. การคำนวณอ้างอิงด้วยมือ (Hand Calculation)

### 2.1 กรณี Transfer Characteristic (J3)

กำหนด $I_{DSS} = 8\text{ mA}$, $V_P = -4\text{ V}$, $V_{GS} = -2\text{ V}$

จากสมการ Shockley:
$$I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$$

แทนค่า:
$$I_D = 8\left(1 - \frac{-2}{-4}\right)^2 = 8(1 - 0.5)^2 = 8(0.25) = 2.000\text{ mA}$$

ผลจากโปรแกรม (`id_shockley(8, -4, -2)`) ได้ `2.000 mA` ตรงกับคำนวณมือ

### 2.2 กรณี Self-Bias Q-point และ Region Check (J4)

กำหนด $V_{DD} = 15\text{ V}$, $R_D = 2\text{ k}\Omega$, $R_S = 1\text{ k}\Omega$, $I_{DSS} = 8\text{ mA}$, $V_P = -4\text{ V}$

สมการไบแอสตัวเอง (Self-Bias):
$$V_{GS} = -I_D R_S = -I_D(1\text{ k}\Omega)$$

เมื่อแทนลงในสมการ Shockley:
$$I_D = 8\left(1 - \frac{-I_D(1)}{-4}\right)^2 = 8\left(1 - \frac{I_D}{4}\right)^2$$

ตรวจคำตอบที่ $I_{DQ} = 2\text{ mA}$:
$$8\left(1 - \frac{2}{4}\right)^2 = 8(0.5)^2 = 2\text{ mA} \quad (\text{สอดคล้องทั้งสองสมการ})$$
$$V_{GSQ} = -I_{DQ} R_S = -(2\text{ mA})(1\text{ k}\Omega) = -2.000\text{ V}$$
$$V_{DSQ} = V_{DD} - I_{DQ}(R_D + R_S) = 15 - 2(2 + 1) = 9.000\text{ V}$$

ตรวจเงื่อนไข Saturation:
$$V_{GSQ} - V_P = -2 - (-4) = 2.000\text{ V}$$
เนื่องจาก $V_{DSQ} = 9.000\text{ V} \ge 2.000\text{ V}$ จึงทำงานในย่าน **SATURATION**

*(หมายเหตุ: ในกรณี **J5** เมื่อลด $V_{DD} = 6\text{ V}$ จะได้ $V_{DSQ} = 6 - 2(2 + 1) = 0.000\text{ V} < 2.000\text{ V}$ จึงไม่ผ่านเงื่อนไข Saturation และโปรแกรมรายงานสถานะ `MODEL_LIMIT` พร้อม `WARNING`)*

---

## 3. เหตุผลที่ Bisection ให้รากเดียวที่ถูกต้องทางฟิสิกส์

สมการกำลังสองของ Self-Bias โดยทั่วไปให้รากทางคณิตศาสตร์ 2 ค่า (โดยอีกรากหนึ่งจะมี $I_D > I_{DSS}$ หรือ $V_{GSQ} < V_P$ ซึ่งอยู่นอกช่วงทำงานจริงของ N-channel JFET)

โปรแกรมนิยามฟังก์ชันเศษเหลือบนช่วงฟิสิกส์ $[V_P, 0]$:
$$g(V_{GS}) = I_D(V_{GS}) + \frac{V_{GS}}{R_S}$$

- ที่ปลายซ้าย $V_{GS} = V_P$: $I_D(V_P) = 0$ จึงได้ $g(V_P) = \frac{V_P}{R_S} < 0$ (เพราะ $V_P < 0, R_S > 0$)
- ที่ปลายขวา $V_{GS} = 0$: $I_D(0) = I_{DSS}$ จึงได้ $g(0) = I_{DSS} > 0$
- บนช่วง $[V_P, 0]$ ทั้ง $I_D(V_{GS})$ และ $V_{GS}/R_S$ ต่างเป็นฟังก์ชันเพิ่มอย่างต่อเนื่อง

ดังนั้น $g(V_{GS})$ เป็นฟังก์ชันเพิ่มแบบเอกพจน์ที่มีจุดตัดศูนย์ **เพียงจุดเดียวเท่านั้น** ภายใน $[V_P, 0]$ การใช้วิธี Bisection บนช่วง $[V_P, 0]$ จึงรับประกันได้เสมอว่าจะลู่เข้าหารากที่สอดคล้องทางฟิสิกส์ ($V_P \le V_{GSQ} \le 0$ และ $0 \le I_{DQ} \le I_{DSS}$) โดยไม่ต้องตัดสินใจตัดรากเกินออกภายหลัง

---

## 4. หลักฐานชุดทดสอบอัตโนมัติ (Unit Tests)

รันคำสั่ง:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

ผลลัพธ์: **29 tests passed (`OK`)** ครอบคลุม `test_jfet_model.py`, `test_self_bias.py`, `test_plotting.py`, และ `test_cli.py`
