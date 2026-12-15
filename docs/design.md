# design.md — jfet-analyzer (Lab 05)

> ENG29 2121 · Individual JFET Project · N-channel JFET, DC Transfer + Self-Bias
> รูปแบบการนำเสนอ: **Simple Plot** (Python CLI + matplotlib)

---

## 1. Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าที่วิเคราะห์ N-channel JFET แบบ DC ต้องคำนวณเส้นโค้ง Transfer
และหา Q-point ของวงจร Self-Bias ด้วยมือซ้ำ ๆ หลายกรณี ทำให้เสียเวลาและเสี่ยงต่อ
ความผิดพลาด 3 แบบ: (1) ใช้หน่วยผสมกัน (mA/A, kΩ/Ω) (2) ใช้สมการ Shockley
นอกขอบเขตที่ใช้ได้ และ (3) เลือกรากคำตอบที่ไม่อยู่ในช่วงฟิสิกส์

`jfet-analyzer` เป็นโปรแกรม Python แบบ CLI ที่รับพารามิเตอร์ของ JFET และวงจร
สร้างกราฟ Transfer Characteristic ที่มีหน่วยครบ และรายงาน Q-point พร้อมตรวจสอบ
เงื่อนไขของแบบจำลอง — ถ้าเงื่อนไขไม่ผ่านจะรายงาน **WARNING** ไม่ใช่คำตอบที่ดูถูกต้อง

## 2. Goals

- คำนวณ `I_D(V_GS)` ตามสมการ Shockley และสร้างกราฟ `I_D (mA)` vs `V_GS (V)`
- หา Q-point ของ Self-Bias ด้วย bisection และรายงาน `IDQ, VGSQ, VDSQ`
- ตรวจ Physical Region และแจ้ง Warning เมื่อแบบจำลองไม่ครอบคลุม
- ทุกค่ามีหน่วยกำกับ และรันซ้ำได้ด้วยคำสั่งเดียว

## 3. Non-goals (Out of Scope)

- AC analysis, ความถี่, capacitance, small-signal model
- JFET ชนิด p-channel, MOSFET, BJT
- Fixed Bias / Voltage Divider Bias (ใบงานกำหนดเฉพาะ Self-Bias)
- Web UI / GUI / Flask, SPICE/ngspice, การเชื่อมต่ออุปกรณ์จริง
- Temperature effects, การปรับ parameter ของอุปกรณ์จริง

## 4. Approaches ที่พิจารณา

| ทาง | ลักษณะ | ข้อดี | ข้อเสีย | เลือก |
|---|---|---|---|---|
| A | ไฟล์เดียว `jfet_analyzer.py` | สั้นที่สุด | ทดสอบแยกส่วนไม่ได้, ยากต่อการอธิบายว่าแต่ละโมดูลรับ/คืนอะไร | ✗ |
| **B** | แยกโมดูลตามหน้าที่ (`jfet_model.py`, `self_bias.py`, `plotting.py`, `cli.py`) | แยกความรับผิดชอบชัด, ทดสอบ Transfer กับ Self-Bias แยกกันได้, ตรงกับโครงสร้างที่ใบงานแนะนำ | ไฟล์มากขึ้นเล็กน้อย | **✓** |
| C | Python package เต็มรูปแบบ (`src/jfet/…` + `pyproject.toml` + console script) | ติดตั้ง/แจกจ่ายได้ | เกินความจำเป็นของ Lab 3 ชั่วโมง | ✗ |

**เหตุผลที่เลือก B:** ใบงานต้องการให้ชี้ได้ว่าฟังก์ชันใดคำนวณ Transfer และฟังก์ชันใด
คำนวณ Self-Bias รับค่าอะไรและส่งผลไปไหน — การแยกไฟล์ทำให้ขอบเขตนี้ชัด และยังคุม
ขนาดงานให้จบในคาบเดียวได้

## 5. Functional Requirements

