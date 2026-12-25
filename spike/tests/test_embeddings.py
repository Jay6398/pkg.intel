from spike import embeddings


def test_text_has_name_summary_and_keywords():
    package = {"name": "arrow", "summary": "Better dates", "keywords": ["date", "time"]}
    assert embeddings.build_text(package) == "arrow. Better dates. date, time"


def test_empty_values_are_left_out():
    assert embeddings.build_text({"name": "x", "summary": None, "keywords": None}) == "x"
    assert embeddings.build_text({"name": "x", "summary": "", "keywords": []}) == "x"


def test_rank_puts_the_most_similar_first():
    vectors = [[0.0, 1.0], [2.0, 0.0], [1.0, 1.0]]
    ranked = embeddings.rank([1.0, 0.0], vectors, ["a", "b", "c"])
    assert [label for label, _ in ranked] == ["b", "c", "a"]
    assert round(ranked[0][1], 3) == 1.0
