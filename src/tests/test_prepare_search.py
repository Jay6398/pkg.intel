import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from src import config
from src.db import models, store
from src.jobs import prepare_search
from src.search.model import ModelError
from src.tests.fakes import FakeModel, package


def prepare(engine, fake=None):
    fake = fake or FakeModel()
    return prepare_search.run(engine, lambda: fake), fake


def stored(engine, name):
    with Session(engine) as session:
        return session.scalar(select(models.Package).filter_by(name=name))


def test_prepares_full_packages_and_skips_stubs(engine, capsys):
    store.save_package(engine, package("rich", keywords=["terminal"], dependencies={"six": None}))
    code, fake = prepare(engine)
    assert code == 0 and fake.texts == ["rich. s. terminal"]
    assert stored(engine, "rich").embedded_from == f"{config.MODEL_NAME}\nrich. s. terminal"
    assert stored(engine, "rich").embedding is not None
    assert stored(engine, "six").embedding is None
    assert "Prepared: 1   Already up to date: 0   Stubs skipped: 1   Failed: 0" in (
        capsys.readouterr().out
    )


def test_second_run_prepares_nothing_and_loads_no_model(engine, capsys):
    store.save_package(engine, package("rich"))
    prepare(engine)

    def no_model():
        raise AssertionError("the model is not needed")

    assert prepare_search.run(engine, no_model) == 0
    assert "Prepared: 0   Already up to date: 1" in capsys.readouterr().out


def test_only_the_changed_package_is_prepared_again(engine):
    store.save_package(engine, package("rich"))
    store.save_package(engine, package("click"))
    prepare(engine)
    store.save_package(engine, package("click", summary="new words"))
    _, fake = prepare(engine)
    assert fake.texts == ["click. new words"]


def test_a_new_model_prepares_everything_again(engine, monkeypatch):
    store.save_package(engine, package("rich"))
    prepare(engine)
    monkeypatch.setattr(config, "MODEL_NAME", "another-model")
    _, fake = prepare(engine)
    assert len(fake.texts) == 1


def test_a_package_with_only_a_name(engine):
    store.save_package(engine, package("protobuf", summary=None))
    _, fake = prepare(engine)
    assert fake.texts == ["protobuf"]


def test_one_failure_does_not_stop_the_others(engine, capsys):
    store.save_package(engine, package("bad"))
    store.save_package(engine, package("good"))
    code, _ = prepare(engine, FakeModel(fails_on="bad"))
    assert code == 0 and stored(engine, "good").embedding is not None
    assert "Prepared: 1" in capsys.readouterr().out


@pytest.mark.parametrize("fails_on,expected", [("rich", 1), (None, 0)])
def test_exit_code(engine, fails_on, expected):
    store.save_package(engine, package("rich"))
    assert prepare(engine, FakeModel(fails_on=fails_on))[0] == expected


def test_explains_a_model_that_cannot_be_loaded(engine, capsys):
    store.save_package(engine, package("rich"))

    def broken():
        raise ModelError("The search model could not be loaded.")

    assert prepare_search.run(engine, broken) == 1
    assert "Problem: The search model" in capsys.readouterr().out


def test_npm_packages_are_prepared_and_labelled(engine, capsys):
    store.save_package(engine, package("chalk", ecosystem="npm"))
    code, fake = prepare(engine)
    assert code == 0 and fake.texts == ["chalk. s"]
    assert "npm  chalk" in capsys.readouterr().out