| ID | Requirement | Input | Output |
|---|---|---|---|
| FR-01 | สร้างชุดข้อมูล Transfer Curve บนช่วง `VP ≤ VGS ≤ 0` | `IDSS` (mA), `VP` (V), `--points` | ลิสต์ `(VGS, ID)` จำนวน `points` จุด ตั้งแต่ `VP` ถึง `0` |
| FR-02 | คำนวณ `ID` ที่ `VGS` ใด ๆ ตาม Shockley | `IDSS`, `VP`, `VGS` | `ID` (mA) หรือสถานะ `CUTOFF` เมื่อ `VGS ≤ VP` |
| FR-03 | หา Q-point ของ Self-Bias | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS`, `VP` | `IDQ` (mA), `VGSQ` (V), `VDSQ` (V) |
| FR-04 | ตรวจ Operating Region และรายงานสถานะ | ผลจาก FR-03 | สถานะ `SATURATION` หรือ `MODEL_LIMIT` + ข้อความอธิบาย |
| FR-05 | พล็อตกราฟ `ID` vs `VGS` พร้อมหน่วย และบันทึกเป็น PNG | ผลจาก FR-01, `--out` | ไฟล์ PNG ที่มีชื่อแกน+หน่วย, ชื่อเรื่อง, และจุด Q-point |
| FR-06 | ตรวจสอบอินพุตและปฏิเสธค่าที่ผิดเงื่อนไข | ค่าจาก CLI ทั้งหมด | ข้อความ error ระบุค่าที่ผิด + exit code ≠ 0 (ไม่คำนวณต่อ) |

## 6. Non-functional Requirements

| ID | Requirement |
|---|---|
| NFR-01 | **หน่วยสอดคล้องทั้งระบบ**: กระแส mA, ความต้านทาน kΩ, แรงดัน V และใช้ `mA × kΩ = V` โดยไม่แปลงสลับหน่วยกลางทาง |
| NFR-02 | **ไม่แสดงผลสำเร็จเมื่ออินพุตผิด**: ค่าที่ผิดเงื่อนไขต้องหยุดด้วย error ที่บอกสาเหตุ ไม่คำนวณต่อด้วยค่าที่เดาเอา |
| NFR-03 | **ตรวจสอบย้อนกลับได้**: ทุกผลลัพธ์คำนวณจากสมการที่เขียนไว้ใน README และรันซ้ำได้ด้วยคำสั่งเดียว |
| NFR-04 | **ไม่ต้องพึ่งพา dependency เกินจำเป็น**: ใช้ Python standard library + `matplotlib` เท่านั้น |

## 7. Input / Output Contract

### 7.1 หน่วย (เลือก mA / kΩ / V ทั้งระบบ)

| ปริมาณ | หน่วย | สัญลักษณ์ในโค้ด |
|---|---|---|
| กระแส | mA | `*_ma` |
| ความต้านทาน | kΩ | `*_kohm` |
| แรงดัน | V | `*_v` |

> เอกลักษณ์ที่ใช้: `I(mA) × R(kΩ) = V(V)` — ไม่มีการแปลงเป็น A หรือ Ω ในโปรแกรม

### 7.2 อินพุต (CLI)

| Argument | หน่วย | Default | กติกาการตรวจ |
|---|---|---|---|
| `--idss` | mA | `8` | ต้อง `> 0` |
| `--vp` | V | `-4` | ต้อง `< 0` (ค่าบวก = error) |
| `--vdd` | V | `15` | ต้อง `> 0` |
| `--rd` | kΩ | `2` | ต้อง `≥ 0` |
| `--rs` | kΩ | `1` | ต้อง `> 0` |
| `--points` | จุด | `101` | จำนวนเต็ม `≥ 2` |
| `--out` | path | `outputs/transfer_curve.png` | สร้างโฟลเดอร์ให้ถ้าไม่มี |

### 7.3 เอาต์พุต

| ค่า | หน่วย | เงื่อนไข |
|---|---|---|
| `IDQ` | mA | ค่าที่สอดคล้องทั้ง Shockley และ `VGS = −ID·RS` |
| `VGSQ` | V | อยู่ในช่วง `VP ≤ VGSQ ≤ 0` เสมอ (รับประกันโดยวิธี bisection) |
| `VDSQ` | V | `VDD − IDQ(RD + RS)` |
| Status | – | `SATURATION` หรือ `MODEL_LIMIT` |
| `outputs/transfer_curve.png` | – | กราฟ `ID (mA)` vs `VGS (V)` |

### 7.4 สถานะที่โปรแกรมรายงาน

| สถานะ | เกิดเมื่อ | โปรแกรมทำอะไร |
|---|---|---|
| `CUTOFF` | `VGS ≤ VP` (ใช้กับ Transfer point, J2) | รายงาน `ID = 0` |
| `SATURATION` | `VDS ≥ VGS − VP` | รายงาน Q-point เป็นผลที่ใช้ได้ |
| `MODEL_LIMIT` | `VDS < VGS − VP` (J5) | **ยังแสดงตัวเลข** แต่มี WARNING ว่าแบบจำลองไม่ครอบคลุม ห้ามใช้เป็น Q-point |
| `INVALID_INPUT` | ค่าใดค่าหนึ่งผิดกติกา (J6) | ไม่คำนวณ, พิมพ์สาเหตุ, exit code `2` |

## 8. Acceptance Criteria

| ID | Input | Expected Behavior |
|---|---|---|
| AC-01 | `IDSS=8 mA, VP=−4 V, VGS=0` | `ID = 8.000 mA` (เท่ากับ `IDSS` พอดี) |
| AC-02 | `VGS = VP = −4 V` | `ID = 0` และสถานะ `CUTOFF` |
| AC-03 | `VGS = −2 V` | `ID = 8(1 − (−2)/(−4))² = 2.000 mA` |
| AC-04 | `VDD=15, RD=2, RS=1, IDSS=8, VP=−4` | `VGSQ = −2.000 V`, `IDQ = 2.000 mA`, `VDSQ = 9.000 V`, Status `SATURATION` (เพราะ `9 ≥ −2−(−4) = 2`) |
| AC-05 | เปลี่ยนเฉพาะ `VDD = 6 V` | `VDSQ = 0.000 V` ซึ่งไม่ผ่าน `VDS ≥ VGS − VP` → Status `MODEL_LIMIT` + WARNING |
| AC-06 | `--vp 4` | `INVALID_INPUT`, ข้อความระบุว่า `VP` ต้องติดลบ, exit code `2` |
| AC-07 | เรียก `id_shockley(8, -4, +1)` ตรง ๆ | raise error "VGS > 0 อยู่นอกขอบเขตของแบบจำลอง" |
| AC-08 | `--points 5` | ได้ข้อมูล 5 จุด ตั้งแต่ `VGS = VP` ถึง `VGS = 0` และมีไฟล์ PNG เกิดขึ้นจริง |

## 9. Architecture / Data Flow

```mermaid
flowchart LR
    A["CLI args<br/>argparse<br/>(mA, kΩ, V)"] --> B{"Validate<br/>ranges & signs"}
    B -- "ผิด" --> E["INVALID_INPUT<br/>stderr + exit 2"]
    B -- "ผ่าน" --> C["jfet_model.transfer_curve()<br/>ID = IDSS(1−VGS/VP)²"]
    B -- "ผ่าน" --> D["self_bias.solve_q_point()<br/>bisection บน VP..0"]
    C --> F["plotting.plot_curve()<br/>ID (mA) vs VGS (V)"]
    C --> G["จุด Q บนกราฟ"]
    D --> G
    D --> H{"Region check<br/>VDS ≥ VGS − VP"}
    H --> I["SATURATION"]
    H --> J["MODEL_LIMIT + WARNING"]
    F --> K["outputs/transfer_curve.png"]
    D --> L["รายงาน IDQ, VGSQ, VDSQ"]
