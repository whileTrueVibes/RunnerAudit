# RunnerGuard

เครื่องมือ CLI (โปรแกรมสั่งงานผ่านบรรทัดคำสั่ง) แบบ local-first และ read-only สำหรับตรวจสอบความปลอดภัยของไฟล์ตั้งค่า GitLab Runner (`config.toml`) เฉพาะ Docker Executor

## เกี่ยวกับเจ้าของโปรเจกต์ (อ่านก่อนทำงาน)

- เจ้าของอ่านโค้ดไม่ได้ และตรวจโค้ดเองไม่ได้ ทุกงานที่ส่งมอบต้องมาพร้อมหลักฐานที่คนไม่เขียนโค้ดตรวจได้: ผลรันคำสั่ง, test ที่ผ่าน พร้อมระดับความมั่นใจ 1–5
- อธิบายผลงานเป็นภาษาไทยแบบบ้านๆ เมื่อใช้คำศัพท์เทคนิคให้ใส่คำอธิบายสั้นๆ ในวงเล็บในครั้งแรกที่ใช้
- ถ้าไม่แน่ใจให้ถาม อย่าเดา และอย่าทำงานเกินกว่าที่โจทย์กำหนด
- โหมดรายงาน: `report_mode: plain` (เปลี่ยนเป็น `report_mode: dev` ได้หากต้องการรายงานกระชับ ~8–10 บรรทัด โดยยังคงหลักฐาน 1–5 และกฎความปลอดภัยครบ)
- ทำงานตามลำดับขั้นของ skill `tstack-sdlc` (`setup`, `specify`, `plan`, `implement`, `review`, `qa`, `release`, `operate`, `maintain`, `hotfix`)

## Stack (ห้ามเปลี่ยนเอง ถ้าจะเปลี่ยนต้องถามก่อน)

- Python `3.12+` ใช้ไลบรารีมาตรฐาน (`stdlib`: `argparse`, `tomllib`, `dataclasses`) เป็น runtime ล้วน (0 external runtime dependencies)
- แพ็กเกจและสภาพแวดล้อม dev: `uv` + `hatchling` (`pyproject.toml`, `src/` layout)
- ตรวจคุณภาพและทดสอบ: `ruff` (รวมกฎความปลอดภัย `S`) + `mypy --strict` + `pytest` + `pip-audit`
- ไม่มีฐานข้อมูล, ไม่มี web UI, ไม่เชื่อมต่อเครือข่ายหรือ Docker daemon, สัญญาอนุญาต Apache License 2.0

## คำสั่ง

- `verify`: `uv run python scripts/verify.py` (`ruff check` + `ruff format --check` + `mypy --strict` + `pytest` ต้องรันให้ผ่านก่อนบอกว่างานเสร็จทุกครั้ง)
- `audit`: `uv run pip-audit` (ตรวจช่องโหว่ของ dependency)
- `e2e`: `uv run pytest tests/integration` *(รอสร้างชุดทดสอบ integration ใน spec 001)*
- `db:migrate`: ไม่มี (เป็น stateless CLI ไม่มีฐานข้อมูล)

## เส้นแบ่งความปลอดภัยข้อมูลลับ (Secret & Allowlist Boundary)

- จุดเดียวที่แตะข้อความหรือ dictionary ดิบจาก `config.toml` ได้คือ `src/runnerguard/config/loader.py` และ `src/runnerguard/config/normalizer.py` (Allowlist Extraction Boundary — ดึงเฉพาะ key ที่กฎต้องใช้แล้วทิ้ง raw TOML dict ทันที)
- โมดูลอื่นทั้งหมด (`engine/`, `rules/`, `reporters/`, `cli.py`) ต้องรับเฉพาะ frozen dataclass ที่คัดกรองแล้วเท่านั้น เพื่อไม่ให้ความลับ (`token`, `environment`, cache keys) หลุดออกไปในรายงานหรือ error

## กติกาเด็ดขาด

กติกาที่เป็นตัวหนังสือคือชั้นที่อ่อนที่สุด เพราะไม่มีอะไรพังเมื่อ agent ข้ามมันไป ตารางนี้จึงบอกด้วยว่ากติกาแต่ละข้อมีอะไรบังคับ คอลัมน์ขวาต้องตรงความจริงเสมอ `/tstack-sdlc correct` เป็นผู้ปรับปรุงตารางนี้ และกติกาที่ยังไม่มีตัวบังคับคือกติกาที่คุณอาจเผลอข้ามโดยไม่มีใครรู้

### กระบวนการ

