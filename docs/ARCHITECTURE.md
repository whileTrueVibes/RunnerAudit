# System Architecture — RunnerGuard

- **Project Tier:** **Tier 2 (Production)** — Open-source local-first CLI security auditor ปล่อยใช้งานจริง (v0.1.0) อ่านไฟล์ `config.toml` จริงที่มี secrets/PII ปะปน (อ้างอิง `docs/intake/prd-review.md`)
- **Sources:** `docs/intake/prd.md`, `docs/intake/prd-review.md` (Confirmed 2026-12-14)
- **Target Scope:** GitLab Runner `17.x–19.x` (อ้างอิงหลัก `19.6`), เฉพาะ `executor = "docker"` และส่วน `[[runners]]` / `[runners.docker]`

---

## 1. ข้อจำกัดและ NFR ที่กำหนดสถาปัตยกรรม (Constraints & NFRs)

- **Hard Constraints:** Python `3.12+` (ใช้ `tomllib` จาก stdlib), ข้ามแพลตฟอร์ม Windows/macOS/Linux, ลิขสิทธิ์ `Apache-2.0`, ทำงานแบบ local-only (ห้ามออกเครือข่าย/telemetry/รัน shell หรือ Docker daemon), Read-only ต่อไฟล์อินพุต, ทีมพัฒนา 1 คน (แผนเบื้องต้น ~8 วัน).
- **Security & Privacy NFRs:** ถือ `config.toml` เป็น untrusted input, ขนาดไฟล์สูงสุด `5 MB`, รับเฉพาะ regular file, ห้ามรั่ว secrets (`token`, `environment`, cache keys) ใน terminal/JSON/error, `input file identifier` เก็บเฉพาะ `basename` + `sha256`, ห้ามเขียนทับ `--config`, ต้องใส่ `--overwrite` เพื่อเขียนทับไฟล์เดิม, ตั้งสิทธิ์ไฟล์ `0600` บน POSIX.
- **Reliability & Performance NFRs:** สแกนไฟล์ไม่เกิน `1 MB` ภายใน `< 1s`, output deterministic, แยก exception รายกฎ, Fail-closed คืน exit code `2` เมื่อมี runner malformed/`not_evaluated`, `--fail-on` (default `high`) ประเมินจาก findings ทั้งหมดเสมอไม่ว่า `--severity` จะกรองการแสดงผลอย่างไร.
- **Explicit Assumptions:** ชื่อแพ็กเกจ/CLI ยังใช้ชื่อชั่วคราว `runnerguard` รอยืนยันใน Spike 4; เครื่องมือ dev/CI (`ruff`, `mypy`, `pytest`) แยกไว้เฉพาะ dev dependencies.

---

## 2. ทางเลือกสถาปัตยกรรมและคำแนะนำ (Key Decisions & Trade-offs)

| ประเด็น | ทางเลือกที่พิจารณา | Trade-off หลัก | คำแนะนำ |
|---|---|---|---|
| **Runtime Dependencies (CLI & Terminal)** | **A:** Stdlib ล้วน (`argparse`, `tomllib`, `dataclasses`, thin ANSI helper) · **B:** `typer` + `rich` + `pydantic` · **C:** `click` + `pydantic` | A = 0 runtime deps, เปิดไว `<50ms`, ไม่มีปัญหา license/supply-chain แต่ตาราง terminal เรียบง่าย; B/C = UI สวยกว่าแต่ดึง ~15+ transitive deps เกินจำเป็นสำหรับ CLI 3 คำสั่ง | **เลือก A (Stdlib-only runtime)** |
| **โครงสร้างระบบและ Data Flow** | **A:** 5-Stage Linear Pipeline + Allowlist Extraction · **B:** ส่ง raw TOML dict ให้ทุกกฎแล้วค่อย redact ตอนพิมพ์ | A = ความลับไม่หลุดเข้า rule engine/reporter โดยโครงสร้าง (defense-in-depth); B = โค้ดสั้นกว่าเล็กน้อยแต่เสี่ยงรั่วใน error/evidence | **เลือก A (Linear Pipeline + Allowlist)** |
| **รูปแบบ Rule Catalogue** | **A:** Python-native typed rule functions + `RuleMetadata` dataclass · **B:** External YAML/JSON DSL + expression evaluator | A = ตรวจ type ด้วย `mypy` ได้เต็ม, ไม่มี parser dep เพิ่ม, เหมาะกับ 10 กฎที่ต้อง parse volume ซับซ้อน; B = over-engineered สำหรับ MVP | **เลือก A (Python-native typed rules)** |
| **Storage & Packaging** | **A:** Stateless (ไม่ใช้ DB) + `src/` layout + `pyproject.toml` (PEP 621) · **B:** Flat layout / SQLite cache | A = ตรง NFR offline/read-only และป้องกัน import ผิดระหว่าง test; B = เพิ่ม state ที่ไม่จำเป็น | **เลือก A (Stateless + `src/` layout)** |

