import json
from datetime import date

import pytest
from test_tools import PROJECT, TEAM, plan_input

from pm_agent import tracking, workbench
from pm_agent.models import Plan


def test_bad_history_does_not_hide_valid_run(tmp_path):
    bad = tmp_path / "run-broken.json"
    bad.write_text("{", encoding="utf8")
    good = tmp_path / "run-good.json"
    good.write_text(
        json.dumps(
            {
                "project": PROJECT.model_dump(mode="json"),
                "team": [m.model_dump(mode="json") for m in TEAM],
                "plan": plan_input(),
            }
        ),
        encoding="utf8",
    )
    assert workbench.saved_runs(tmp_path) == [good]
    assert bad.read_text() == "{"
    good.write_text("{}", encoding="utf8")
    assert workbench.saved_runs(tmp_path) == []


def test_atomic_replace_failure_preserves_previous_file(tmp_path):
    from pm_agent.storage import atomic_write

    f = tmp_path / "project.json"
    atomic_write(f, "{}")
    atomic_write(f, '{"valid":true}')
    assert f.with_suffix(".json.bak").read_text() == "{}"
    with pytest.raises(ValueError):
        atomic_write(f, "{")
    assert json.loads(f.read_text()) == {"valid": True}


def test_snapshot_scoped_by_day_and_page(tmp_path):
    plan = tracking.adopt(
        PROJECT, TEAM, Plan.model_validate(plan_input()), path=tmp_path / "projekt.json"
    )
    day = plan.project.start_date
    with tracking.calculations():
        first = tracking.forecast(plan, day)
        assert tracking.forecast(plan.model_copy(deep=True), day) is first
        assert tracking.forecast(plan, date(2026, 12, 7)) is not first
    assert tracking.forecast(plan, day) is not first


def test_duplicate_agent_guard_releases_after_failure():
    from pm_agent.agent import AgentError, single_run

    with (
        pytest.raises(AgentError),
        single_run("planning", "request"),
        single_run("planning", "request"),
    ):
        pytest.fail("duplicate agent request entered")
    with single_run("planning", "request"):
        assert True


def test_concurrent_process_cannot_overwrite_project(tmp_path):
    import subprocess
    import sys

    from pm_agent.storage import atomic_write, exclusive

    path = tmp_path / "projekt.json"
    atomic_write(path, "{}")
    script = """
import sys
from pathlib import Path
from pm_agent.storage import atomic_write
try:
    atomic_write(Path(sys.argv[1]), '{"other":1}')
except OSError:
    sys.exit(3)
"""
    with exclusive(path):
        result = subprocess.run([sys.executable, "-c", script, str(path)], timeout=15)
        assert result.returncode == 3
        assert path.read_text() == "{}"
    assert subprocess.run([sys.executable, "-c", script, str(path)], timeout=15).returncode == 0
    assert json.loads(path.read_text()) == {"other": 1}


def test_damaged_input_does_not_replace_good_backup(tmp_path):
    from pm_agent.storage import atomic_write

    f = tmp_path / "projekt.json"
    atomic_write(f, "{}")
    atomic_write(f, '{"valid":true}')
    f.write_bytes(b"{")
    atomic_write(f, "{}")
    assert f.with_suffix(".json.bak").read_text() == "{}"
    assert next(tmp_path.glob("projekt.json.damaged.*")).read_bytes() == b"{"


def test_windows_open_file_survives_failed_replacement(tmp_path):
    import os

    from pm_agent.storage import atomic_write

    if os.name != "nt":
        pytest.skip("Windows sharing violation")
    f = tmp_path / "team.json"
    atomic_write(f, "[]")
    with f.open("rb") as reader, pytest.raises(PermissionError):
        assert reader.read() == b"[]"
        atomic_write(f, "[1]")
    assert f.read_bytes() == b"[]"


def test_repeated_lab_start_preserves_ownership(tmp_path):
    import socket

    from pm_agent import lab_server

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    try:
        lab_server.start([], port, tmp_path / "lab.db")
        first = lab_server._process
        lab_server.start([], port, tmp_path / "lab.db")
        assert lab_server._process is first
    finally:
        lab_server.stop()
    assert lab_server.health(port) is None


def test_incomplete_round_is_isolated_and_reloaded(tmp_path):
    log = tmp_path / "run-broken.json"
    log.write_text('{"rounds":[null]}')
    assert "unlesbar" in tracking.agent_runs(tmp_path)[0]["Ergebnis"]
    log.write_text('{"rounds":[],"outcome":"plan"}')
    assert tracking.agent_runs(tmp_path)[0]["Ergebnis"] == "Plan"


def test_team_update_invalidates_forecast_in_same_execution():
    plan = tracking.adopt(PROJECT, TEAM, Plan.model_validate(plan_input()))
    with tracking.calculations():
        first = tracking.forecast(plan, PROJECT.start_date)
        workbench.save_team(TEAM)
        assert tracking.forecast(plan, PROJECT.start_date) is not first


def test_background_wait_does_not_allow_duplicate_after_cancel():
    from threading import Event

    from pm_agent.agent import AgentError, single_run, wait_for_reply

    release = Event()
    started = Event()

    def request():
        started.set()
        return release.wait(5)

    def cancel():
        assert started.wait(1)
        raise AgentError("cancelled")

    try:
        with pytest.raises(AgentError, match="cancelled"), single_run("a", "b"):
            wait_for_reply(request, cancel)
        with pytest.raises(AgentError), single_run("a", "b"):
            pytest.fail("another paid request could have started")
    finally:
        release.set()


def test_expired_budget_never_starts_another_request():
    from pm_agent.agent import AgentError, wait_for_reply

    with pytest.raises(AgentError, match="Zeitbudget"):
        wait_for_reply(lambda: pytest.fail("request sent"), None, deadline=0)
