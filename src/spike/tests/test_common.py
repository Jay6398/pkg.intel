import pytest

from src.spike import common


def test_result_ends_with_one_pass_line():
    result = common.CheckResult("Memory", True, measurements={"peak memory": "612 MB"})
    lines = common.format_result(result).splitlines()
    assert lines[-1] == "PASS  Memory"
    assert sum(line.startswith(("PASS", "FAIL")) for line in lines) == 1


def test_failed_result_shows_problem_and_next_step():
    result = common.CheckResult("Database", False, problem="No answer.", fallback="Start it.")
    text = common.format_result(result)
    assert "Problem: No answer." in text and "Next step: Start it." in text
    assert text.splitlines()[-1] == "FAIL  Database"


def test_saved_data_can_be_read_back(tmp_path):
    path = tmp_path / "packages.json"
    data = {"packages": [{"name": "rich"}], "failures": []}
    common.save_data(data, path)
    assert common.load_data(path) == data


def test_missing_data_names_the_check_to_run_first(tmp_path):
    with pytest.raises(common.MissingDataError, match="spike.check_data"):
        common.load_data(tmp_path / "nothing.json")


@pytest.mark.parametrize("text", [
    "could not connect to postgresql://me:s3cret@localhost:5432/db",
    "bad url postgresql+psycopg://me:p@ss:s3cret@host/db",
    "connection failed: password=s3cret host=localhost",
])
def test_password_is_hidden(text):
    assert "s3cret" not in common.hide_passwords(text)
