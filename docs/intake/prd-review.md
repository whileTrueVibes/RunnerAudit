# PRD Technical Review — RunnerGuard (Draft v0.1)

- **Source PRD:** `docs/intake/prd.md` (copied unmodified from `RunnerGuard_PRD_v0.1.md`)
- **Review Date:** 2026-12-14
- **Project Tier:** **Tier 2 (Production)** — อ้างอิงเกณฑ์จาก `skills/tstack-sdlc/references/project-tier.md` เนื่องจากเป็นเครื่องมือ open-source CLI ที่ปล่อยใช้งานจริงสู่ผู้ใช้ภายนอก (v0.1.0) และอ่านไฟล์ `config.toml` จริงซึ่งมีความลับของโครงสร้างพื้นฐาน (`token`, credentials) และอาจมีข้อมูลส่วนบุคคล/ชื่อเครื่องปะปน (ไม่เข้าข่าย Tier 1 ต้นแบบ และไม่มีสัญญาส่งมอบ/การตรวจรับมาตรฐานระดับ Tier 3)
- **Review Status:** ยืนยันครบแล้ว (Confirmed on 2026-12-14 — พร้อมเข้าสู่ขั้น `tstack-software-architect`)

---

## 1. สรุปความเข้าใจตรงกัน (5-Line Summary)

1. **เป้าหมายและผู้ใช้หลัก:** สร้างเครื่องมือ CLI แบบ open-source และ local-first (`RunnerGuard`) สำหรับผู้ดูแลระบบ GitLab self-managed, DevOps/Platform และ Security Engineer เพื่อตรวจหาการตั้งค่าที่เสี่ยงใน GitLab Runner `config.toml` พร้อมคำอธิบายและแนวทางแก้ไขที่เข้าใจง่าย
2. **ความสามารถหลัก:** อ่านไฟล์ `config.toml` แบบ read-only, ระบุ runner ที่ใช้ `executor = "docker"`, ประเมินชุดกฎความปลอดภัยเริ่มต้น 10 กฎ (RG001–RG010), และสร้างรายงานทั้งแบบ terminal และ JSON พร้อม exit code สำหรับงาน CI
3. **ข้อจำกัดและแพลตฟอร์ม:** พัฒนาด้วย Python 3.12+ (ใช้ `tomllib` เป็นหลัก), ทำงานได้บน Windows/macOS/Linux, ไม่เชื่อมต่อ GitLab API/Docker daemon/เครือข่าย, ไม่มี telemetry, และใช้สัญญาอนุญาต Apache License 2.0
4. **ขอบเขตที่อยู่นอก MVP ชัดเจน:** ไม่ตรวจ executor อื่นนอกจาก Docker, ไม่ตรวจ `.gitlab-ci.yml`/repo/image/secrets/logs, ไม่แก้ไขไฟล์อัตโนมัติ, ไม่มี web UI/server, และไม่รับรองว่าผลสแกนสะอาดแปลว่าระบบปลอดภัย 100%
5. **นิยามความเสร็จและตัวชี้วัดหลัก:** ปล่อยรุ่น v0.1.0 ที่ติดตั้งซ้ำได้, กฎที่ปล่อยครบ 100% มีทั้ง positive/negative test, JSON ตรง schema, ไฟล์ต้นทางไม่ถูกแก้, CI ผ่านทุก PR, และได้ feedback จากผู้ใช้ภายนอกอย่างน้อย 3 รายโดยไม่มีข้อบกพร่องร้ายแรงด้าน parsing/redaction/reporting

---

## 2. จุดที่คลุมเครือ / ขัดแย้ง / ขาดหาย (Gaps & Conflicts by Impact)

### Blocker (ต้องตอบก่อนออกแบบระบบ)

1. **Schema และชื่อ key ของ GitLab Runner `config.toml` ยังไม่ตรงกัน / มีข้อสมมติฐานที่ขัดกับโครงสร้างจริง**
   - **อ้างอิง PRD:** Section 6 ("Global settings only where they materially affect..."), Section 8 (RG004 `pid = "host"`, RG008 `services_privileged = true`), Section 16 #1 & #4
   - **สิ่งที่คลุมเครือ/ขัดแย้ง:**
     - RG004 เขียนว่า `pid = "host"` แต่ใน GitLab Runner `DockerConfig` จริงต้องยืนยันว่า key ชื่อ `pid_mode` หรือ `pid` และไม่ได้กล่าวถึง namespace mode อื่นที่ความเสี่ยงใกล้เคียง (เช่น `ipc_mode = "host"`, `userns_mode = "host"`).
     - RG008 ยังไม่นิยามกรณีที่ `services_privileged` **ไม่ถูกตั้งค่า** แต่ `privileged = true` (ซึ่งใน GitLab Runner service containers จะสืบทอดสิทธิ์ privileged โดยอัตโนมัติ) รวมถึงวิธีจัดการเมื่อมี `allowed_privileged_images` / `allowed_privileged_services` ระบุอยู่ด้วย.
     - Section 16 #4 ถามเรื่อง "global and runner-specific Docker settings" แต่ใน GitLab Runner `config.toml` **ไม่มี** global `[docker]` section มีเพียง global setting ระดับ daemon (เช่น `concurrent`, `session_server`).
   - **ผลกระทบ:** กำหนด data model ของ normalizer และ logic ของ rule engine ไม่ได้ และเสี่ยงเกิด false positive/false negative ตั้งแต่รุ่นแรก.