---

## 3. ภาพรวมโมดูลและขอบเขตความรับผิดชอบ (Module Overview)

```mermaid
flowchart LR
  Input["config.toml (Read-Only)"] --> Loader["config.loader (File Guard + tomllib)"]
  Loader --> Normalizer["config.normalizer (Allowlist Extraction)"]
  Normalizer --> Engine["engine.scanner (Rule Runner)"]
  Rules["rules/* (RG001-RG010 Pure Rules)"] --> Engine
  Engine --> Reporters["reporters/* (Terminal / JSON)"]
  Reporters --> Out["stdout / --output + Exit Code (0/1/2/3)"]
```

- `cli.py`: Parse args (`scan`, `rules list`, `version`), จัดการ `stdout`/`stderr`, ป้องกันการเขียนทับ `--config`/ไฟล์เดิม, และแปลงผลเป็น exit code (`0`/`1`/`2`/`3`).
- `config/loader.py`: ตรวจ regular file + ขีดจำกัด `5 MB`, คำนวณ `sha256`, และ parse TOML ด้วย `tomllib` พร้อมห่อ `TOMLDecodeError` ไม่ให้พิมพ์เนื้อหาบรรทัดดิบ.
- `config/normalizer.py`: คัดแยกเฉพาะ `[[runners]]` และ key ที่อนุญาตใน `[runners.docker]` เป็น frozen dataclass แล้วทิ้ง raw dict ทันที; แยกสถานะ `docker` / `skipped` / `malformed`.
- `config/models.py`: นิยาม immutable domain entities และ typed errors.
- `rules/`: กฎ RG001–RG010 แบบ pure function + `volume_parser.py` (cross-platform Docker volume parser) + versioned rule registry.
- `engine/scanner.py`: รันกฎทั้งหมดกับ runner ที่เข้าเงื่อนไข, isolate exception รายกฎ, เรียงลำดับผลแบบ deterministic, และสรุปยอดตาม severity.
- `reporters/`: แสดงผล Terminal (อ่านได้โดยไม่พึ่งสี, รองรับ `--no-color`/`--quiet`) และ JSON report ตาม schema versioned.

---

## 4. Entity หลักระดับโปรเจกต์ (Core Entities)

```mermaid
erDiagram
  NORMALIZED_CONFIG ||--|| INPUT_META : "describes"
  NORMALIZED_CONFIG ||--o{ RUNNER_ENTRY : "contains"
  RUNNER_ENTRY ||--o| DOCKER_CONFIG : "has_allowlisted"
  SCAN_REPORT ||--|| INPUT_META : "references"
  SCAN_REPORT ||--o{ FINDING : "reports"
  SCAN_REPORT ||--o{ DIAGNOSTIC : "records_not_evaluated"
  RULE_METADATA ||--o{ FINDING : "defines"
```

- **`InputMeta`**: `basename`, `sha256`, `size_bytes` (ไม่เก็บ absolute path หรือเนื้อหาไฟล์).
- **`RunnerEntry`**: `index`, `safe_label`, `status` (`docker` | `skipped` | `malformed`), `skip_or_error_reason`, และ `DockerConfig` (allowlisted keys เท่านั้น).
- **`RuleMetadata`**: `rule_id`, `title`, `default_severity` (`critical` | `high` | `warning` | `info`), `certainty` (`definite` | `contextual`), `remediation`, `references`.
- **`Finding`**: ผลตรวจ 1 รายการ ผูก `rule_id`, `runner_label`, `config_key`, `severity`, `certainty`, `evidence` (redacted), `remediation`.
- **`Diagnostic` (`not_evaluated`)**: รายการ runner หรือค่าที่ไม่รู้จัก/ผิดชนิดข้อมูล เพื่อให้รายงานโปร่งใสและคืน exit code `2` แบบ fail-closed.
- **`ScanReport`**: ผลสแกนสุดท้ายที่ deterministic รวม `tool_version`, `rules_version`, `schema_version`, `scan_timestamp_utc`, summary counts, `findings`, `skipped_runners`, และ `not_evaluated`.

---

## 5. Security, Auth, Error Handling & Logging Baseline (Tier 2)

