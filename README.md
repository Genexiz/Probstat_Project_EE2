# วิเคราะห์ค่า Ft ค่าไฟฟ้าไทย (Probability & Statistics Project)

Repo นี้เป็นโปรเจกต์วิชาความน่าจะเป็นและสถิติ ใช้วิเคราะห์ว่าค่า Ft ที่เรียกเก็บจริงสัมพันธ์กับต้นทุนพลังงาน (ราคา LNG, ราคาก๊าซใน Pool, อัตราแลกเปลี่ยน, สัดส่วนเชื้อเพลิงผลิตไฟฟ้า) และนโยบายตรึงค่า Ft ของรัฐอย่างไร ช่วงปี 2560–2569 (2017–2026)

## ผู้จัดทำ (วิศวกรรมไฟฟ้า)

| ชื่อ-นามสกุล | รหัสนักศึกษา |
|---|---|
| พฤษภา ลีปาน | 6832152021 |
| จิรพงศ์ ถาวรแก้ว | 6832026621 |
| ชณณ์รพรรษฐ์ เข็มเมือง | 6832037521 |

## โครงสร้าง Repo

```
analysis_ft.ipynb            Notebook วิเคราะห์หลัก (กราฟ, สหสัมพันธ์, การถดถอย)
data ค่าไฟ.xlsx               ข้อมูลตั้งต้น (มีไฟล์ _backup สำรองไว้)
data_raw/
  *.csv                      ชุดข้อมูลที่ทำความสะอาดแล้ว (Ft, LNG, สัดส่วนเชื้อเพลิง ฯลฯ)
  downloads/                 ไฟล์ดิบจาก EPPO, World Bank และ PDF ค่า Ft ของ กกพ.
  scripts/                   สคริปต์ Python สร้างชุดข้อมูล
  README.md                  คำอธิบายคอลัมน์และแหล่งข้อมูลโดยละเอียด
```

## วิธีใช้

1. ติดตั้ง Python 3 และไลบรารีที่ใช้

   ```powershell
   pip install pandas numpy matplotlib scipy statsmodels openpyxl xlrd pdfplumber jupyter
   ```

2. (ไม่จำเป็น) สร้างชุดข้อมูล CSV ใหม่จากไฟล์ดิบ — ไฟล์ CSV ที่สร้างไว้แล้วอยู่ใน `data_raw/` อยู่แล้ว

   ```powershell
   cd data_raw
   python -I scripts/build_datasets.py
   python -I scripts/build_ft_policy.py
   ```

3. เปิด Notebook แล้วรันทุก cell ตามลำดับ

   ```powershell
   jupyter notebook analysis_ft.ipynb
   ```

รายละเอียดความหมายของแต่ละคอลัมน์ แหล่งที่มา และข้อจำกัดของข้อมูล ดูได้ที่ [data_raw/README.md](data_raw/README.md)

## แหล่งข้อมูล

- สำนักงานคณะกรรมการกำกับกิจการพลังงาน (กกพ./ERC) — ค่า Ft และเอกสารการคำนวณ
- สำนักงานนโยบายและแผนพลังงาน (สนพ./EPPO) — ราคาก๊าซ/LNG, การผลิตไฟฟ้า, อัตราแลกเปลี่ยน
- World Bank Commodity Price Data (Pink Sheet)