| กติกา | บังคับด้วยอะไร |
|---|---|
| ทำงานตาม `spec.md`, `plan.md`, `tasks.md` เท่านั้น งานนอกแผนต้องหยุดถามก่อน | `/tstack-sdlc review` เทียบกับ spec ทุกเกณฑ์ (บันทึกใน `review.md`) |
| ทำทีละงาน แต่ละงานมี test และ `uv run python scripts/verify.py` เขียวก่อน commit | `.githooks/pre-push` และ `.github/workflows/ci-security.yml` |
| ทำงานบน branch `feat/...` หรือ `fix/...` ห้าม push ตรงเข้า `main` | `.githooks/pre-push` (และ GitHub branch protection เมื่อตั้งค่าบน repo แล้ว) |
| ห้าม merge หรือ deploy/publish เอง ให้รอเจ้าของพิมพ์ "ยืนยัน" | ยังไม่มีตัวบังคับ คุณต้องจำเอง |
| ห้าม commit ด้วย `--no-verify` และห้ามแก้ git hooks | ยังไม่มีตัวบังคับ ตรวจย้อนหลังใน `/tstack-sdlc review` |
| พัง 2 ครั้งด้วยสมมติฐานเดียวกัน ให้ทดสอบสมมติฐานก่อน พัง 3 ครั้งให้หยุดแล้วรายงาน | ยังไม่มีตัวบังคับ (เป็นวิจารณญาณ) |

### ความถูกต้อง (ห้ามทำเพื่อให้ผ่าน)

| กติกา | บังคับด้วยอะไร |
|---|---|
| ห้ามแก้หรือลบ test ให้ผ่าน ถ้า test ขัดกับ spec ให้หยุดถาม | `/tstack-sdlc review` ดู diff ของไฟล์ test ทุกครั้ง |
| ห้ามใช้ `Any`, `# type: ignore`, `# noqa` โดยไม่มีเหตุผลและคำอนุญาต | `mypy --strict` + `disallow_any_explicit = true` ใน `pyproject.toml` และ `/tstack-sdlc review` |
| ห้ามเพิ่ม dependency ใหม่ (ทั้ง runtime และ dev) หรืออัปเกรด major version เอง | `uv sync --frozen` ใน CI, `pyproject.toml`, และ `/tstack-sdlc review` |
| ห้ามปิดหรือลดความเข้มของ `ruff`, `mypy`, `pytest` หรือ CI security scans | `/tstack-sdlc review` ดู diff ของ `pyproject.toml` และ `.github/workflows/` ทุกครั้ง |

### ความเรียบง่าย

| กติกา | บังคับด้วยอะไร |
|---|---|
| ก่อนเขียนโค้ด ให้เลือกขั้นแรกที่ใช้ได้จริงจากบันได: ของที่มีใน repo → Python stdlib → ค่อยเขียนใหม่ และไม่เพิ่มชั้นของโค้ดหรือ abstraction เกินจำเป็น | `/tstack-sdlc review` ระดับ "ควรแก้": ความซับซ้อนที่ไม่จำเป็น |
| ห้ามเพิ่ม runtime dependency ภายนอก (ต้องเป็น 0 runtime deps ตาม ADR-001) | `dependencies = []` ใน `pyproject.toml` และ `/tstack-sdlc review` |
| ห้ามตัดเพื่อความสั้น: การตรวจขอบเขตไฟล์ untrusted input, redaction, error handling | `/tstack-sdlc review` และ unit/integration tests |
| ทางลัดที่รับไว้ ต้องมีคอมเมนต์ `# shortcut: <ขีดจำกัด>, <เมื่อไหร่ค่อยอัปเกรด>` ในโค้ด และแถวใน `docs/DECISIONS.md` | ตอน release ค้นหาคำว่า `shortcut:` ทั้ง repo |
| ก่อนเพิ่มของใหม่ ให้ลบหรือรวมของเดิมก่อน ไม่ทิ้งโค้ดที่ไม่มีใครใช้ | `ruff` (F401/F841) และ `/tstack-sdlc review` |

### ความปลอดภัย (Local-First CLI)

