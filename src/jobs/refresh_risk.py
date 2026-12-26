"""Checks stored packages and scores their risk: python -m src.jobs.refresh_risk"""
from sqlalchemy.exc import OperationalError, ProgrammingError

from src import common
from src.db import risk_store, session, store
from src.fetchers import depsdev, http, osv
from src.jobs import score_risk
from src.risk.parts import plural

JOB_NAME = "refresh_risk"


def line(number, total, package, note):
    width = len(str(total))
    print(f"[{number:>{width}}/{total}] {package.ecosystem:<4} {package.name:<28} {note}",
          flush=True)


def describe(found):
    highest = max((item.severity for item in found), key=osv.ORDER.index)
    return f"{len(found)} open (highest: {highest})"


def check_vulnerabilities(engine, packages, find, stats, tally):
    """Ask about every package and store the answers. Failures are counted, not raised."""
    total = len(packages)
    print(f"Checking {total} packages for vulnerabilities...", flush=True)
    asked = [(p.ecosystem, p.name, p.latest_version) for p in packages]
    try:
        found = find(asked, stats)
    except osv.PROBLEMS as error:
        print(f"Vulnerabilities could not be checked: {common.hide_passwords(str(error))}")
        found = {}
    for number, package in enumerate(packages, start=1):
        key = (package.ecosystem, package.name)
        if key not in found:  # keep what is stored
            tally["failed"].add(key)
            continue
        tally["new"] += risk_store.replace_vulnerabilities(
            engine, package.id, package.latest_version, found[key])
        tally["checked"] += 1
        if found[key]:
            line(number, total, package, describe(found[key]))


def read_tree(engine, package, tree, stats):
    """Ask for one package's tree and store it. Returns the text for the progress line."""
    answer = tree(package.ecosystem, package.name, package.latest_version, stats,
                  newer_than=package.tree_version)
    if answer is None:
        return "no newer tree" if package.tree_version else "tree not known"
    version, count, levels = answer
    risk_store.save_tree(engine, package.id, version, count, levels)
    note = f"{plural(count, 'package')}, {plural(levels, 'level')}"
    return note if version == package.latest_version else f"{note} (from version {version})"


def read_trees(engine, packages, tree, stats, tally):
    """Skips packages whose stored tree is already for the current version."""
    waiting = [p for p in packages if p.tree_version != p.latest_version]
    print(f"Reading dependency trees for {len(waiting)} packages...", flush=True)
    for number, package in enumerate(waiting, start=1):
        try:
            note = read_tree(engine, package, tree, stats)
        except osv.PROBLEMS as error:  # keep what is stored
            tally["failed"].add((package.ecosystem, package.name))
            note = f"FAILED: {common.hide_passwords(str(error))}"
        line(number, len(waiting), package, note)


def status_for(tally, finished):
    if not finished or tally["checked"] == 0:
        return "failed"
    return "partial" if tally["failed"] else "success"


def check_and_record(engine, packages, find, tree, tally):
    """Run the checks inside a run record, which is closed even if the run is stopped."""
    run_id = store.start_run(engine, JOB_NAME)
    finished = False
    try:
        stats = http.new_stats()
        check_vulnerabilities(engine, packages, find, stats, tally)
        read_trees(engine, packages, tree, stats, tally)
        tally["scores"] = score_risk.score_all(engine)
        finished = True
    finally:  # runs also after Ctrl+C or an error
        store.finish_run(engine, run_id, tally["checked"], status_for(tally, finished),
                         new_vulnerabilities=tally["new"])


def print_summary(engine, tally):
    print(f"----\nChecked: {tally['checked']}   Failed: {len(tally['failed'])}   "
          f"New vulnerabilities: {tally['new']}")
    print(score_risk.summary(tally["scores"]))
    unpublished = risk_store.unpublished_dependencies(engine)
    if unpublished:
        names = ", ".join(f"{ecosystem}: {name}" for ecosystem, name in unpublished)
        print(f"Dependency list not published: {len(unpublished)} ({names})")


def run(engine, find=osv.find, tree=depsdev.newest_tree):
    """Returns the exit code: 0 if anything was checked."""
    tally = {"checked": 0, "failed": set(), "new": 0}
    try:
        packages = risk_store.checkable_packages(engine)
        if not packages:
            return common.problem("no packages are loaded.",
                                  "Load them with `python -m src.jobs.ingest`.")
        check_and_record(engine, packages, find, tree, tally)
        print_summary(engine, tally)
    except KeyboardInterrupt:
        return common.problem("the check was stopped.", "Run the same command again.")
    except OperationalError as error:
        return common.problem(common.describe_database_error(engine, error),
                              "Start the database, then try again.")
    except ProgrammingError as error:
        return common.problem(common.describe_database_error(engine, error),
                              "Update the tables with `python -m src.jobs.setup_database`.")
    if tally["checked"]:
        return 0
    return common.problem("nothing could be checked.", "Check the connection and try again.")


def main():
    common.setup()
    try:
        engine = session.make_engine()
    except session.DatabaseSettingError as error:
        return common.problem(str(error), "Copy the line from .env.example and fill it in.")
    return run(engine)


if __name__ == "__main__":
    raise SystemExit(main())