2. **ระบบระดับความรุนแรง (Severity Scale) และการโต้ตอบระหว่าง `--severity` กับ `--fail-on` ยังไม่ลงตัว**
   - **อ้างอิง PRD:** FR-06 ("default failure threshold should be `high` or higher"), FR-07, Section 8 (`Critical`, `High`, `Warning`, `Informational`), Section 9 (`--severity`, `--fail-on`)
   - **สิ่งที่คลุมเครือ/ขัดแย้ง:**
     - Section 8 ใช้ 4 ระดับ (`Critical`, `High`, `Warning`, `Informational`) โดยไม่มี `Medium`/`Low` และบางกฎยังระบุ 2 ระดับ (RG003: `High or Critical`, RG010: `Informational / Warning`).
     - ยังไม่ได้กำหนดพฤติกรรมเมื่อ `--severity` (เกณฑ์แสดงผล) สูงกว่า `--fail-on` (เกณฑ์ exit code) เช่น สั่ง `--severity critical --fail-on high` — CLI จะซ่อน finding ระดับ `high` แต่คืน exit code `1` หรือไม่.
   - **ผลกระทบ:** ล็อก CLI contract และ JSON schema enum ไม่ได้ และอาจทำให้ CI pipeline ของผู้ใช้ตีความผลผิดพลาด.

3. **พฤติกรรม Exit Code และรูปแบบรายงานเมื่อพบ runner ผิดโครงสร้างบางส่วน หรือผล `not evaluated`**
   - **อ้างอิง PRD:** FR-02, FR-04, FR-05, FR-06, Section 8 ("Treat unknown values and unsupported syntax as `not evaluated`"), Section 11 Reliability ("One malformed runner entry must not silently cause the rest of the file to be reported as secure.")
   - **สิ่งที่คลุมเครือ/ขัดแย้ง:**
     - FR-06 มีเพียง exit code `0`, `1`, `2`, `3` แต่ไม่ระบุว่าหากไฟล์ TOML ถูกต้องตาม syntax แต่มี runner 1 ตัวที่ `executor` หายไป หรือ type ผิด (เช่น `privileged = "yes"`) ขณะที่อีก runner ปกติและไม่มี finding จะต้องคืน exit code อะไร (`0` หรือ `2`?).
     - หากไฟล์มี `[[runners]]` 0 รายการ หรือมีเฉพาะ non-Docker runners (0 scanned) ต้องคืน exit code อะไร?
     - FR-04 และ FR-05 ยังไม่มีโครงสร้าง/field สำหรับแสดงรายการ `not_evaluated` หรือ `runner_errors`.
   - **ผลกระทบ:** หากคืน `0` จะขัดกับ NFR เรื่องห้ามเงียบแล้วดูเหมือนปลอดภัย แต่หากคืน `2` ต้องกำหนดให้ชัดว่าจะยังสร้างรายงานของ runner ที่เหลือหรือไม่.

4. **เกณฑ์ตรวจจับของกฎหลัก RG002, RG003, RG006, RG009 ยังไม่เป็น deterministic specification**
   - **อ้างอิง PRD:** Section 8 (RG002, RG003, RG006, RG009 และ Rule design safeguards)
   - **สิ่งที่คลุมเครือ/ขัดแย้ง:**
     - **RG002 / RG003 (`volumes`):** ยังไม่มีรายการ sensitive host paths ของ v0.1.0, กติกาแยกระหว่าง bind mount กับ named/anonymous volume (เช่น `"/cache"`), การรองรับ Windows path ที่มี `:` (เช่น `C:\...`), และเงื่อนไขการลด severity จาก Critical → High เมื่อ mount แบบ `:ro`.
     - **RG006 (`cap_add`):** ยังไม่มีรายชื่อ Linux capabilities ที่ถือว่าอันตราย (เช่น `ALL`, `SYS_ADMIN`, `SYS_PTRACE`, `SYS_MODULE`, `NET_ADMIN`, `DAC_OVERRIDE`, `BPF` ฯลฯ), การ normalize prefix `CAP_` / case, และกรณีตั้ง `cap_drop = ["ALL"]` คู่กัน.
     - **RG009 (`user`):** ยังไม่ระบุค่าที่จะจับ (เช่น `"root"`, `"0"`, `"0:0"`, `"0:1000"`) และกรณีไม่ระบุ `user` ให้ข้ามเงียบ ๆ หรือขึ้น `not_evaluated`.
   - **ผลกระทบ:** ไม่สามารถเขียน detection logic และ positive/negative test fixtures ตาม Acceptance Criteria #3 ได้อย่างตรงกัน.

### High (กระทบ Scope / Timeline / Data Model)

5. **สัญญาการใช้งาน `--format` / `--output` และข้อกำหนด "path traversal" ที่ขัดกับธรรมชาติของ Local CLI**
   - **อ้างอิง PRD:** FR-05, FR-08, Section 9, Section 11 ("Protect against path traversal when writing reports")
   - **สิ่งที่คลุมเครือ/ขัดแย้ง:**
     - เมื่อใช้ `--format json` โดยไม่ระบุ `--output`: พิมพ์ JSON ออก `stdout` หรือ error? และถ้าใส่ `--output` โดยไม่ใส่ `--format json` ได้หรือไม่?
     - หากไฟล์ปลายทาง `--output` มีอยู่แล้ว ให้เขียนทับเลยหรือปฏิเสธ?
     - ข้อกำหนด "Protect against path traversal when writing reports" หากแปลแบบเว็บแอป (บล็อก `..` หรือ absolute path) จะทำให้คำสั่งปกติอย่าง `--output /tmp/report.json` หรือ `../reports/out.json` ใช้งานไม่ได้.
   - **ผลกระทบ:** กระทบการใช้งานจริงใน CI/shell scripts และอาจเกิด bug ด้านความปลอดภัยถ้าผู้ใช้สั่ง `--output` ชี้ทับไฟล์ `--config` ต้นทาง (ขัด FR-08).

