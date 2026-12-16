"""Classifying and displaying Git command lines, for --show-git and --dry-run."""
import re

_URL_CREDENTIALS = re.compile(r"(://)[^/@\s]+@")
_ALWAYS_READ_ONLY = frozenset({
    "rev-parse", "status", "log", "diff", "ls-files", "ls-remote", "for-each-ref",
    "rev-list", "merge-base", "show-ref", "show", "check-ref-format", "check-ignore", "cat-file",
})


def is_read_only(command):
    """True only for Git commands known not to change anything. Unknown means False."""
    if not isinstance(command, list) or not command or command[0] != "git":
        return False
    args = list(command[1:])
    while args and args[0] in ("--no-optional-locks", "-c"):
        del args[: 2 if args[0] == "-c" else 1]
    if not args:
        return False

    name, rest = args[0], args[1:]
    positional = [a for a in rest if not a.startswith("-")]
    flags = {a for a in rest if a.startswith("-")}

    if name in _ALWAYS_READ_ONLY:
        return True
    if name == "symbolic-ref":
        return len(positional) == 1 and not flags & {"-d", "--delete"}
    if name == "config":
        if flags & {"--unset", "--unset-all", "--add", "--replace-all", "--remove-section", "--rename-section"}:
            return False
        if flags & {"--get", "--get-all", "--get-regexp", "--list", "-l"}:
            return True
        return len(positional) == 1
    if name == "branch":
        if not rest:
            return True
        return bool(flags & {"--show-current", "--list", "--contains"}) and flags <= {
            "--show-current", "--list", "--contains", "-r", "-a", "-v", "-vv",
        }
    if name == "remote":
        return not rest or rest[0] in ("-v", "get-url", "show")
    if name == "stash":
        return bool(rest) and rest[0] in ("list", "show")
    if name == "tag":
        return not rest or rest[0] in ("-l", "--list")
    return False


def format_command(command):
    words = []
    for arg in command:
        if not arg or any(c.isspace() for c in arg):
            arg = '"' + arg.replace('"', '\\"') + '"'
        words.append(arg)
    return _URL_CREDENTIALS.sub(r"\1", " ".join(words))