```

### 9.1 หน้าที่ของแต่ละโมดูล

| โมดูล | หน้าที่ | Input → Output |
|---|---|---|
| `src/jfet_model.py` | สมการ Shockley และสร้างชุดข้อมูลเส้นโค้ง | `idss_ma, vp_v → ID` · `idss_ma, vp_v, points → (vgs_v[], id_ma[])` |
| `src/self_bias.py` | แก้สมการ Self-Bias ด้วย bisection และตรวจ Region | `vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v → QPoint(IDQ, VGSQ, VDSQ, status, message)` |
| `src/plotting.py` | วาดกราฟพร้อมหน่วยและจุด Q | `vgs_v[], id_ma[], qpoint, out_path → PNG` |
| `src/cli.py` | อ่าน argument, ตรวจสอบ, เรียกโมดูล, พิมพ์รายงาน | `argv → stdout + PNG + exit code` |

### 9.2 เหตุผลของวิธีแก้สมการ (Bisection)

ให้ `g(VGS) = ID(VGS) + VGS/RS` โดยต้องหา `g(VGS) = 0`

- ที่ `VGS = VP`: `g = 0 + VP/RS < 0` (เพราะ `VP < 0`)
- ที่ `VGS = 0`: `g = IDSS > 0`
- `g` เป็นฟังก์ชันเพิ่มแบบเอกพจน์บน `[VP, 0]` → **มีรากเดียว**

ดังนั้น bisection ให้คำตอบที่ไม่ต้องเลือกราก และรับประกันว่า `VP ≤ VGSQ ≤ 0` ตามที่ต้องการ

## 10. โครงสร้างไฟล์

```
jfet-analyzer/
├── README.md
├── .gitignore
├── src/
│   ├── jfet_model.py
│   ├── self_bias.py
│   ├── plotting.py
│   └── cli.py
├── tests/
│   └── test_jfet.py
├── docs/
│   ├── ideas.md
│   ├── design.md
│   └── validation.md
└── outputs/
    └── transfer_curve.png
