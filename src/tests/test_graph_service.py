import pytest
from sqlalchemy import update

from src.db import graph_store, models
from src.graph import service
from src.tests.fakes import store_links


def names_linked(engine, ecosystem):
    """The stored links of one ecosystem, as (from name, to name)."""
    packages, links = graph_store.read_graph(engine, ecosystem)
    name_of = {row.id: row.name for row in packages}
    return sorted((name_of[a], name_of[b]) for a, b in links)


def test_reads_one_ecosystem(engine):
    store_links(engine, {"app": ["lib"]})
    store_links(engine, {"web": ["ms"]}, ecosystem="npm")
    packages, _ = graph_store.read_graph(engine, "pypi")
    assert sorted(row.name for row in packages) == ["app", "lib"]
    assert names_linked(engine, "pypi") == [("app", "lib")]


def test_development_links_are_skipped(engine):
    store_links(engine, {"app": ["lib"]})
    with engine.begin() as connection:
        connection.execute(update(models.PackageDependency).values(is_dev_only=True))
    assert names_linked(engine, "pypi") == []


@pytest.mark.parametrize("ecosystem,stored,asked", [
    ("pypi", "typing-extensions", "typing-extensions"),
    ("pypi", "typing-extensions", "Typing_Extensions"),
    ("npm", "JSONStream", "jsonstream"),
    ("npm", "@types/node", "@types/node"),
])
def test_finds_a_package_by_its_name(engine, ecosystem, stored, asked):
    store_links(engine, {stored: []}, ecosystem=ecosystem)
    packages, _ = graph_store.read_graph(engine, ecosystem)
    assert service.find(packages, ecosystem, asked).name == stored


def test_exact_name_wins(engine):
    store_links(engine, {"JSONStream": [], "jsonstream": []}, ecosystem="npm")
    packages, _ = graph_store.read_graph(engine, "npm")
    assert service.find(packages, "npm", "jsonstream").name == "jsonstream"


def test_unstored_name(engine):
    store_links(engine, {"app": []})
    packages, _ = graph_store.read_graph(engine, "pypi")
    with pytest.raises(service.NotTracked):
        service.find(packages, "pypi", "nothing")


def test_blast_radius_links(engine):
    store_links(engine, {"app": ["lib"], "lib": ["core"], "other": ["else"]})
    answer = service.blast_radius(engine, "pypi", "core")
    assert answer["links"] == [{"from": "app", "to": "lib"}, {"from": "lib", "to": "core"}]
