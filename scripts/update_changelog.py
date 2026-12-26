#!/usr/bin/env python3
"""Add a CHANGELOG.md entry for an automated domain-list update.

Usage: scripts/update_changelog.py 1.2.4

Compares the working copy of the vendored list with the committed one and
records how many domains were added and removed. Anything already listed
under [Unreleased] ships in this version too, so it moves into the new
section. Dependency-free, like bump_patch_version.py.
"""

import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = ROOT / "CHANGELOG.md"
DATA_PATH = "data/disposable_email_blocklist.conf"
UNRELEASED = "## [Unreleased]\n"


def parse_domains(text: str) -> set[str]:
    lines = (line.strip() for line in text.splitlines())
    return {line for line in lines if line and not line.startswith("#")}


def data_entry(old: str, new: str) -> str:
    before, after = parse_domains(old), parse_domains(new)
    added, removed = len(after - before), len(before - after)
    return f"- Updated the disposable domain list ({added} added, {removed} removed)."


def add_release(changelog: str, version: str, date: str, entry: str) -> str:
    if f"## [{version}]" in changelog:
        raise ValueError(f"CHANGELOG.md already has an entry for {version}")
    head, marker, rest = changelog.partition(UNRELEASED)
    if not marker:
        raise ValueError("CHANGELOG.md has no [Unreleased] section")

    next_release = re.search(r"^## \[", rest, re.MULTILINE)
    split = next_release.start() if next_release else len(rest)
    pending, older = rest[:split].strip(), rest[split:]

    if re.search(r"^### Changed\n+", pending, re.MULTILINE):
        body = re.sub(
            r"^### Changed\n+",
            lambda _: f"### Changed\n\n{entry}\n",
            pending,
            count=1,
            flags=re.MULTILINE,
        )
    else:
        body = f"### Changed\n\n{entry}" + (f"\n\n{pending}" if pending else "")

    return f"{head}{marker}\n## [{version}] - {date}\n\n{body}\n\n{older}"


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: update_changelog.py VERSION", file=sys.stderr)
        return 2

    old = subprocess.run(
        ["git", "show", f"HEAD:{DATA_PATH}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        encoding="utf-8",
    ).stdout
    new = (ROOT / DATA_PATH).read_text(encoding="utf-8")
    today = datetime.now(UTC).date().isoformat()

    try:
        updated = add_release(
            CHANGELOG.read_text(encoding="utf-8"),
            sys.argv[1],
            today,
            data_entry(old, new),
        )
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr)
        return 1

    CHANGELOG.write_text(updated, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
