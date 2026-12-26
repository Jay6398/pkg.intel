from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db import models, risk_store
from src.fetchers import http, osv
from src.jobs import refresh_risk, score_risk
from src.tests.fakes import store_package

BAD = osv.Vulnerability("GHSA-1", "high", ">=0", None, None)


def fake_osv(found):
    """Stands in for osv.find. Records which packages were asked about."""
    def find(packages, stats):
        find.asked = packages
        if isinstance(found, Exception):
            raise found
        return {(e, n): found.get(n, []) for e, n, _ in packages if found.get(n, []) is not None}
    return find


def fake_trees(answer=(0, 0), version=None):
    """Stands in for depsdev.newest_tree. `version` is the one the tree is from, if earlier."""
    def tree(ecosystem, name, current, stats, newer_than=None):
        tree.asked.append(name)
        if isinstance(answer, Exception):
            raise answer
        return None if answer is None else (version or current, *answer)
    tree.asked = []
    return tree


def refresh(engine, found, tree=None):
    return refresh_risk.run(engine, find=fake_osv(found), tree=tree or fake_trees())


def rows(engine, model):
    with Session(engine) as session:
        return session.scalars(select(model).order_by(model.id)).all()


def test_new_vulnerabilities_are_stored_and_counted(engine, capsys):
    store_package(engine, "bad")
    store_package(engine, "good")
    assert refresh(engine, {"bad": [BAD]}) == 0
    assert [(v.osv_id, v.severity) for v in rows(engine, models.Vulnerability)] == [
        ("GHSA-1", "high")]
    assert [p.vulns_version for p in rows(engine, models.Package)] == ["1.0", "1.0"]
    output = capsys.readouterr().out
    assert "bad" in output and "1 open (highest: high)" in output
    assert "Checked: 2   Failed: 0   New vulnerabilities: 1" in output
    run = rows(engine, models.IngestRun)[0]
    assert (run.job_name, run.status, run.packages_updated, run.new_vulnerabilities) == (
        "refresh_risk", "success", 2, 1)


def test_a_repeat_adds_nothing(engine):
    store_package(engine, "bad")
    refresh(engine, {"bad": [BAD]})
    refresh(engine, {"bad": [BAD]})
    assert len(rows(engine, models.Vulnerability)) == 1
    assert rows(engine, models.IngestRun)[-1].new_vulnerabilities == 0


def test_gone_vulnerabilities_are_removed(engine):
    store_package(engine, "bad")
    refresh(engine, {"bad": [BAD]})
    refresh(engine, {})
    assert rows(engine, models.Vulnerability) == []


def test_a_failed_lookup_keeps_what_is_stored(engine):
    store_package(engine, "bad")
    store_package(engine, "good")
    refresh(engine, {"bad": [BAD]})
    store_package(engine, "bad", version="2.0")
    assert refresh(engine, {"bad": None}) == 0
    assert len(rows(engine, models.Vulnerability)) == 1
    assert rows(engine, models.Package)[0].vulns_version == "1.0"
    assert rows(engine, models.IngestRun)[-1].status == "partial"


def test_an_unreachable_source_changes_nothing(engine, capsys):
    store_package(engine, "bad")
    refresh(engine, {"bad": [BAD]})
    assert refresh(engine, http.FetchError("could not connect")) == 1
    assert len(rows(engine, models.Vulnerability)) == 1
    assert rows(engine, models.IngestRun)[-1].status == "failed"
    assert "could not connect" in capsys.readouterr().out


def test_stubs_are_not_asked_about(engine):
    store_package(engine, "app", dependencies={"needed": None})
    find = fake_osv({})
    refresh_risk.run(engine, find=find, tree=fake_trees())
    assert find.asked == [("pypi", "app", "1.0")]


def test_unpublished_dependency_lists_are_reported(engine, capsys):
    store_package(engine, "opaque", dependencies=None)
    refresh(engine, {})
    assert "Dependency list not published: 1 (pypi: opaque)" in capsys.readouterr().out


