from src.spike import check_search, common, config, embeddings

OTHERS = ["o1", "o2", "o3", "o4", "o5"]


def results_with(ranks):
    """One ranked list per query, with an expected package at the given position."""
    results = {}
    for (query, expected), rank in zip(config.QUERIES.items(), ranks):
        names = OTHERS.copy()
        names.insert(rank - 1, expected[0])
        results[query] = names
    return results


def test_fifth_place_counts_and_sixth_does_not():
    assert check_search.judge(results_with([5, 5, 5, 5, 5]), 40).passed
    assert not check_search.judge(results_with([6, 6, 6, 6, 6]), 40).passed


def test_four_of_five_passes():
    result = check_search.judge(results_with([1, 1, 1, 1, 6]), 40)
    assert result.passed and result.measurements["queries matched"] == "4 of 5"


def test_three_of_five_fails_and_names_the_missed_queries():
    result = check_search.judge(results_with([1, 1, 1, 6, 6]), 40)
    assert not result.passed and result.fallback
    for query in list(config.QUERIES)[3:]:
        assert query in result.problem


def test_rank_of_first_expected_package_is_found_outside_the_top_five():
    names = OTHERS + ["o6", "polars", "duckdb"]
    assert check_search.first_expected_rank(names, ["duckdb", "polars"]) == 7
    assert check_search.first_expected_rank(OTHERS, ["polars"]) is None


def test_warns_when_fewer_than_forty_packages_were_saved():
    assert "39" in check_search.judge(results_with([1] * 5), 39).warnings[0]
    assert not check_search.judge(results_with([1] * 5), 40).warnings


def test_run_prints_the_top_five(monkeypatch, tmp_path, capsys):
    path = tmp_path / "packages.json"
    names = ["polars", "flask", "requests", "arrow", "django", "extra"]
    packages = [{"ecosystem": "pypi", "name": n, "summary": n} for n in names]
    common.save_data({"packages": packages, "failures": []}, path)
    monkeypatch.setattr(embeddings, "load_model", lambda: None)
    monkeypatch.setattr(embeddings, "embed", lambda model, texts: [[1.0, 0.0] for _ in texts])
    check_search.run(path)
    output = capsys.readouterr().out
    assert "5. " in output and "6. " not in output
    assert "first expected package: rank" in output


def test_missing_data_fails_with_the_check_to_run_first(tmp_path):
    result = check_search.run(tmp_path / "nothing.json")
    assert not result.passed and "spike.check_data" in result.problem and result.fallback


def test_model_that_cannot_load_fails_plainly(monkeypatch, tmp_path):
    path = tmp_path / "packages.json"
    common.save_data({"packages": [], "failures": []}, path)

    def broken():
        raise embeddings.ModelError("The search model could not be loaded.")

    monkeypatch.setattr(embeddings, "load_model", broken)
    result = check_search.run(path)
    assert not result.passed and "could not be loaded" in result.problem


def test_ranks_are_reported_as_a_measurement():
    result = check_search.judge(results_with([2, 3, 1, 1, 6]), 40)
    assert result.measurements["first expected ranks"] == "2, 3, 1, 1, 6"
