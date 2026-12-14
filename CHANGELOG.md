# ประวัติการเปลี่ยนแปลง (CHANGELOG)

บันทึกการเปลี่ยนแปลงของ RunnerGuard ด้วยภาษาที่เข้าใจง่ายสำหรับผู้ใช้งานและเจ้าของโปรเจกต์

## [Unreleased]

- ตั้งโครงสร้างเริ่มต้นของโปรเจกต์ RunnerGuard (Python 3.12+, `uv`, `src/` layout) และโครงคำสั่ง CLI เบื้องต้น (`--version`, `version`)
- ตั้งรั้วตรวจสอบอัตโนมัติบนเครื่อง (`ruff`, `mypy --strict`, `pytest`, `pip-audit`, `gitleaks`, git hooks) และ GitHub Actions CI + Security workflow
