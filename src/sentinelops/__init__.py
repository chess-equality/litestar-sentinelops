"""SentinelOps package root and CLI entrypoint."""

from sentinelops.app import create_app

__all__ = ["create_app", "main"]


def main() -> None:
    print("Hello from sentinelops!")
