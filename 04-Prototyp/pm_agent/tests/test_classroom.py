from pathlib import Path

from pm_agent import classroom as archive


def test_offline_archive_handles_empty_or_unreadable_data(tmp_path):
    assert archive.build(tmp_path).count("Kein gespeichertes Ergebnis") == 2
    (tmp_path / "run-broken.json").write_text("{", encoding="utf-8")
    assert "konnte nicht gelesen werden" in archive.build(tmp_path)


def test_archive_accepts_both_control_date_formats():
    assert archive.report_date("07.12.2026") == archive.report_date("2026-12-07")


def test_windows_launcher_can_show_saved_plans_and_lab_without_env():
    cmd = (Path(__file__).parents[1] / "Start-Kurs.cmd").read_text(encoding="ascii")
    assert "uv run --locked --no-env-file streamlit run app.py" in cmd


def test_windows_launcher_passes_a_portable_env_path():
    cmd = (Path(__file__).parents[1] / "Start-Kurs.cmd").read_text(encoding="ascii")
    assert r'--env-file "%COURSE_ENV:\=/%"' in cmd