def test_no_packages_is_a_problem(engine, capsys):
    assert refresh(engine, {}) == 1
    assert "Next step:" in capsys.readouterr().out


def test_new_means_not_stored_for_that_package_before(engine):
    store_package(engine, "bad")
    package_id = rows(engine, models.Package)[0].id
    assert risk_store.replace_vulnerabilities(engine, package_id, "1.0", [BAD]) == 1
    assert risk_store.replace_vulnerabilities(engine, package_id, "1.0", [BAD]) == 0


def stored(engine, name="app"):
    return next(p for p in rows(engine, models.Package) if p.name == name)


def depth_reason(engine, name="app"):
    return next(r for r in stored(engine, name).risk_reasons if r["part"] == "depth")


def test_packages_are_scored_and_stubs_are_not(engine, capsys):
    store_package(engine, "app", dependencies={"needed": None})
    refresh(engine, {"app": [BAD]}, fake_trees((12, 2)))
    app, needed = stored(engine), stored(engine, "needed")
    assert app.risk_score >= 34 and len(app.risk_reasons) == 5
    assert (app.tree_package_count, app.tree_depth, app.tree_version) == (12, 2, "1.0")
    assert needed.risk_score is None and needed.risk_reasons is None
    assert "12 packages, 2 levels" in capsys.readouterr().out


def test_a_tree_is_only_asked_again_after_a_new_release(engine):
    store_package(engine, "app")
    tree = fake_trees()
    refresh(engine, {}, tree)
    refresh(engine, {}, tree)
    assert tree.asked == ["app"]
    store_package(engine, "app", version="2.0")
    refresh(engine, {}, tree)
    assert tree.asked == ["app", "app"]


def test_a_failed_tree_request_keeps_what_is_stored(engine):
    store_package(engine, "app")
    refresh(engine, {}, fake_trees((4, 2)))
    store_package(engine, "app", version="2.0")
    refresh(engine, {}, fake_trees(http.FetchError("HTTP 503")))
    assert (stored(engine).tree_package_count, stored(engine).tree_version) == (4, "1.0")
    assert depth_reason(engine)["text"].endswith("(from version 1.0)")
    assert rows(engine, models.IngestRun)[-1].status == "partial"


def test_depth_is_unknown_when_the_dependency_list_is(engine):
    store_package(engine, "app", dependencies=None)
    refresh(engine, {}, fake_trees((0, 0)))
    assert depth_reason(engine)["points"] is None


def test_an_old_vulnerability_check_counts_as_not_checked(engine):
    store_package(engine, "app")
    refresh(engine, {})
    store_package(engine, "app", version="2.0")
    assert score_risk.run(engine) == 0
    assert stored(engine).risk_reasons[0]["points"] is None


def test_score_risk_needs_no_internet(engine, capsys, monkeypatch):
    def no_requests(*args, **options):
        raise AssertionError("a request was made")

    monkeypatch.setattr(http, "request", no_requests)
    store_package(engine, "app", organisation="org")
    assert score_risk.run(engine) == 0
    assert "Scored: 1   High: 0   Medium: 0   Low: 1" in capsys.readouterr().out
    assert stored(engine).risk_reasons[1]["text"] == "Owned by an organisation"


def test_a_tree_from_an_earlier_version_is_named_and_asked_again(engine, capsys):
    store_package(engine, "app", version="2.0")
    tree = fake_trees((4, 2), version="1.9")
    refresh(engine, {}, tree)
    refresh(engine, {}, tree)
    assert stored(engine).tree_version == "1.9" and tree.asked == ["app", "app"]
    assert depth_reason(engine)["text"] == "4 packages in the tree, 2 levels (from version 1.9)"
    assert "4 packages, 2 levels (from version 1.9)" in capsys.readouterr().out


def test_no_tree_at_all_stays_unknown(engine):
    store_package(engine, "app")
    refresh(engine, {}, fake_trees(None))
    assert depth_reason(engine)["points"] is None