6. **นโยบายการปกปิดข้อมูลลับ (Redaction) และนิยามของ `input file identifier`**
   - **อ้างอิง PRD:** FR-01, FR-02, FR-05 ("input file identifier (not file contents)"), Section 11 Security and privacy
   - **สิ่งที่คลุมเครือ/ขัดแย้ง:**
     - `config.toml` จริงเกือบทั้งหมดมี secret (`token`, `environment`, S3/GCS/Azure cache keys, internal URLs). FR-05 ระบุให้เก็บ `input file identifier` แต่ไม่ระบุว่าเป็น absolute path (ซึ่งอาจรั่ว OS username เช่น `C:\Users\name\...`), relative path, basename, หรือ SHA-256 hash.
     - FR-02 ระบุให้ใช้ safe display label โดยเลือก non-sensitive name หรือ index แต่ไม่มีเกณฑ์ตัดสินว่า `name` แบบใดถือว่า sensitive (เช่น มี URL/token/IP) หรือกรณี runner หลายตัวมี `name` ซ้ำกัน.
   - **ผลกระทบ:** เสี่ยงรั่วข้อมูลภายในองค์กรและ PII เมื่อผู้ใช้แชร์หรือเก็บ JSON report ไว้ใน CI artifacts.

7. **Executor ตระกูล Docker อื่นนอกจาก `"docker"`**
   - **อ้างอิง PRD:** Section 6 (`executor = "docker"`), FR-02
   - **สิ่งที่คลุมเครือ:** GitLab Runner รุ่นใหม่แนะนำ `docker-autoscaler` (แทน `docker+machine`) และยังมี `docker-windows` ซึ่งล้วนใช้ `[runners.docker]` ทั้งหมด หากตรวจเฉพาะ string `"docker"` เป๊ะ ๆ ผู้ใช้จำนวนมากจะถูก skip โดยไม่รู้ตัว ควรยืนยันเจตนาใน v0.1.0 ให้ชัดเจน.
   - **ผลกระทบ:** กระทบคุณค่าของเครื่องมือกับกลุ่มเป้าหมายและเกณฑ์การทดสอบ.

8. **การแยกแยะ "definite unsafe" กับ "context-dependent recommendation" ยังไม่ปรากฏใน Report Contract**
   - **อ้างอิง PRD:** FR-03 เทียบกับ FR-04 และ FR-05
   - **สิ่งที่คลุมเครือ:** FR-03 บังคับให้ finding ต้องแยก 2 ประเภทนี้ แต่ FR-04/FR-05 ไม่ได้ระบุ field (เช่น `certainty` หรือ `confidence`) และวิธีแสดงผล.
   - **ผลกระทบ:** กระทบ JSON schema และความสอดคล้องของรายงาน terminal.

9. **ขีดจำกัดขนาดไฟล์อินพุตและไฟล์พิเศษของระบบปฏิบัติการ**
   - **อ้างอิง PRD:** Section 11 Performance ("Enforce a documented maximum input size"), FR-01
   - **สิ่งที่คลุมเครือ:** ยังไม่กำหนดตัวเลขขีดจำกัด (เช่น 1 MB / 5 MB / 10 MB) รวมถึงการป้องกันเมื่อ `--config` ชี้ไปยัง directory, FIFO/named pipe, หรือ device file (เช่น `/dev/zero`).
   - **ผลกระทบ:** เสี่ยงเกิด resource exhaustion หรือโปรเซสค้างเมื่อรับ untrusted input.

10. **ข้อกำหนด Python 3.12+ เทียบกับสภาพแวดล้อมของผู้ดูแลระบบเป้าหมาย**
    - **อ้างอิง PRD:** Section 6 ("Python 3.12 or newer"), Section 16 #6
    - **สิ่งที่คลุมเครือ:** `tomllib` อยู่ใน standard library ตั้งแต่ Python 3.11 ขณะที่เซิร์ฟเวอร์ enterprise Linux จำนวนมาก (เช่น Debian 12, RHEL 9) ยังใช้ Python 3.11 เป็นค่าเริ่มต้น การบังคับ 3.12+ โดยยังไม่มีฟีเจอร์ที่จำเป็นเฉพาะ 3.12 อาจจำกัดการทดลองใช้ของผู้ใช้ภายนอก (กระทบ Success Metric ข้อ 3 external users).
    - **ผลกระทบ:** กระทบ CI matrix, packaging และอัตราการทดลองใช้งานจริง.

### Medium (ปรับแก้ทีหลังได้แต่ควรชัด)

