from src.spike import check_data, config, fetchers


def package(name="a", **changes):
    complete = {
        "ecosystem": "pypi", "name": name, "version": "1", "summary": "s", "keywords": ["k"],
        "unpacked_size_mb": 1.0, "maintainers": ["m"], "organization": None,
        "dependencies": [], "last_release": "2026-01-01", "deprecated": False,
        "vulnerabilities": [],
    }
    return {**complete, **changes}


KNOWN = [{"id": "x", "severity": "LOW"}]


def judge(packages, failures=(), rate_limited=(), known=KNOWN):
    return check_data.judge(packages, list(failures), list(rate_limited), known, 0)


def test_all_good_passes():
    result = judge([package()])
    assert result.passed and not result.warnings


def test_missing_essential_field_fails():
    assert not judge([package(summary="")]).passed


def test_missing_optional_field_only_warns():
    result = judge([package(keywords=None)])
    assert result.passed and "keywords" in result.warnings[0]


def test_organization_counts_as_maintainers():
    assert check_data.missing_fields([package(maintainers=None, organization="o")]) == []


def test_one_failed_package_fails():
    failure = {"ecosystem": "pypi", "name": "b", "source": "PyPI", "reason": "not found"}
    assert not judge([package()], failures=[failure]).passed


def test_rate_limit_fails():
    assert not judge([package()], rate_limited=["u"]).passed


def test_no_severity_for_known_version_fails():
    assert not judge([package()], known=[{"id": "x", "severity": None}]).passed
    assert not judge([package()], known=None).passed


def test_vulnerability_without_severity_warns():
    result = judge([package(vulnerabilities=[{"id": "y", "severity": None}])])
    assert result.passed and any("severity" in warning for warning in result.warnings)


def test_failed_package_keeps_its_earlier_copy():
    failures = [{"ecosystem": "pypi", "name": "b", "source": "PyPI", "reason": "down"}]
    kept = check_data.keep_earlier_copies(
        [package("a")], failures, [package("a", version="0"), package("b", version="0")])
    assert [(p["name"], p["version"]) for p in kept] == [("a", "1"), ("b", "0")]


def test_run_collects_saves_and_continues_after_a_failure(monkeypatch, tmp_path):
    def fake_fetch(name, stats):
        if name == "pandas":
            raise fetchers.FetchError("not found")
        return package(name)

    monkeypatch.setattr(check_data.fetchers, "fetch_pypi", fake_fetch)
    monkeypatch.setattr(check_data.fetchers, "fetch_npm",
                        lambda name, stats: package(name, ecosystem="npm"))
    monkeypatch.setattr(check_data.fetchers, "add_vulnerabilities", lambda p, stats: p)
    monkeypatch.setattr(check_data.fetchers, "lookup_vulnerabilities",
                        lambda *args: KNOWN)
    path = tmp_path / "packages.json"
    result = check_data.run(path)
    saved = check_data.common.load_data(path)
    total = len(config.PYPI_PACKAGES) + len(config.NPM_PACKAGES)
    assert not result.passed
    assert len(saved["packages"]) == total - 1
    assert saved["failures"][0]["name"] == "pandas"
