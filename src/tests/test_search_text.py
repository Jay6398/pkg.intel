from src.search import text


def test_joins_name_summary_and_keywords():
    built = text.build_text("rich", "Pretty output", ["terminal", "colour"])
    assert built == "rich. Pretty output. terminal, colour"


def test_leaves_out_missing_parts():
    assert text.build_text("protobuf", None, []) == "protobuf"
    assert text.build_text("protobuf", None, None) == "protobuf"


def test_marker_holds_model_and_text():
    assert text.embedded_from("model-a", "rich. s") == "model-a\nrich. s"
