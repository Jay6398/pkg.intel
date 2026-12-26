"""The text that stands for a package."""


def build_text(name, summary, keywords):
    """Name, summary and keywords as one piece of text. Missing parts are left out."""
    parts = [name, summary, ", ".join(keywords or [])]
    return ". ".join(part for part in parts if part)


def embedded_from(model_name, text):
    """What an embedding was made from. When this changes, it must be made again."""
    return f"{model_name}\n{text}"
