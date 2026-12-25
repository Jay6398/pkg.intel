import subprocess

import pytest

from src.spike import check_memory


@pytest.mark.parametrize("peak,passed,warned", [
    (899.9, True, False),
    (900, True, True),
    (1023.9, True, True),
    (1024, False, False),
    (1500, False, False),
])
def test_pass_rule(peak, passed, warned):
    result = check_memory.judge(peak)
    assert result.passed is passed and bool(result.warnings) is warned
    assert "peak memory" in result.measurements and "limit" in result.measurements


def fake_process(monkeypatch, returncode=0, stdout="", stderr=""):
    def run(command, **options):
        return subprocess.CompletedProcess(command, returncode, stdout, stderr)

    monkeypatch.setattr(check_memory.subprocess, "run", run)


def test_reads_the_last_line_of_the_measuring_process(monkeypatch):
    fake_process(monkeypatch, stdout="loading...\n612.4\n")
    assert check_memory.run().measurements["peak memory"] == "612 MB"


@pytest.mark.parametrize("returncode,stdout,stderr", [
    (1, "", "Traceback...\nThe search model could not be loaded."),
    (0, "no number here", ""),
    (0, "", ""),
])
def test_failed_measuring_process_fails_the_check(monkeypatch, returncode, stdout, stderr):
    fake_process(monkeypatch, returncode, stdout, stderr)
    result = check_memory.run()
    assert not result.passed and result.problem and result.fallback


def test_hung_measuring_process_fails_the_check(monkeypatch):
    def run(command, **options):
        raise subprocess.TimeoutExpired(command, options["timeout"])

    monkeypatch.setattr(check_memory.subprocess, "run", run)
    assert "too long" in check_memory.run().problem
