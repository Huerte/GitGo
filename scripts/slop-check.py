"""Check changed or tracked files for banned AI-filler phrases and runtime punctuation slop."""
from pathlib import Path
import re
import sys

BLOCKLIST = re.compile(
    r"—"
    r"|\b(seamless|seamlessly|robust|powerful|effortless|effortlessly|comprehensive|"
    r"streamline|leverage|utilize|supercharge|elevate|unlock|empower|journey|landscape|"
    r"cutting-edge|game-changing|game-changer|blazing|delve|crucial|pivotal|tapestry|"
    r"testament|moreover|furthermore|notably|state-of-the-art)\b"
    r"|ensure that|in order to|it's worth noting|please note|make sure to|everything you need"
    r"|Run:  ",
    re.IGNORECASE,
)

TARGETS = [
    Path("src"),
    Path("README.md"),
    Path("CONTRIBUTING.md"),
    Path("docs/first-contribution.md"),
]


def iter_files():
    for target in TARGETS:
        if target.is_file():
            yield target
        elif target.is_dir():
            for path in sorted(target.rglob("*.py")):
                yield path


def main():
    hits = []
    for path in iter_files():
        text = path.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            match = BLOCKLIST.search(line)
            if match:
                hits.append(f"{path}:{lineno}: matched {match.group(0)!r}")

    if hits:
        for item in hits:
            print(item, file=sys.stderr)
        return 1
    print("slop-check: 0 hits")
    return 0


if __name__ == "__main__":
    sys.exit(main())

