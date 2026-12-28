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

# A code span opens and closes with backtick runs of the same length; a run
# with no partner of its own length is literal text (CommonMark 6.1). The
# lookarounds keep a longer run from matching as a shorter one, so "``x`"
# stays prose.
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")

# A fence is three or more backticks or tildes. A backtick fence's info string
# cannot contain a backtick, so "```x```" is a code span, not a fence.
FENCE = re.compile(r"\s*(`{3,}|~{3,})(.*)")


def _opens(line: str) -> str:
    """Return the fence that `line` opens, or "" when it opens none."""
    m = FENCE.fullmatch(line)
    if not m or (m.group(1)[0] == "`" and "`" in m.group(2)):
        return ""
    return m.group(1)


def _closes(line: str, fence: str) -> bool:
    """Whether `line` closes a block opened by `fence`.

    Only a run of the same character, at least as long, with nothing after
    it, closes the block; a shorter run inside it is part of the code.
    """
    run = line.strip()
    return len(run) >= len(fence) and run == fence[0] * len(run)


def prose_lines(text: str) -> list[str]:
    """Return the lines of `text` with code spans and fenced blocks blanked."""
    lines: list[str] = []
    fence = ""  # the opening fence while inside a fenced block
    for line in text.splitlines():
        if fence:
            if _closes(line, fence):
                fence = ""
            lines.append("")
        elif opened := _opens(line):
            fence = opened
            lines.append("")
        else:
            lines.append(INLINE_CODE.sub(" ", line))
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
