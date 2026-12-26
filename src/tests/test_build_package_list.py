import pytest

from src.fetchers import http
from src.jobs import build_package_list

PYPI_ROWS = [(f"p{i}", 1500 - i) for i in range(1500)]
NPM_ROWS = [(f"n{i}", None) for i in range(1500)]
OLD = "ecosystem,name,downloads\npypi,old-py,5\nnpm,old-js,\n"


def fake_rankings(monkeypatch, npm_error=None):
    def npm(stats, size):
        if npm_error:
            raise npm_error
        return NPM_ROWS[:size]

    monkeypatch.setattr(build_package_list.top_packages, "fetch_top_packages",
                        lambda stats, size: PYPI_ROWS[:size])
    monkeypatch.setattr(build_package_list.top_packages, "fetch_top_npm_packages", npm)


def test_writes_both_ecosystems_pypi_first(monkeypatch, tmp_path):
    fake_rankings(monkeypatch)
    path = tmp_path / "data" / "packages.csv"
    assert build_package_list.run(path) == 0
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[:2] == ["ecosystem,name,downloads", "pypi,p0,1500"]
    assert lines[1501] == "npm,n0," and len(lines) == 3001


@pytest.mark.parametrize("ecosystem,kept,gone", [("npm", "pypi,old-py,5", "npm,old-js,"),
                                                 ("pypi", "npm,old-js,", "pypi,old-py,5")])
def test_one_ecosystem_keeps_the_other(monkeypatch, tmp_path, ecosystem, kept, gone):
    fake_rankings(monkeypatch)
    path = tmp_path / "packages.csv"
    path.write_text(OLD, encoding="utf-8")
    assert build_package_list.run(path, [ecosystem]) == 0
    lines = path.read_text(encoding="utf-8").splitlines()
    assert kept in lines and gone not in lines and len(lines) == 1502
    assert lines[1].startswith("pypi,")


@pytest.mark.parametrize("error", [http.FetchError("down"), ValueError("not text")])
def test_a_failed_download_leaves_the_file_unchanged(monkeypatch, tmp_path, capsys, error):
    fake_rankings(monkeypatch, npm_error=error)
    path = tmp_path / "packages.csv"
    path.write_text(OLD, encoding="utf-8")
    assert build_package_list.run(path) == 1
    assert path.read_text(encoding="utf-8") == OLD
    assert "Next step:" in capsys.readouterr().out