- **Auth & OS Permission Boundary:** ไม่มี auth/session/RBAC/network (offline CLI); เคารพสิทธิ์ไฟล์ของ OS, ไม่ยกระดับสิทธิ์, ห้ามเรียก `subprocess`/`os.system`/socket ระหว่าง scan (บังคับตรวจด้วย unit test).
- **Secrets, Untrusted Input & PDPA Baseline:**
  - ปฏิเสธ non-regular file (directory, FIFO, device) และไฟล์ใหญ่กว่า `5 MB` ก่อนอ่านเข้าหน่วยความจำ.
  - **Allowlist Extraction Boundary:** โมดูลหลัง `config/normalizer.py` จะไม่เห็น `token`, `environment`, cache credentials หรือ raw TOML dict; `TOMLDecodeError` แสดงเฉพาะตำแหน่งบรรทัด/คอลัมน์โดยไม่พิมพ์ข้อความในไฟล์.
  - **PDPA / Redaction:** เก็บ `basename` + `sha256` แทน path เต็ม (กันรั่ว OS username), sanitize `runner.name` (fallback เป็น `runner[i]` เมื่อดูคล้าย secret/URL/email), และระบุคำแนะนำเรื่องลบ CI artifacts / ห้ามแนบ `config.toml` จริงใน `docs/security-model.md`.
  - **Output File Guard:** Resolve symlink (`Path.resolve()`) ห้ามเขียนทับ `--config`, ปฏิเสธการเขียนทับไฟล์ที่มีอยู่แล้วเว้นแต่ส่ง `--overwrite`, และตั้งสิทธิ์ไฟล์ `0600` บน POSIX.
- **Error Handling & Audit Trail:**
  - Exit codes: `0` = สแกนสำเร็จต่ำกว่า `--fail-on` (รวม 0 Docker runners พร้อมคำเตือน), `1` = พบ finding `>= --fail-on`, `2` = input/TOML/usage error หรือมี runner malformed/`not_evaluated`, `3` = internal scanner error.
  - แยก stream ชัดเจน: รายงานหลัก (`terminal`/`json`) ออก `stdout`, ข้อผิดพลาดและ diagnostic ของระบบออก `stderr`; JSON report มี `tool_version`, `rules_version`, `schema_version`, และ `scan_timestamp_utc` (ISO-8601) เพื่อ audit ย้อนหลัง.

---

## 6. โครงโฟลเดอร์และ Conventions (Folder Structure & Conventions)

```text
pyproject.toml
src/runnerguard/
  __init__.py
  cli.py
  config/         # loader.py, normalizer.py, models.py
  engine/         # scanner.py, severity.py, exit_codes.py
  rules/          # base.py, registry.py, volume_parser.py, docker_executor.py
  reporters/      # terminal.py, json_report.py
  schemas/        # report-v1.schema.json
tests/
  fixtures/       # safe/, vulnerable/, malformed/, mixed/
  unit/
  integration/
docs/
  ARCHITECTURE.md
  DECISIONS.md
  security-model.md
  supported-versions.md
  rules/          # RG001.md .. RG010.md
```

**Conventions บังคับ:**
1. **Strict Secret Boundary:** มีเฉพาะ `config/loader.py` และ `config/normalizer.py` ที่แตะ raw TOML dict ได้; ส่วนอื่นรับเฉพาะ frozen dataclass.
2. **Pure Deterministic Rules:** ทุกกฎต้องไร้ side effects และเรียง findings ตาม `(severity_rank, rule_id, runner_index, config_key)` เสมอ.
3. **Static Quality Gate:** ใช้ Python `3.12+` type hints ครบ (`mypy --strict`), lint/format ด้วย `ruff`, ห้ามใส่ ignore โดยไม่ระบุเหตุผล.
4. **Invariants in Tests:** ทุก PR ต้องมี test ยืนยันว่า SHA-256 ของไฟล์อินพุตไม่เปลี่ยน, ไม่มีการเรียก network/subprocess, และไม่มี secret รั่วในทุกโหมด error.
5. **Rule-to-Doc Parity:** กฎทุกตัวใน registry ต้องมี positive/negative fixtures และไฟล์อธิบายใน `docs/rules/`.

---

## 7. สรุป ADR ที่บันทึกใน `docs/DECISIONS.md`

