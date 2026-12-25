"""Turns packages and queries into embeddings (lists of numbers) and compares them."""
import numpy

from src.spike import config


class ModelError(Exception):
    """Raised when the search model cannot be loaded."""


def build_text(package):
    """The text that stands for a package: name, summary and keywords."""
    keywords = ", ".join(package.get("keywords") or [])
    parts = [package["name"], package.get("summary"), keywords]
    return ". ".join(part for part in parts if part)


def load_model():
    # Imported here because it is slow, and HF_HOME must be set before it runs.
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(config.MODEL_NAME, device="cpu")
    except Exception as error:
        # Library errors span several lines. Join them, so the whole cause is shown.
        cause = " ".join(str(error).split()).rstrip(".")
        raise ModelError(
            f"The search model could not be loaded: {cause}. "
            "Check the internet connection and that HF_HOME in .env can be written to."
        ) from error


def embed(model, texts):
    return model.encode(list(texts))


def rank(query_vector, vectors, labels):
    """Labels with their cosine similarity to the query, most similar first."""
    query = numpy.asarray(query_vector, dtype=float)
    matrix = numpy.asarray(vectors, dtype=float)
    lengths = numpy.linalg.norm(matrix, axis=1) * numpy.linalg.norm(query)
    scores = matrix @ query / numpy.where(lengths == 0, 1, lengths)
    order = numpy.argsort(-scores)
    return [(labels[i], float(scores[i])) for i in order]
