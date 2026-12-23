"""Read-only access to the operational database and consistent snapshots.

Guarantees:
- the operational database is opened with ``mode=ro`` and ``query_only``;
- the ELT reads from a temporary snapshot made with the SQLite backup API,
  so it sees one consistent state even while the pipeline is writing;
- a SHA-256 fingerprint is taken before and after a build, and the build
  fails if the operational database changed.
"""
from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FileFingerprint:
    """Identity of a file at a point in time."""

    path: str
    size: int
    mtime_ns: int
    sha256: str

    def as_dict(self) -> dict:
        return {"path": self.path, "size": self.size, "mtime_ns": self.mtime_ns, "sha256": self.sha256}


def open_readonly(path: str | Path) -> sqlite3.Connection:
    """Open a SQLite database strictly read-only."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"database not found: {path}")
    conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")
    conn.row_factory = sqlite3.Row
    return conn


def fingerprint(path: str | Path) -> FileFingerprint:
    """Hash a file (streamed) and record its size and modification time."""
    path = Path(path)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    stat = path.stat()
    return FileFingerprint(str(path), stat.st_size, stat.st_mtime_ns, digest.hexdigest())


def make_snapshot(source: str | Path, destination: str | Path) -> Path:
    """Copy the live database to a snapshot with the SQLite backup API.

    The backup runs in short steps and restarts cleanly if the source is
    written concurrently, so it is safe while the producer/consumer run.
    """
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination.unlink()
    src = open_readonly(source)
    dst = sqlite3.connect(destination)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return destination


def assert_unchanged(before: FileFingerprint, after: FileFingerprint) -> None:
    """Raise if the operational database changed during the build."""
    if before != after:
        raise RuntimeError(
            "operational database changed during the analytics build: "
            f"before={before.as_dict()} after={after.as_dict()}"
        )
