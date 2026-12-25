from contextlib import contextmanager

from src.spike import cleanup


class FakeResult:
    def __init__(self, value):
        self.value = value

    def scalar(self):
        return self.value


class FakeEngine:
    """Records the SQL instead of running it, and pretends the spike table exists."""

    def __init__(self, exists=True):
        self.exists = exists
        self.statements = []

    @contextmanager
    def begin(self):
        yield self

    def execute(self, statement):
        sql = str(statement)
        self.statements.append(sql)
        if "count(*)" in sql:
            return FakeResult(40)
        return FakeResult("spike" if self.exists else None)


def changing(engine):
    return [s for s in engine.statements if not s.startswith("SELECT")]


def test_preview_deletes_nothing():
    engine = FakeEngine()
    text = "\n".join(cleanup.cleanup(engine, delete=False))
    assert changing(engine) == []
    assert "spike.sample_package" in text and "40" in text and "--delete" in text


def test_delete_names_only_the_spike_table_and_schema():
    engine = FakeEngine()
    cleanup.cleanup(engine, delete=True)
    assert changing(engine) == ["DROP TABLE spike.sample_package", "DROP SCHEMA spike"]
    assert not any("CASCADE" in s for s in engine.statements)


def test_nothing_to_delete():
    engine = FakeEngine(exists=False)
    text = "\n".join(cleanup.cleanup(engine, delete=True))
    assert changing(engine) == [] and "Nothing" in text
