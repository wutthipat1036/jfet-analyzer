# JFET Analyzer

เครื่องมือวิเคราะห์วงจรไบแอส JFET (DC bias) — คำนวณจุดทำงาน (Q-point) จากค่า
อุปกรณ์ที่กรอก แล้วแสดงผลลัพธ์พร้อมสมการและแผนผังวงจร

## สถานะ

ยังเป็น repo เริ่มต้น (initial commit) — ยังไม่มีโค้ด

## แผนโครงสร้าง

```
jfet-analyzer/
├── app.py              # Flask routes + unit conversion
├── jfet_bias.py        # engineering logic (pure functions)
├── templates/          # Jinja2 templates
├── static/             # CSS / JS
├── tests/              # unittest
└── docs/               # validation, design notes
```

## ชนิดไบแอสที่วางแผนรองรับ

- Self-Bias (RG จากเกตลงกราวด์, RS ที่ซอร์ส)
- Fixed Bias (VGG ที่เกต, RS ที่ซอร์ส)
- Voltage Divider Bias (R1/R2 ที่เกต, RS ที่ซอร์ส)

## License

MIT
