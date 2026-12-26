"""Small helpers shared by the app's modules."""
import re

import truststore
from dotenv import load_dotenv

from src import config


def load_settings():
    """Read .env into the environment. Values already set are kept."""
    load_dotenv(config.ROOT_DIR / ".env")


def setup():
    """Call once at the start of every command."""
    load_settings()
    # Antivirus software re-signs web traffic. This makes Python trust what Windows trusts.
    truststore.inject_into_ssl()


def problem(text, next_step):
    """Print what went wrong and what to do. Returns the exit code."""
    print(f"Problem: {text}\nNext step: {next_step}")
    return 1


def hide_passwords(text):
    """Remove database addresses and passwords from an error message."""
    text = re.sub(r"[\w+]+://\S*@\S*", "<database address>", text)
    return re.sub(r"password=\S+", "password=***", text)


def database_place(engine):
    """Where the database is, without the user name or password."""
    return f"{engine.url.host}:{engine.url.port or 5432}"


def describe_database_error(engine, error):
    """A plain message with the server and port, never the password."""
    first_line = (str(error).strip().splitlines() or [type(error).__name__])[0]
    return f"The database at {database_place(engine)} failed: {hide_passwords(first_line)}"
