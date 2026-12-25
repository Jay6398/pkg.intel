from datetime import datetime

from src.spike import common, run_all

NOW = datetime(2026, 12, 25, 14, 30)


def passing(name):
    result = common.CheckResult(name, True, measurements={"rows": 40}, warnings=["a warning"])
    return name, lambda: result


def failing(name):
    result = common.CheckResult(name, False, problem="too slow", fallback="Try Neon.",
                                measurements={"search time": "1 | 2"})
    return name, lambda: result


def crashing(name):
    def crash():
        raise RuntimeError("password=s3cret broke")

    return name, crash


def test_all_pass(tmp_path, capsys):
    assert run_all.run_all([passing("A"), passing("B")], tmp_path / "R.md", NOW)
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[-4:] == ["PASS  A", "PASS  B", "----", "PASS  Overall"]


def test_one_failure_fails_overall_but_the_rest_still_run(tmp_path, capsys):
    path = tmp_path / "R.md"
    assert not run_all.run_all([failing("A"), passing("B")], path, NOW)
    output = capsys.readouterr().out
    assert "PASS  B" in output and "FAIL  Overall" in output and "Try Neon." in output


def test_a_crash_is_a_failure_and_the_rest_still_run(tmp_path, capsys):
    path = tmp_path / "R.md"
    assert not run_all.run_all([crashing("A"), passing("B")], path, NOW)
    output = capsys.readouterr().out
    assert "FAIL  A" in output and "PASS  B" in output
    assert "s3cret" not in output + path.read_text(encoding="utf-8")


def test_results_file_has_date_measurements_and_next_steps(tmp_path):
    path = tmp_path / "R.md"
    run_all.run_all([failing("A"), passing("B")], path, NOW)
    text = path.read_text(encoding="utf-8")
    for part in ["2026-12-25 14:30", "**Overall: FAIL**", "rows: 40", "a warning",
                 "Try Neon.", "too slow", "1 \\| 2", "Run time"]:
        assert part in text


def test_runs_the_four_checks_in_order():
    names = [name for name, _ in run_all.CHECKS]
    assert names == ["Package data", "Search quality", "Database", "Memory"]
