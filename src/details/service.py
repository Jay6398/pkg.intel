"""Finds one package and puts its facts together for the package page."""
from src.db import package_store
from src.graph.service import NotTracked
from src.risk import config as risk_config
from src.risk import score as risk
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


def package_details(engine, ecosystem, name):
    """What is stored about one package. A stub has only its name."""
    row = find(engine, ecosystem, name)
    total = None if row.risk_score is None else int(row.risk_score)
    return {
        "ecosystem": row.ecosystem, "name": row.name, "loaded": not row.is_stub,
        "version": row.latest_version, "summary": row.summary, "size_mb": row.size_mb,
        "direct_dependency_count": row.direct_dependency_count, "last_release": row.last_release,
        "risk_score": total, "risk_label": risk.label(total),
        "risk_reasons": with_most(row.risk_reasons or []),
    }
