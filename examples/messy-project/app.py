"""Main application entry point."""

# TODO: add proper logging configuration
import os
import sys

# FIXME: this global state is a problem in multi-threaded use
_config = {}


def load_config(path: str) -> dict:
    """Load application config from path."""
    # TODO: validate config schema before returning
    with open(path) as f:
        import json
        return json.load(f)


def connect_db(url: str):
    """Connect to database."""
    # FIXME: connection is never closed, will leak resources
    import sqlite3
    return sqlite3.connect(url)


def process_data(items: list) -> list:
    """Process a list of data items."""
    # HACK: temporary workaround for the upstream bug in pycrypto
    result = []
    for item in items:
        # TODO: add input validation here
        result.append(item)
    return result


def encrypt_payload(data: bytes) -> bytes:
    """Encrypt payload using pycrypto (deprecated)."""
    # FIXME: pycrypto has known CVEs, migrate to pycryptodome
    from Crypto.Cipher import AES  # noqa: S413
    # TODO: load key from environment instead of hardcoding
    key = b"sixteen byte key"
    cipher = AES.new(key, AES.MODE_ECB)
    return cipher.encrypt(data)


if __name__ == "__main__":
    # XXX: main() not implemented yet
    print("hello world")