| กติกา | บังคับด้วยอะไร |
|---|---|
| อ่าน `config.toml` แบบ read-only เสมอ ห้ามแก้ไขไฟล์ต้นทาง และห้าม `--output` ชี้ทับไฟล์ `--config` | ยังไม่มีตัวบังคับอัตโนมัติในขั้น setup (ต้องบังคับด้วย integration test ใน spec 001) |
| ปฏิเสธไฟล์พิเศษ (directory/FIFO/device) และไฟล์ใหญ่กว่า `5 MB` ก่อนอ่านทั้งหมด | ยังไม่มีตัวบังคับอัตโนมัติในขั้น setup (ต้องบังคับด้วย unit test ใน spec 001) |
| ห้ามเรียกเครือข่าย, telemetry, `subprocess` หรือ Docker command ระหว่างการสแกน (อนุญาต `subprocess` เฉพาะใน `scripts/`) | กฎ `ruff` (`S603` ปิดเฉพาะ `scripts/**` ไม่ได้เปิดใน `src/`) และ test ใน spec 001 |
| ห้ามพิมพ์ค่าความลับ (`token`, `environment`, cache keys) หรือ raw config line ใน terminal, JSON, หรือ error | ยังไม่มีตัวบังคับอัตโนมัติในขั้น setup (ต้องบังคับด้วย zero-leak test ใน spec 001) |
| คีย์และรหัสผ่านทดสอบจริงห้าม commit ลง repo (ใช้เฉพาะค่าปลอมใน test fixtures เท่านั้น) | `gitleaks` ใน `.githooks/pre-commit`, `.github/workflows/ci-security.yml` และ `.gitignore` |

### การแก้บั๊ก

| กติกา | บังคับด้วยอะไร |
|---|---|
| แก้ที่จุดแรกที่ระบบเริ่มผิด ห้ามกลืน error (`except Exception: pass`) หรือใส่ค่า default เพื่อกลบอาการ | test ที่ทำให้บั๊กเกิดซ้ำได้ก่อนแก้ (`/tstack-sdlc hotfix`) |
| เจอความผิดแบบหนึ่ง ให้แก้ทุกจุดที่ผิดแบบเดียวกัน | จดใน `docs/INCIDENTS.md` ว่าตรวจครบทุกจุดแล้ว |

### การรายงานเมื่อเสร็จ

รายงานตามรูปแบบใน `skills/tstack-sdlc/references/report-format.md` เสมอ (โหมด `plain`): เปิดด้วยสิ่งที่รอเจ้าของ, สิ่งที่ผู้ใช้เห็น, ผลต่อข้อมูลและความปลอดภัย, หลักฐานพร้อมระดับความมั่นใจ, สิ่งที่ยังไม่ได้ตรวจ, สิ่งที่รอเจ้าของตัดสินใจ, แผงนำทาง GPS ท้ายขั้น

## โครงไฟล์

- `src/runnerguard/`: ซอร์สโค้ดแพ็กเกจ (`cli.py`, `config/`, `engine/`, `rules/`, `reporters/`, `schemas/`)
- `tests/unit/` และ `tests/integration/`: ชุดทดสอบและ fixtures (`tests/fixtures/`)
- `scripts/verify.py`: สคริปต์ตรวจคุณภาพรวมทุกด่าน
- `docs/`: เอกสารโครงการทั้งหมด (อ้างอิงตาม `doc-map`)

## เอกสาร (Canonical paths ตาม `skills/tstack-sdlc/references/doc-map.md`)

- `docs/intake/prd.md` และ `docs/intake/prd-review.md`: ต้นฉบับ PRD (ห้ามแก้) และผลรีวิว/คำตอบช่วงรับงาน
- `docs/ROADMAP.md`: แผนที่ลำดับ spec จาก PRD (Walking Skeleton + Spike)
- `docs/ARCHITECTURE.md`: แผนที่ระบบแบบภาษาบ้านๆ
- `docs/DATA.md`: ข้อมูลที่ผ่านเข้า-ออก สิทธิ์ และข้อกำหนด PDPA
- `docs/DECISIONS.md`: สมุดบันทึกว่าตัดสินใจอะไร เพราะอะไร และทะเบียน `shortcut:`
- `docs/RUNBOOK.md`: คู่มือปฏิบัติการ เหตุฉุกเฉิน และขั้นตอน yank/rollback รุ่น PyPI
- `docs/RETRO.md`: สรุปย้อนหลังท้าย spec และตัวเลขรายเดือน
- `docs/INCIDENTS.md` (ดัชนีสรุป) + `docs/incidents/YYYY-MM-DD-<slug>.md` (postmortem ฉบับเต็ม)
- `docs/specs/<NNN-ชื่อ>/`: `spec.md`, `plan.md`, `tasks.md`, และผลตรวจ `review.md` กับ `qa.md`
- `CHANGELOG.md`: ประวัติการเปลี่ยนแปลงแบบภาษาบ้านๆ
