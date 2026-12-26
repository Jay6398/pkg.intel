"""Finds one package and puts its facts together for the package page."""
from src import config
from src.db import package_store
from src.graph.service import NotTracked
from src.risk import config as risk_config
from src.risk import score as risk
from src.search import engine as search_engine
from src.search import names


def find(engine, ecosystem, name):
    """The stored package meant by this name: exactly, else by the ecosystem's naming rules."""
    row = package_store.get_package(engine, ecosystem, name)
    if row:
        return row
    key = names.lookup_key(ecosystem, name)
    for stored in package_store.names(engine, ecosystem):
        if names.lookup_key(ecosystem, stored) == key:
            return package_store.get_package(engine, ecosystem, stored)
    raise NotTracked(name)


def with_most(reasons):
    """Add to each reason the most its part could add. Unknown parts are scaled out, as in scoring."""
    weights = risk_config.WEIGHTS
    known = sum(weights[reason["part"]] for reason in reasons if reason["points"] is not None)
    return [
        {**reason, "max": None if reason["points"] is None
         else risk.whole(weights[reason["part"]] * 100 / known)}
        for reason in reasons
    ]


SEVERITY_ORDER = ("critical", "high", "medium", "low", "unknown")  # worst first


def open_vulnerabilities(engine, row):
    """(checked, list). Rows from an earlier version are not sent as if they were current."""
    if row.vulns_version is None or row.vulns_version != row.latest_version:
        return False, []
    found = [
        {"id": item.osv_id, "severity": item.severity if item.severity in SEVERITY_ORDER
         else "unknown", "fixed_version": item.fixed_version}
        for item in package_store.vulnerabilities(engine, row.id)
    ]
    return True, sorted(found, key=lambda item: SEVERITY_ORDER.index(item["severity"]))


def maintainers(engine, package_id):
    return [{"name": name, "organisation": organisation}
            for name, organisation in package_store.maintainers(engine, package_id)]


def similar(engine, row):
    found = search_engine.similar(engine, row.ecosystem, row.name, row.embedding,
                                  config.SIMILAR_COUNT)
    return [{"name": item.name, "size_mb": item.size_mb,
             "direct_dependency_count": item.direct_dependency_count,
             "risk_score": item.risk_score, "risk_label": item.risk_label} for item in found]


def package_details(engine, ecosystem, name):
    """What is stored about one package. A stub has only its name."""
    row = find(engine, ecosystem, name)
    total = None if row.risk_score is None else int(row.risk_score)
    checked, found = open_vulnerabilities(engine, row)
    return {
        "ecosystem": row.ecosystem, "name": row.name, "loaded": not row.is_stub,
        "version": row.latest_version, "summary": row.summary, "size_mb": row.size_mb,
        "direct_dependency_count": row.direct_dependency_count, "last_release": row.last_release,
        "risk_score": total, "risk_label": risk.label(total),
        "risk_reasons": with_most(row.risk_reasons or []),
        "maintainers": maintainers(engine, row.id),
        "vulnerabilities_checked": checked, "vulnerabilities": found,
        "similar": similar(engine, row),
    }