11. **ความซ้ำซ้อนของ CLI (`version` vs `--version`) และนิยามของ `--quiet` / `stdout` vs `stderr`**
    - **อ้างอิง PRD:** Section 9
    - **สิ่งที่คลุมเครือ:** มีทั้ง subcommand `runnerguard version` และ flag `--version`; ยังไม่กำหนดระดับความเงียบของ `--quiet` และกฎการแยก diagnostic ไป `stderr` เพื่อให้ `--format json` ส่งออก `stdout` ได้สะอาดสำหรับการ pipe เข้า `jq`.
12. **รองรับ `pull_policy` แบบ array และ `allowed_pull_policies` ใน RG010**
    - **อ้างอิง PRD:** Section 8 (RG010)
    - **สิ่งที่คลุมเครือ:** GitLab Runner รองรับทั้ง `pull_policy = "if-not-present"` (string) และ `pull_policy = ["always", "if-not-present"]` (array) ต้องชัดว่ากรณี fallback ใน array ควรแจ้งเตือนระดับเดียวกันหรือไม่.
13. **การตรวจความพร้อมใช้งานของชื่อ `RunnerGuard` / ชื่อแพ็กเกจ PyPI / CLI command**
    - **อ้างอิง PRD:** Header, Section 16 #5 & #7
    - **สิ่งที่คลุมเครือ:** ยังไม่ได้ตรวจว่าชื่อ `runnerguard` ว่างบน PyPI/GitHub และไม่ติดปัญหา trademark ก่อนตั้งชื่อ repo และ package.

---

## 3. เช็กลิสต์ด้าน Security และ PDPA (Compliance & Risk Audit — Tier 2)

### Security Audit (Tier 2)

