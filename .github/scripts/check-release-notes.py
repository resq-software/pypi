#!/usr/bin/env python3
# Copyright 2026 ResQ Systems, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Check a GitHub release body before it is published.

Usage: check-release-notes.py NOTES.md

Exits 1, printing line numbers and the kind of problem but never the
matching text, when:

  * anywhere in the body, code included, it cites a repository at a commit
    (`<org>/<repo>@<sha>`), or
  * its prose contains a denied term. Prose is everything outside backticks:
    an exact identifier in backticks may contain a denied term, such as a
    function name.

Called by the build job in .github/workflows/publish.yml before anything is
uploaded.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ANYWHERE = {
    "repository reference": re.compile(
        r"resq-software/[A-Za-z0-9_.-]+@[0-9a-f]{7,40}", re.IGNORECASE
    ),
}

# Checked against prose only. `autonom` also catches autonomy; `crypto` is a
# whole word so "cryptographic" passes; `deployed` is a whole word so
# "deployment" passes; `AI` is case-sensitive and a whole word.
PROSE = [
    re.compile(
        r"autonom|swarm|blockchain|on-?chain|\bcrypto\b|cryptocurrenc|hardware[- ]agnostic"
        r"|solana|tactical|kinetic|deployment ready|\bdeployed\b|in the field|fleet",
        re.IGNORECASE,
    ),
    re.compile(r"\bAI\b"),
]

INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")


def prose_lines(text: str) -> list[str]:
    """Return the lines of `text` with code spans and fenced blocks blanked."""
    lines: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            lines.append("")
            continue
        lines.append("" if fenced else INLINE_CODE.sub(" ", line))
    return lines


def problems(text: str) -> list[tuple[int, str]]:
    """Return (line number, kind) for every problem in `text`."""
    found: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        found += [(number, kind) for kind, rx in ANYWHERE.items() if rx.search(line)]
    for number, line in enumerate(prose_lines(text), start=1):
        if any(rx.search(line) for rx in PROSE):
            found.append((number, "denied term"))
    return sorted(set(found))


def main(argv: list[str]) -> int:
    """Check the file named in argv[1]; return the process exit status."""
    args = argv[1:]
    if len(args) != 1:
        print("usage: check-release-notes.py NOTES.md", file=sys.stderr)
        return 2
    found = problems(Path(args[0]).read_text(encoding="utf-8"))
    for number, kind in found:
        print(f"line {number}: {kind}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
