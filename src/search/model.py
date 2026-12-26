"""Loads the search model and turns text into embeddings (lists of numbers)."""
from src import config


class ModelError(Exception):
    """The search model cannot be loaded."""


def load_model():
    """Use the copy on this computer. Download it only if there is none."""
    try:
        # Imported here because it is slow, and HF_HOME from .env must be read first.
        from sentence_transformers import SentenceTransformer

        try:
            return SentenceTransformer(config.MODEL_NAME, device="cpu", local_files_only=True)
        except OSError:  # no local copy yet
            return SentenceTransformer(config.MODEL_NAME, device="cpu", local_files_only=False)
    except Exception as error:
        raise ModelError(
            "The search model could not be loaded. Check the internet connection "
            "and that HF_HOME in .env can be written to."
        ) from error


def embed(model, texts):
    """One list of numbers for each text."""
    return [[float(number) for number in vector] for vector in model.encode(list(texts))]