| หมวด | สถานะ | การประเมินและจุดเสี่ยงที่ผูกกับ PRD |
|---|---|---|
| **Auth / Authz Boundaries** | **Pass (N/A ใน runtime)** | Local-first CLI ไม่มีระบบ authentication/multi-user/network API (Section 4) แต่ต้องเคารพ OS file permissions: ห้ามยกระดับสิทธิ์หรือเปลี่ยน permission ของไฟล์ต้นทาง และจัดการ `PermissionError` อย่างปลอดภัย (FR-01) |
| **Input Validation & DoS Protection** | **At Risk** | ระบุชัดว่าต้องถือ `config.toml` เป็น untrusted input (Section 11) แต่ยังไม่ล็อก max input size, การตรวจ regular file (กัน FIFO/device hang), การจัดการ deeply-nested TOML และการ validate ชนิดข้อมูลของแต่ละ key (ป้องกัน type confusion เช่น `privileged = "true"`) |
| **Secrets & Sensitive Data Protection** | **At Risk** | `config.toml` จริงมี `token`, `environment`, S3/GCS/Azure keys และ internal URLs สูงมาก — ต้องออกแบบแบบ **allowlist extraction** (ดึงเฉพาะ key ที่กฎต้องใช้แล้วทิ้ง raw TOML ทันที), ห้ามพิมพ์เนื้อหาบรรทัดดิบเมื่อเกิด `TOMLDecodeError`, และต้องมี redaction rule สำหรับ `name`, `volumes`, และ `input file identifier` |
| **Output File Safety (Path/Symlink/Permissions)** | **Unclear** | ข้อกำหนด "Protect against path traversal when writing reports" (Section 11) ยังไม่นิยามสำหรับ local CLI; ต้องป้องกันอย่างน้อย: (1) ห้ามเขียนทับไฟล์ `--config` ต้นทาง (ตรวจหลัง resolve symlink/realpath), (2) ชัดเจนเรื่อง overwrite/symlink, (3) พิจารณากำหนดสิทธิ์ไฟล์ JSON report เป็น `0600` บน POSIX เพื่อป้องกันผู้ใช้อื่นบนเครื่องเดียวกันอ่านผลสแกน |
| **Execution & Network Isolation** | **Pass (ต้องมี test ยืนยัน)** | PRD ห้าม outbound network, telemetry, และ shell/Docker command execution ชัดเจน (Section 11, AC #8) ต้องยืนยันด้วย automated tests ว่าไม่มีการใช้ `subprocess`/`os.system`/network I/O ในเส้นทางการสแกน |
| **Supply Chain & Licensing** | **Unclear** | ใช้ Apache-2.0 แต่ยังไม่ล็อก dependency list (Section 16 #6) ต้องตรวจ license compatibility (ห้ามดึง GPL/AGPL) และใช้ dependency lock/pinning ใน CI |
| **Encryption / Rate Limiting / Audit Logging** | **Pass (ปรับเพิ่มเล็กน้อย)** | Encryption in transit และ rate limiting เป็น N/A สำหรับ local offline CLI; ด้าน audit trail ใน JSON report (FR-05) มี `tool_version`, `scan_timestamp`, `schema_version` แล้ว ควรเพิ่ม `rules_version` (UTC ISO-8601 timestamp) ให้ตรวจสอบย้อนกลับได้ครบถ้วน |

### PDPA (Thailand) Audit (Tier 2)

| หมวด | สถานะ | การประเมินและจุดเสี่ยงที่ผูกกับ PRD |
|---|---|---|
| **PII Identification** | **Unclear** | ตัวแอปไม่เก็บบัญชีผู้ใช้และไม่มี telemetry แต่ข้อมูลที่ผ่านเข้าเครื่องมืออาจมี PII โดยอ้อมใน 3 จุด: (1) absolute path ของไฟล์ `--config` ที่มีชื่อผู้ใช้ OS (เช่น `/home/somchai/...`), (2) `[[runners]].name` ที่ระบุชื่อคน/อีเมล, และ (3) secret/PII ใน `environment` หรือ comment ของไฟล์ต้นทาง |
| **Lawful Basis & Consent** | **Pass (N/A ในตัวซอฟต์แวร์)** | ซอฟต์แวร์ทำงานแบบ local-only บนเครื่องของผู้ใช้ ไม่มีเซิร์ฟเวอร์เก็บข้อมูล ผู้ใช้/องค์กรเป็นผู้ควบคุมข้อมูล (Data Controller) เอง |
| **Retention, Deletion & DSAR** | **Missing (ด้านเอกสารผู้ใช้)** | ตัว CLI ไม่เก็บฐานข้อมูลจึงไม่มีภาระ retention ในแอป แต่ใน `README.md` / `docs/security-model.md` ควรระบุคำแนะนำเรื่องการจำกัดสิทธิ์และลบ JSON report ใน CI artifacts รวมถึงเตือนผู้รายงานบั๊กบน GitHub Issues ห้ามแนบ `config.toml` จริงหรือรายงานที่ยังไม่ตรวจ redaction |
| **Third-Party / Cross-Border Disclosure** | **Pass** | ห้าม telemetry และห้าม outbound network ระหว่าง scan (Section 11) — ต้องคงนโยบายนี้เคร่งครัด (ห้ามแอบเพิ่ม version check ออนไลน์หรือ crash uploader) |

---

## 4. ข้อสมมติฐานที่จะใช้หากไม่ได้รับคำตอบ (Explicit Assumptions)

| # | ประเด็นที่ยังไม่ชัด | สมมติฐานที่จะใช้เป็นค่าเริ่มต้น (Default) | ผลกระทบหากสมมติฐานนี้ผิด |
|---|---|---|---|
| 1 | ช่วงรุ่น GitLab Runner ที่รองรับ (Section 16 #1) | รองรับ GitLab Runner `16.x–18.x` เป็นฐานอ้างอิงสำหรับ v0.1.0 | อาจต้องเพิ่ม/ปรับ schema mapping และ fixtures หากผู้ใช้ต้องการรองรับรุ่นเก่ากว่า 16.x |
| 2 | ขอบเขต Executor ใน v0.1.0 (FR-02) | สแกนเฉพาะ `executor = "docker"` เท่านั้น; executor อื่นรวมถึง `docker-autoscaler` และ `docker-windows` จะถูกรายงานเป็น `skipped` พร้อมระบุเหตุผล | ผู้ใช้ `docker-autoscaler` จะไม่ได้ผลสแกนจนกว่าจะเพิ่มการรองรับในรุ่นถัดไป |
| 3 | Global settings ใน `config.toml` (Section 6 & 16 #4) | v0.1.0 อ่านเฉพาะ `[[runners]]` และ `[runners.docker]` (ไม่ตรวจ global settings อย่าง `concurrent` หรือ `session_server`) | หากต้องการกฎระดับ global เพิ่มเติม ต้องขยาย loader model และ rule engine interface |
| 4 | Severity Scale และ `--fail-on` default (FR-06, Section 8) | ใช้ 4 ระดับตาม PRD (`critical`, `high`, `warning`, `info`), default `--fail-on high`, และ `--severity` กรองเฉพาะการแสดงผลโดยไม่เปลี่ยนเกณฑ์ exit code ของ `--fail-on` | หากเปลี่ยนเป็น 5 ระดับ (`medium`/`low`) หรือผูก exit code กับ `--severity` จะกระทบ JSON schema v1 และ CLI contract (breaking change) |
| 5 | Exit code เมื่อมี runner บางตัว malformed / `not_evaluated` (FR-02, FR-06, Section 11) | Fail-closed: คืน exit code `2` เมื่อมี runner ที่โครงสร้างผิด/ตีความไม่ได้ พร้อมแสดง diagnostic และผลของ runner ที่ตรวจได้; หากไฟล์ถูกต้องแต่มี 0 Docker runners คืน `0` พร้อมคำเตือน | CI ของผู้ใช้ที่มีไฟล์ปะปนหรือโครงสร้างไม่สมบูรณ์อาจ fail เร็วขึ้น (หรือต้องปรับหากต้องการให้คืน `0`) |
| 6 | `--format json` กับ `--output` และกฎความปลอดภัยของไฟล์ปลายทาง (FR-05, Section 9, Section 11) | `--format json` พิมพ์ออก `stdout` หากไม่ระบุ `--output`; ยอมรับ `--output` ทุก path ยกเว้นไฟล์เดียวกับ `--config` (ตรวจหลัง resolve symlink), ปฏิเสธการเขียนทับไฟล์เดิมเว้นแต่ใส่ `--overwrite`, และตั้งสิทธิ์ไฟล์ `0600` บน POSIX | สคริปต์ที่คาดหวังการเขียนทับอัตโนมัติจะต้องส่ง `--overwrite` เพิ่ม หรือถ้าต้องการจำกัดใต้ CWD จะต้องเพิ่ม flag แยก |
| 7 | `input file identifier` ใน JSON report (FR-05) | บันทึกเฉพาะ `basename` + `sha256` ของไฟล์ ไม่เก็บ absolute path เพื่อป้องกันรั่ว OS username/directory | ผู้ใช้ที่สแกนหลายไฟล์ชื่อ `config.toml` จากคนละโฟลเดอร์อาจแยกต้นทางจาก basename อย่างเดียวไม่ได้ (ต้องเทียบจาก hash หรือเพิ่ม opt-in flag) |
| 8 | เกณฑ์รายละเอียดของ RG002, RG003, RG006, RG009 และ field `certainty` (FR-03, Section 8) | อ้างอิง `common/config.go` จาก Spike 1, เพิ่ม field `certainty` (`definite` \| `contextual`) และส่วน `not_evaluated` ในรายงาน, ใช้ชุด sensitive paths/capabilities มาตรฐานพร้อมเอกสารอ้างอิง | ต้องปรับ rule catalogue และ test fixtures หากเจ้าของต้องการรายชื่อ path/capability ที่เข้มหรือผ่อนปรนกว่าค่าเริ่มต้น |
| 9 | Max input size และชนิดไฟล์ (Section 11) | จำกัดขนาดไฟล์ `config.toml` สูงสุด `5 MB` และรับเฉพาะ regular file (ปฏิเสธ directory, FIFO, device file) | ไฟล์ `config.toml` ที่มี runner นับพันตัวจนเกิน 5 MB จะถูกปฏิเสธจนกว่าจะปรับ limit หรือเพิ่ม flag |
| 10 | เวอร์ชัน Python ขั้นต่ำและ dependencies (Section 6, Section 16 #6) | ใช้ Python `3.12+` ตาม PRD และใช้ `tomllib` (stdlib) ร่วมกับ dependency ภายนอกให้น้อยที่สุดที่เข้ากันได้กับ Apache-2.0 | เครื่อง enterprise ที่ยังมีแค่ Python 3.11 จะติดตั้งไม่ได้จนกว่าจะลดขั้นต่ำเป็น 3.11+ |

---

## 5. จุดเสี่ยงทางเทคนิคที่ควรทำ Spike ก่อน (Technical Risks & Spikes)

### Spike 1: ยืนยัน Schema ของ GitLab Runner `DockerConfig` และ Rule Semantics (RG001–RG010)
- **Risk:** ชื่อ key ใน PRD (เช่น `pid` เทียบกับ `pid_mode`), การสืบทอดค่า `services_privileged` จาก `privileged`, รูปแบบ `pull_policy` (string vs array), ปฏิสัมพันธ์ของ `allowed_privileged_images`/`allowed_privileged_services`, และความหมายของ `user` อาจแตกต่างจาก GitLab Runner รุ่นจริง ทำให้กฎตรวจผิดพลาดและเสียความน่าเชื่อถือของเครื่องมือความปลอดภัย
- **Recommended Spike:** ตรวจสอบ Go struct `DockerConfig` ใน `gitlab-org/gitlab-runner` (`common/config.go`) และเอกสารทางการของรุ่นเป้าหมาย แล้วจัดทำตาราง mapping ครบทั้ง 10 กฎ (key name, TOML type, default value, interaction กับ key อื่น, และเอกสารอ้างอิง)
- **Timebox & Exit Criteria:** `0.5–1 วัน` — ผ่านเมื่อมีตาราง mapping ที่อ้างอิงซอร์สโค้ด/เอกสารทางการครบ RG001–RG010 และสรุปรายการ key ที่ต้องแก้หรือเพิ่มให้เจ้าของอนุมัติได้

### Spike 2: Cross-Platform Docker Volume Spec Parser (RG002 & RG003)
- **Risk:** ค่าใน `volumes` มีหลายรูปแบบ (`"/cache"`, `"named_vol:/data"`, `"/var/run/docker.sock:/var/run/docker.sock:ro"`, `"C:\\host:C:\\dest:rw"`, mount options หลายตัว, path traversal อย่าง `/etc/../var/run/docker.sock` หรือ `/run/docker.sock`) หากใช้การ split `:` แบบง่ายจะพังบน Windows และเกิด false positive/negative สูง
- **Recommended Spike:** สร้าง prototype parser ขนาดเล็กสำหรับ parse volume specification โดยไม่พึ่ง Docker daemon พร้อม path normalization และจัดหมวดหมู่ source/target/mode (`ro`/`rw`)
- **Timebox & Exit Criteria:** `0.5 วัน` — ผ่านเมื่อชุด unit test ผ่านครบ >= 20 กรณีขอบ (Linux, Windows drive letter, anonymous, named, multi-option `:ro,Z`, redundant slashes)

### Spike 3: Safe TOML Loading & Zero-Leak Redaction Boundary
- **Risk:** `tomllib.TOMLDecodeError` หรือ Python exception อาจเผลอแสดงข้อความบางส่วนของบรรทัดที่มี `token` หรือ `environment` secret ออก `stderr`; รวมถึงไฟล์ขนาดใหญ่/ซ้อนลึก/ไฟล์พิเศษอาจทำให้ CLI ค้างหรือใช้หน่วยความจำผิดปกติ
- **Recommended Spike:** ทดลอง `tomllib` บน Python 3.12 กับไฟล์ malformed ที่มี secret อยู่บรรทัดเดียวกัน, ทดสอบรูปแบบ allowlist extraction (ทิ้ง raw dict ทันทีหลัง normalize), และทดสอบการรับไฟล์ขนาดเกินกำหนด/symlink/special file บน Windows และ Linux
- **Timebox & Exit Criteria:** `0.5 วัน` — ผ่านเมื่อมี test พิสูจน์ว่าไม่มี secret หรือ raw config line รั่วใน `stdout`, `stderr`, หรือ JSON output ในทุกโหมดความผิดพลาด

### Spike 4: ตรวจสอบชื่อโปรเจกต์ `RunnerGuard`, PyPI Package และ Trademark
- **Risk:** ชื่อ `runnerguard` อาจถูกจองบน PyPI/GitHub หรือซ้ำกับเครื่องหมายการค้า ทำให้ต้องรีเนมแพ็กเกจ, CLI command, และเอกสารทั้งหมดในภายหลัง (Section 16 #5, #7)
- **Recommended Spike:** ตรวจความว่างของชื่อบน PyPI, GitHub, และฐานข้อมูลเครื่องหมายการค้าเบื้องต้น พร้อมเตรียมชื่อสำรอง 1–2 ชื่อหากชน
- **Timebox & Exit Criteria:** `0.25 วัน` — ผ่านเมื่อได้ชื่อโปรเจกต์/PyPI package/CLI command ที่ยืนยันแล้วพร้อมใช้

---

## 6. คำถามยืนยันรอบเดียวจบ (Single-Round Clarifying Questions)

รบกวนตอบคำถามต่อไปนี้ในรอบเดียว (ตอบแบบสั้น A/B, ใช่/ไม่ใช่ หรือระบุค่าได้เลยครับ; ข้อไหนไม่ระบุจะยึดค่าเริ่มต้นในตารางข้อ 4):

1. **รุ่น GitLab Runner เป้าหมาย:** ต้องการรองรับช่วงรุ่นใดเป็นหลักใน v0.1.0? *(A: GitLab Runner 16.x–18.x [แนะนำ] / B: ระบุช่วงรุ่นเอง)*
2. **ขอบเขต Executor ใน v0.1.0:** ตรวจเฉพาะ `executor = "docker"` เท่านั้นแล้วข้ามตัวอื่น (A — แนะนำสำหรับ MVP) หรือรวม `docker-autoscaler` / `docker-windows` ด้วย (B)?
3. **Global settings ใน `config.toml`:** เนื่องจาก GitLab Runner ไม่มี global `[docker]` section — ยืนยันให้ v0.1.0 โฟกัสเฉพาะ `[[runners]]` และ `[runners.docker]` ใช่หรือไม่? *(ใช่ [แนะนำ] / ไม่ — ถ้ารวม ระบุ global key ที่ต้องการ)*
4. **Severity Scale และค่าเริ่มต้น `--fail-on`:** เลือกแบบใด?
   - **A (แนะนำ, ตรง PRD เดิม):** 4 ระดับ `critical`, `high`, `warning`, `info` และ default `--fail-on high`
   - **B (มาตรฐานทั่วไป):** 5 ระดับ `critical`, `high`, `medium`, `low`, `info` และ default `--fail-on high`
5. **ความสัมพันธ์ระหว่าง `--severity` กับ `--fail-on`:** หาก `--severity` (เกณฑ์แสดงผล) สูงกว่า `--fail-on` ให้ `--fail-on` ยังประเมินจาก findings ทั้งหมดเพื่อความปลอดภัยใน CI (A — แนะนำ) หรือประเมินเฉพาะสิ่งที่แสดงผล (B)?
6. **Exit Code เมื่อมี runner บางตัว malformed / `not_evaluated`:** หากไฟล์มีทั้ง runner ปกติและ runner ที่โครงสร้างผิด/ขาด `executor` ให้คืน exit code `2` แบบ fail-closed พร้อมแสดงผลส่วนที่ตรวจได้ (A — แนะนำ) หรือคืน `0` พร้อมคำเตือน `not_evaluated` (B)?
7. **พฤติกรรม `--format json` และ `--output`:**
   - **7.1** ถ้าใช้ `--format json` โดยไม่ใส่ `--output` ให้พิมพ์ JSON ออก `stdout` ใช่หรือไม่? *(ใช่ [แนะนำ] / ไม่ — บังคับต้องระบุ `--output`)*
   - **7.2** สำหรับข้อกำหนดป้องกัน path traversal ใน `--output`: ยอมรับทุก path ที่ผู้ใช้ระบุ แต่ห้ามเขียนทับ `--config` ต้นทาง และปฏิเสธการเขียนทับไฟล์เดิมเว้นแต่จะใส่ `--overwrite` (A — แนะนำสำหรับ local CLI) หรือจำกัดให้เขียนเฉพาะใต้ current working directory เท่านั้น (B)?
8. **`input file identifier` ใน JSON report:** เพื่อป้องกันการรั่ว OS username/โครงสร้างเครื่อง ต้องการบันทึกแบบใด? *(A: เฉพาะ `basename` + SHA-256 hash [แนะนำ] / B: path ตามที่ผู้ใช้ส่งเข้ามาตรง ๆ)*
9. **รายละเอียดกฎ RG004 / RG008 / RG010:**
   - **9.1** หาก Spike ยืนยันว่า GitLab Runner ใช้ `pid_mode` (ไม่ใช่ `pid`) และมี `ipc_mode = "host"` / `userns_mode = "host"` — ให้ปรับเฉพาะ RG004 ให้ตรง schema จริง (A — แนะนำเพื่อคุม scope MVP) หรือเพิ่มการตรวจ `ipc_mode`/`userns_mode` เข้า v0.1.0 ด้วย (B)?
   - **9.2** สำหรับ RG008 เมื่อ `privileged = true` และไม่ได้ตั้ง `services_privileged` (ซึ่งสืบทอดเป็น `true`) — ให้แจ้งเฉพาะ RG001 พร้อมหมายเหตุว่ากระทบ services ด้วย (A — แนะนำ ลดเสียงรบกวน) หรือแจ้งทั้ง RG001 และ RG008 (B)?
   - **9.3** สำหรับ RG010 หากตั้ง `pull_policy` เป็น array เช่น `["always", "if-not-present"]` ให้แจ้งเตือนระดับ `info` ด้วยหรือไม่? *(ใช่ [แนะนำ] / ไม่)*
10. **Python ขั้นต่ำและขนาดไฟล์สูงสุด:**
    - **10.1** ยืนยัน Python `3.12+` ตาม PRD (A) หรือเปิดรับ `3.11+` เพื่อรองรับ Debian 12 / RHEL 9 (B)?
    - **10.2** ใช้ขนาดไฟล์สูงสุด `5 MB` เป็นค่าเริ่มต้นโอเคไหม? *(ใช่ [แนะนำ] / ระบุค่าอื่น)*

---

## 7. ข้อสรุปคำตอบที่เจ้าของโปรเจกต์ยืนยันแล้ว (Confirmed Owner Decisions — 2026-12-14)

| # | ประเด็น | คำตอบที่ยืนยัน | หมายเหตุสำหรับขั้นถัดไป |
|---|---|---|---|
| 1 | รุ่น GitLab Runner เป้าหมาย | **รองรับ `17.x–19.x` (อ้างอิงและทดสอบถึงรุ่นปัจจุบัน `19.6`)** | ใช้ `19.6` เป็นรุ่นหลักในการตรวจ `common/config.go` (Spike 1) และตัด 16.x ซึ่งพ้นระยะซัพพอร์ตแล้วออกเพื่อลดภาระ fixtures *(หากต้องการขยายย้อนไป 16.x สามารถแจ้งเพิ่มได้ก่อนเริ่มออกแบบ)* |
| 2 | ขอบเขต Executor ใน v0.1.0 | **A — ตรวจเฉพาะ `executor = "docker"` เท่านั้น** | executor อื่น (`docker-autoscaler`, `docker-windows`, `shell` ฯลฯ) รายงานเป็น `skipped` พร้อมระบุเหตุผล ไม่นับว่าปลอดภัย |
| 3 | Global settings ใน `config.toml` | **ใช่ — โฟกัสเฉพาะ `[[runners]]` และ `[runners.docker]`** | ไม่ตรวจ global settings อื่นใน v0.1.0 |
| 4 | Severity Scale และ `--fail-on` default | **A — 4 ระดับ (`critical`, `high`, `warning`, `info`), default `--fail-on high`** | ล็อก enum สำหรับ JSON schema v1 และ CLI flags |
| 5 | ความสัมพันธ์ `--severity` กับ `--fail-on` | **A — `--fail-on` ประเมินจาก findings ทั้งหมดเสมอ** | `--severity` กรองเฉพาะการแสดงผล ไม่ลดความเข้มงวดของ exit code ใน CI |
| 6 | Exit code เมื่อมี runner malformed / `not_evaluated` | **A — Fail-closed คืน exit code `2`** | แสดง diagnostic และผลของ runner ส่วนที่ตรวจได้ครบถ้วน; ไฟล์ถูกต้องแต่มี 0 Docker runners คืน `0` พร้อมคำเตือน |
| 7 | `--format json` และ `--output` | **A (7.1 ใช่ / 7.2 A)** | พิมพ์ JSON ออก `stdout` หากไม่ระบุ `--output`; ยอมรับทุก path ยกเว้นเขียนทับ `--config` ต้นทาง (ตรวจหลัง resolve symlink), ปฏิเสธการเขียนทับไฟล์เดิมเว้นแต่ระบุ `--overwrite`, และตั้งสิทธิ์ไฟล์ `0600` บน POSIX |
| 8 | `input file identifier` ใน JSON report | **A — เฉพาะ `basename` + `sha256` hash** | ไม่เก็บ absolute path เพื่อป้องกันรั่ว OS username/โครงสร้างเครื่อง |
| 9 | รายละเอียดกฎ RG004 / RG008 / RG010 | **9.1 A / 9.2 A / 9.3 ใช่** | RG004 ปรับชื่อ key ให้ตรง schema จริง (กัน `ipc_mode`/`userns_mode` ไว้รุ่นถัดไป); RG008 เมื่อ `privileged = true` และไม่ตั้ง `services_privileged` ให้แจ้ง RG001 พร้อมหมายเหตุว่ากระทบ services ด้วย; RG010 แจ้งระดับ `info` เมื่อ `pull_policy` เป็น array ที่มี `"if-not-present"` |
| 10 | Python ขั้นต่ำและขนาดไฟล์สูงสุด | **A (10.1 Python `3.12+` / 10.2 `5 MB`)** | ใช้ `tomllib` (stdlib) และจำกัดขนาดไฟล์ไม่เกิน `5 MB` พร้อมรับเฉพาะ regular file |

---

**Next Step:** บันทึกการตัดสินใจครบแล้ว — ขั้นถัดไปคือ **`/tstack-software-architect`** เพื่อออกแบบสถาปัตยกรรมระบบ (`docs/ARCHITECTURE.md`) และบันทึก ADR (`docs/DECISIONS.md`)
