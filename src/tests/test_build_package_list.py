import pytest

from src.fetchers import http
from src.jobs import build_package_list


def test_writes_every_row(monkeypatch, tmp_path):
    rows = [(f"p{i}", 1500 - i) for i in range(1500)]
    monkeypatch.setattr(build_package_list.top_packages, "fetch_top_packages",
                        lambda stats, size: rows[:size])
    path = tmp_path / "data" / "packages.csv"
    assert build_package_list.run(path) == 0
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "ecosystem,name,downloads" and lines[1] == "pypi,p0,1500"
    assert len(lines) == 1501


@pytest.mark.parametrize("error", [http.FetchError("down"), ValueError("not JSON")])
def test_failed_download_leaves_the_file_unchanged(monkeypatch, tmp_path, capsys, error):
    def broken(stats, size):
        raise error

    monkeypatch.setattr(build_package_list.top_packages, "fetch_top_packages", broken)
    path = tmp_path / "packages.csv"
    path.write_text("old", encoding="utf-8")
    assert build_package_list.run(path) == 1
    assert path.read_text(encoding="utf-8") == "old"
    assert "Next step:" in capsys.readouterr().out
