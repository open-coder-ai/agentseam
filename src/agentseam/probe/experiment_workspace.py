#!/usr/bin/env python3
"""The scratch directory a trial runs in, made so the agent under test can write to it."""

from __future__ import annotations

import contextlib
import os
import secrets
import tempfile

#: Name collisions tolerated before giving up: with 64 random bits, one is already news.
_ATTEMPTS = 100


def _mkdir_new(prefix):
    path = os.path.join(tempfile.gettempdir(), prefix + secrets.token_hex(8))
    os.mkdir(path)
    return path


def make_workspace(prefix, *, windows=os.name == "nt"):
    """A new, uniquely named directory under the system temp directory.

    Not `tempfile.mkdtemp` on Windows: CPython 3.12.4+ turns its 0o700 into an owner-only ACL,
    which an agent's restricted-token sandbox cannot write through (Codex: "Access is denied").
    A default-mode `os.mkdir` inherits the per-user TEMP directory's ACL instead.
    """
    if not windows:
        return tempfile.mkdtemp(prefix=prefix)
    for _ in range(_ATTEMPTS - 1):
        with contextlib.suppress(FileExistsError):
            return _mkdir_new(prefix)
    return _mkdir_new(prefix)
