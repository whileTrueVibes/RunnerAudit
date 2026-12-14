# สมุดบันทึกการตัดสินใจ (`docs/DECISIONS.md`)

สมุดบันทึกการตัดสินใจหลักของโปรเจกต์ RunnerGuard (เพิ่มแถวใหม่ที่ท้ายตารางเท่านั้น ห้ามแก้ไขหรือลบแถวเดิม)

| วันที่ | เรื่อง | ตัดสินใจอะไร | เพราะอะไร | หลักฐาน | ผลลัพธ์ |
|---|---|---|---|---|---|
| 2026-12-14 | ADR-001 Runtime Dependencies | ใช้ Python 3.12 stdlib ล้วนเป็น runtime (0 external deps) และแยก ruff/mypy/pytest ไว้เฉพาะ dev | ลดความเสี่ยง supply-chain และ license Apache-2.0, สตาร์ตไวต่ำกว่า 50ms, stdlib ครอบคลุม CLI 3 คำสั่งครบแล้ว | docs/ARCHITECTURE.md ข้อ 2 | รอยืนยัน |
| 2026-12-14 | ADR-002 Pipeline และขอบเขตความลับ | ใช้ 5-stage linear pipeline พร้อม allowlist extraction ที่ normalizer แล้วทิ้ง raw TOML ทันที | ป้องกันความลับใน config.toml (token, environment, cache keys) หลุดเข้า rule engine หรือรายงานโดยโครงสร้าง | docs/ARCHITECTURE.md ข้อ 2, 5 | ใช้งานอยู่ |
| 2026-12-14 | ADR-003 รูปแบบ Rule Catalogue | เขียนกฎ RG001-RG010 เป็น pure Python functions พร้อม RuleMetadata dataclass แทน YAML DSL | ตรวจชนิดข้อมูลด้วย mypy ได้เต็มที่ ไม่มี parser dependency เพิ่ม และเหมาะกับกฎที่ต้อง parse volume path ซับซ้อน | docs/ARCHITECTURE.md ข้อ 2, 6 | ใช้งานอยู่ |
| 2026-12-14 | ADR-004 โครงสร้างแพ็กเกจและ Storage | ทำเป็น stateless CLI ไม่มีฐานข้อมูล ใช้โครงสร้าง src/ layout กับ pyproject.toml (PEP 621) | ตรงข้อกำหนด offline/read-only และป้องกันการ import โค้ดผิดตำแหน่งระหว่างรัน test | docs/ARCHITECTURE.md ข้อ 2, 6 | ใช้งานอยู่ |
| 2026-12-14 | ADR-005 Fail-Closed และความปลอดภัยไฟล์ผลลัพธ์ | คืน exit code 2 เมื่อมี runner malformed, เก็บเฉพาะ basename+sha256, ห้ามเขียนทับไฟล์ต้นทาง, ต้องใช้ flag overwrite และตั้งสิทธิ์ 0600 บน POSIX | ป้องกัน silent pass ใน CI, ป้องกันรั่ว OS username/PII และรักษาเงื่อนไข read-only ต่อ config.toml | docs/intake/prd-review.md ข้อ 7 | ใช้งานอยู่ |
| 2026-12-14 | ยืนยัน ADR-001 Runtime Dependencies | ยืนยันใช้ Python 3.12 stdlib ล้วน (0 runtime deps) ตามข้อ 1.A | เจ้าของยืนยันตัวเลือก A เพื่อความเร็วและความปลอดภัย supply-chain | docs/ARCHITECTURE.md ข้อ 9 | ใช้งานอยู่ |
| 2026-12-14 | ADR-006 Python Dev/Build Toolchain | ใช้ uv + hatchling + ruff + mypy + pytest สำหรับ build และ quality gate | เร็ว มาตรฐาน Python ยุคใหม่ และรองรับ pyproject.toml (PEP 621) ชัดเจน | docs/ARCHITECTURE.md ข้อ 9 | ใช้งานอยู่ |
| 2026-12-14 | ADR-007 ตำแหน่งไฟล์ JSON Schema | ฝัง report-v1.schema.json ในแพ็กเกจ src/runnerguard/schemas/ | ให้ผู้ใช้และ test validate รายงานแบบ offline ได้ทันทีโดยไม่ต้องพึ่ง repo | docs/ARCHITECTURE.md ข้อ 6, 9 | ใช้งานอยู่ |
| 2026-12-14 | setup โครงสร้างโปรเจกต์และรั้วกันพลาด | ตั้ง Python 3.12+ (uv/hatchling), AGENTS.md, scripts/verify.py, git hooks และ CI workflow สำหรับ RunnerGuard | ปิดช่องโหว่พื้นฐานก่อนเริ่มเขียนฟีเจอร์และกำหนดกติกาบังคับอัตโนมัติ | pyproject.toml, AGENTS.md, .github/workflows/ci-security.yml | ใช้งานอยู่ |