```

## 11. Design Decision

**Design reviewed and approved by me.**

เหตุผลที่ผมอนุมัติโครงสร้างนี้:

1. แยก `jfet_model.py` (Transfer) ออกจาก `self_bias.py` (Q-point) ทำให้ทดสอบและอธิบาย
   ได้ทีละส่วน และตรงกับข้อกำหนดของใบงานที่ให้ตรวจ Transfer (J1–J3) แยกจาก Self-Bias (J4–J5)
2. ใช้ bisection แทนสูตรปิด เพราะพิสูจน์ได้ว่ามีรากเดียวบน `[VP, 0]` — ตอบคำถาม
   "รู้ได้อย่างไรว่าเป็น Physical Root" ด้วยเหตุผล ไม่ใช่การเดา
3. ล็อกหน่วย mA/kΩ/V ทั้งระบบตาม `mA × kΩ = V` ทำให้ค่าที่ป้อนและค่าที่แสดงตรงกัน
   โดยไม่ต้องแปลงหน่วยกลางทาง ซึ่งเป็นสาเหตุความผิดพลาดอันดับต้น ๆ
4. มี `MODEL_LIMIT` แยกจาก `SATURATION` เพื่อให้กรณี `VDD` ต่ำ (J5) รายงาน WARNING
   ตามที่ใบงานกำหนด ไม่ใช่แสดงผลสำเร็จปลอม

## 12. แผนการตรวจสอบ (Step 7)

`docs/validation.md` จะบันทึก J1, J3, J4, J5 (ขั้นต่ำ 4 cases) และเพิ่ม J2, J6
ในรูปแบบ `Input → Expected → Observed → PASS/FAIL` พร้อมการแทนค่าในสมการ
อย่างน้อย 1 กรณี Transfer และ 1 กรณี Self-Bias
