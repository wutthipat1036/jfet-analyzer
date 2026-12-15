# JFET Analyzer

เครื่องมือ Python CLI สำหรับวิเคราะห์ **N-channel JFET แบบ DC**: สร้างกราฟ Transfer Characteristic ($I_D$ vs $V_{GS}$) และคำนวณจุดทำงาน (Q-point) ของวงจร **Self-Bias** พร้อมตรวจสอบย่านการทำงาน (Physical Region) และแจ้งเตือนเมื่อแบบจำลองไม่ครอบคลุม

## การติดตั้งและสภาพแวดล้อม

ต้องใช้ **Python 3** และไลบรารี `matplotlib` (ส่วนอื่นใช้ Python standard library ทั้งหมด)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install matplotlib
```

## วิธีใช้งาน (CLI)

รันด้วยค่าเริ่มต้น (`IDSS = 8 mA`, `VP = -4 V`, `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`):

```powershell
.\.venv\Scripts\python.exe -m src.cli
```

หรือระบุพารามิเตอร์เอง:

```powershell
.\.venv\Scripts\python.exe -m src.cli --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1 --points 101 --out outputs/transfer_curve.png
```

### พารามิเตอร์ทั้งหมด

| Flag | ความหมาย | หน่วย | Default | เงื่อนไข |
|---|---|---|---|---|
| `--idss` | กระแสอิ่มตัวเมื่อ $V_{GS}=0$ | mA | `8` | `> 0` |
| `--vp` | แรงดัน Pinch-off (ต้องพิมพ์ค่าลบ) | V | `-4` | `< 0` |
| `--vdd` | แรงดันแหล่งจ่าย | V | `15` | `> 0` |
| `--rd` | ความต้านทานเดรน | kΩ | `2` | `>= 0` |
| `--rs` | ความต้านทานซอร์ส | kΩ | `1` | `> 0` |
| `--points` | จำนวนจุดบนเส้นโค้งช่วง $[V_P, 0]$ | จุด | `101` | จำนวนเต็ม `>= 2` |
| `--out` | ตำแหน่งไฟล์กราฟ PNG ขาออก | – | `outputs/transfer_curve.png` | สร้างโฟลเดอร์ให้อัตโนมัติ |

### ตัวอย่างผลลัพธ์

```text
=== รายงานผลการวิเคราะห์ N-Channel JFET (DC Self-Bias) ===
พารามิเตอร์อุปกรณ์ : IDSS = 8.000 mA, VP = -4.000 V
พารามิเตอร์วงจร    : VDD = 15.000 V, RD = 2.000 kΩ, RS = 1.000 kΩ
ช่วง Transfer     : VGS = -4.000 V ถึง 0.000 V (101 จุด)
------------------------------------------------------------
IDQ  = 2.000 mA
VGSQ = -2.000 V
VDSQ = 9.000 V
Status: SATURATION
หมายเหตุ: อยู่ในย่านอิ่มตัว (Saturation): VDSQ (9.000 V) >= VGSQ - VP (2.000 V)
บันทึกกราฟ PNG ที่: outputs/transfer_curve.png
```

## ระบบหน่วยและสมการที่ใช้

- **ระบบหน่วยทั้งโปรแกรม:** กระแส **mA**, ความต้านทาน **kΩ**, แรงดัน **V** โดยใช้เอกลักษณ์ $I(\text{mA}) \times R(\text{k}\Omega) = V(\text{V})$ ตลอดทั้งระบบโดยไม่แปลงเป็น A/Ω กลางทาง
- **Transfer Characteristic (Shockley, $V_P < V_{GS} \le 0$):**
  $$I_D = I_{DSS}\left(1 - \frac{V_{GS}}{V_P}\right)^2$$
  และ $I_D = 0\text{ mA}$ เมื่อ $V_{GS} \le V_P$
- **Self-Bias Q-point:** แก้สมการ $g(V_{GS}) = I_D(V_{GS}) + \frac{V_{GS}}{R_S} = 0$ ด้วยวิธี **Bisection** บนช่วง $[V_P, 0]$ จากนั้นคำนวณ
  $$V_{DSQ} = V_{DD} - I_{DQ}(R_D + R_S)$$
- **การตรวจย่านอิ่มตัว (Saturation):**
  $$V_{DSQ} \ge V_{GSQ} - V_P$$

## ความหมายของ 4 สถานะ

| สถานะ | เงื่อนไข | การทำงานของโปรแกรม |
|---|---|---|
| `CUTOFF` | $V_{GS} \le V_P$ | ฟังก์ชัน Transfer คืน $I_D = 0\text{ mA}$ |
| `SATURATION` | $V_{DSQ} \ge V_{GSQ} - V_P$ | รายงาน Q-point และพล็อตกราฟเป็นผลที่ใช้ได้ |
| `MODEL_LIMIT` | $V_{DSQ} < V_{GSQ} - V_P$ | แสดงตัวเลขพร้อม `WARNING` ชัดเจนว่าแบบจำลอง Shockley ไม่ครอบคลุม ห้ามใช้เป็น Q-point |
| `INVALID_INPUT` | พารามิเตอร์ผิดกติกา (เช่น `--vp 4`, `--rs 0`, `NaN`) | พิมพ์สาเหตุทาง `stderr` และหยุดด้วย exit code `2` โดยไม่คำนวณต่อ |

## โครงสร้างไฟล์

```text
jfet-analyzer/
├── README.md
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── jfet_model.py    # สมการ Shockley และชุดข้อมูลเส้นโค้ง Transfer
│   ├── self_bias.py     # แก้ Q-point ด้วย bisection และตรวจ Physical Region
│   ├── plotting.py      # พล็อตกราฟ ID (mA) vs VGS (V) เป็น PNG
│   ├── cli.py           # argparse, validation และรายงานผล
│   └── web.py           # เว็บเซิร์ฟเวอร์มาตรฐาน Python (stdlib) + API /api/analyze
├── web/
│   └── index.html       # หน้าเว็บ Interactive (SVG Transfer + Self-Bias + Preset J1-J6)
├── tests/
│   ├── __init__.py
│   ├── test_jfet_model.py
│   ├── test_self_bias.py
│   ├── test_plotting.py
│   ├── test_cli.py
│   └── test_web.py
├── docs/
│   ├── ideas.md         # แนวคิดเริ่มต้น + AI Review decisions
│   ├── design.md        # สถาปัตยกรรม, Data Flow, Acceptance Criteria
│   ├── validation.md    # ตารางเทียบผลจริง J1-J6 กับการคำนวณมือ
│   └── superpowers/plans/
│       └── 2026-12-15-jfet-analyzer.md
└── outputs/
    └── transfer_curve.png
```

## หน้าเว็บ Interactive (Web UI)

สามารถเปิดไฟล์ `web/index.html` ในเบราว์เซอร์ได้โดยตรง (ทำงานแบบ standalone ไม่ต้องใช้ library ภายนอก) หรือเปิดผ่านเว็บเซิร์ฟเวอร์ในตัวของ Python:

```powershell
.\.venv\Scripts\python.exe -m src.web
```

จากนั้นเปิดเบราว์เซอร์ไปที่ `http://127.0.0.1:8050/`

## การรันชุดทดสอบ

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

## Out of Scope

- AC analysis, ความถี่, capacitance, small-signal model
- JFET ชนิด p-channel, MOSFET, BJT
- วงจรไบแอสแบบ Fixed Bias หรือ Voltage Divider Bias
- SPICE/ngspice, ผลกระทบของอุณหภูมิ
