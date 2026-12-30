"""SentinelOps package root and CLI entrypoint."""

# NOTE: Re-exporting `create_app` here loads `sentinelops.app` whenever any
# submodule under `sentinelops` is imported. Keep this file free of runtime
# side effects, and remove this re-export if circular imports or slow test
# collection ever become an issue (use `sentinelops.app:create_app` instead).
from sentinelops.app import create_app

__all__ = ["create_app", "main"]


def main() -> None:
    print("Hello from sentinelops!")