บันทึกการตัดสินใจหลัก 5 รายการลงในตารางกลาง [docs/DECISIONS.md](DECISIONS.md):
- **ADR-001 (2026-12-14):** Runtime แบบ Stdlib-only (Python `3.12+`, 0 external runtime deps; แยก `ruff`/`mypy`/`pytest` ไว้ dev-only).
- **ADR-002 (2026-12-14):** 5-Stage Linear Pipeline พร้อม Allowlist Extraction ที่ `normalizer` เพื่อกันความลับรั่วโดยโครงสร้าง.
- **ADR-003 (2026-12-14):** กฎความปลอดภัยแบบ Python-native typed functions + `RuleMetadata` แทน YAML DSL.
- **ADR-004 (2026-12-14):** Stateless CLI (ไม่ใช้ DB) ด้วยโครงสร้าง `src/` layout + `pyproject.toml`.
- **ADR-005 (2026-12-14):** Fail-closed (`exit 2`) เมื่อมี runner malformed, เก็บ `basename`+`sha256`, และล็อก output safety (`--overwrite` + ห้ามทับ `--config` + `0600`).
- **ADR-006 (2026-12-14):** Python Dev/Build Toolchain ใช้ `uv` + `hatchling` + `ruff` + `mypy` + `pytest`.
- **ADR-007 (2026-12-14):** ฝัง `report-v1.schema.json` ใน `src/runnerguard/schemas/` เพื่อ validate offline และแจกจ่ายพร้อมแพ็กเกจ.

---

## 8. ความเสี่ยงทางเทคนิคและ Spike (Technical Risks & Spikes)

| Spike | ความเสี่ยงหลัก | งาน PoC / การตรวจสอบ | Timebox & Exit Criteria |
|---|---|---|---|
| **Spike 1: GitLab Runner `19.6` Schema** | ชื่อ key (`pid` vs `pid_mode`), inheritance ของ `services_privileged`, `pull_policy` array, และ `allowed_privileged_*` คลาดเคลื่อน | ตรวจ `common/config.go` ของ `gitlab-org/gitlab-runner` รุ่น `19.6` และเอกสารทางการ | `0.5–1 วัน` — ได้ตาราง mapping ครบ RG001–RG010 พร้อมลิงก์อ้างอิงโค้ดจริง |
| **Spike 2: Cross-Platform Volume Parser** | `volumes` มีทั้ง anonymous, named, Linux/Windows drive path (`C:\...`), options (`:ro,Z`), path traversal | สร้าง prototype `volume_parser.py` พร้อม path normalization (ไม่ใช้ Docker daemon) | `0.5 วัน` — unit test ผ่าน >= 20 กรณีขอบข้ามแพลตฟอร์ม |
| **Spike 3: Safe `tomllib` & Redaction** | `TOMLDecodeError` หรือ traceback อาจหลุดแสดงบรรทัดที่มี secret; special file/oversized ทำให้ค้าง | ทดสอบ `tomllib` บน Python 3.12 กับไฟล์พังที่มี secret และไฟล์พิเศษบน Windows/Linux | `0.5 วัน` — test ยืนยัน zero secret leak ใน `stdout`/`stderr`/JSON ทุกโหมด error |
| **Spike 4: Name / PyPI / Trademark** | ชื่อ `runnerguard` ซ้ำบน PyPI/GitHub หรือติด trademark จนต้อง rename ภายหลัง | ตรวจความว่างบน PyPI, GitHub, และฐานข้อมูลเครื่องหมายการค้าเบื้องต้น | `0.25 วัน` — ได้ชื่อโปรเจกต์/PyPI/CLI ที่ยืนยันว่าว่างพร้อมใช้ |

---

## 9. ข้อที่ยังไม่ชัดและขั้นถัดไป (Confirmed Decisions & Next Step)

คำถามด้านสถาปัตยกรรมทั้ง 3 ข้อได้รับการยืนยันครบแล้ว (2026-12-14):

1. **Runtime Dependencies (ADR-001):** **ยืนยัน A** — Python `3.12+` stdlib ล้วน (0 runtime deps)
2. **Python Dev/Build Toolchain (ADR-006):** **ยืนยัน A** — `uv` + `hatchling` + `ruff` + `mypy` + `pytest`
3. **ตำแหน่งไฟล์ JSON Schema (ADR-007):** **ยืนยัน A** — ฝัง `report-v1.schema.json` ใน `src/runnerguard/schemas/`

**Next Step:** สถาปัตยกรรมล็อกครบแล้ว — ขั้นถัดไปคือรัน **`/tstack-sdlc setup`** (ตั้งโครง Python repo, `AGENTS.md`, `ruff`/`mypy`/`pytest`, Gitleaks, CI; ข้าม `DESIGN.md` ส่วน Web UI เพราะเป็น CLI) แล้วต่อด้วย **`/tstack-roadmap`** เพื่อจัดลำดับ Spike 1–4 และ vertical-slice specs ใน `docs/ROADMAP.md`