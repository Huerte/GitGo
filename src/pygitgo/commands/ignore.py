"""`gitgo ignore`: add patterns to .gitignore and untrack files that already match."""
import os
import re
from pathlib import Path

from pygitgo.commands.git_core import ensure_inside_git_repository
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.cli_io import confirm, info, success, warning, write
from pygitgo.utils.executor import err_text, extract_stdout, run_command
from pygitgo.utils.repo_context import repo_context
from pygitgo.utils.safety import find_sensitive

_GLOB_CHARS = re.compile(r"([\\*?\[\]])")
_CHUNK = 100


def _escape(path):
    escaped = _GLOB_CHARS.sub(r"\\\1", path)
    if escaped.startswith(("#", "!")):
        escaped = "\\" + escaped
    return escaped


def to_pattern(argument, toplevel, cwd):
    """Turn a command-line argument into a line for the root .gitignore.

    A bare name keeps Git's usual meaning and matches at any depth. Anything
    with a folder in it is relative to where the user is standing, so it is
    rewritten relative to the repository root.
    """
    raw = argument.replace("\\", "/") if os.name == "nt" else argument
    if not raw.strip() or "\n" in raw or "\r" in raw:
        raise GitGoError("A pattern cannot be empty or contain a line break.")

    negate = ""
    target = Path(cwd) / raw
    exists = os.path.lexists(str(target))
    if raw.startswith("!") and not exists:
        negate, raw = "!", raw[1:]
        target = Path(cwd) / raw

    body = raw.rstrip("/")
    is_dir = raw.endswith("/") or (exists and target.is_dir() and not target.is_symlink())
    suffix = "/" if is_dir else ""

    if "/" not in body and body not in (".", "..", ""):
        if body == ".git":
            raise GitGoError("'.git' is Git's own folder and cannot be ignored.")
        return negate + (_escape(body) if exists else body) + suffix

    base = Path(toplevel) if os.path.isabs(body) else Path(cwd)
    absolute = Path(os.path.abspath(str(base / body)))
    absolute = absolute.parent.resolve() / absolute.name
    try:
        relative = absolute.relative_to(Path(toplevel).resolve()).as_posix()
    except ValueError:
        raise GitGoError(f"'{argument}' is outside this repository.")
    if relative == ".":
        raise GitGoError(f"'{argument}' is the whole repository. Name a file, folder, or pattern.")
    if relative.split("/")[0] == ".git":
        raise GitGoError("'.git' is Git's own folder and cannot be ignored.")
    return negate + "/" + (_escape(relative) if exists else relative) + suffix


def add_patterns(gitignore, patterns):
    """Append the patterns that are not already listed. Returns the ones added."""
    text = gitignore.read_bytes().decode("utf-8", errors="surrogateescape") if gitignore.exists() else ""
    present = {line.strip() for line in text.splitlines()}
    added = []
    for pattern in patterns:
        if pattern not in present:
            added.append(pattern)
            present.add(pattern)
    if not added:
        return []

    eol = "\r\n" if "\r\n" in text else "\n"
    addition = "".join(p + eol for p in added)
    if text and not text.endswith(("\n", "\r")):
        addition = eol + addition
    with open(str(gitignore), "ab") as f:
        f.write(addition.encode("utf-8", errors="surrogateescape"))
    return added


def tracked_matches(patterns, toplevel):
    """Files Git already tracks that these patterns match."""
    positive = [p for p in patterns if not p.startswith("!")]
    if not positive:
        return []
    command = ["git", "ls-files", "-z", "--cached", "--ignored"]
    command += [f"--exclude={p}" for p in positive]
    raw = extract_stdout(run_command(command, return_complete=True, cwd=str(toplevel)))
    return sorted({p for p in raw.split("\0") if p})


def untrack(paths, toplevel):
    for start in range(0, len(paths), _CHUNK):
        chunk = [f":(top,literal){p}" for p in paths[start:start + _CHUNK]]
        try:
            run_command(["git", "rm", "--cached", "-q", "--"] + chunk, cwd=str(toplevel))
        except GitCommandError as e:
            raise GitGoError(f"Could not stop tracking the files: {err_text(e)}")


def ignore_operation(args):
    ensure_inside_git_repository()
    context = repo_context()
    if context is None:
        raise GitGoError("This repository has no working tree to hold a .gitignore.")
    top = context.toplevel

    patterns = [to_pattern(a, top, os.getcwd()) for a in args.patterns]
    added = add_patterns(top / ".gitignore", patterns)
    for pattern in added:
        success(f"Added '{pattern}' to .gitignore.")
    for pattern in dict.fromkeys(p for p in patterns if p not in added):
        info(f"'{pattern}' is already in .gitignore.")

    tracked = tracked_matches(patterns, top)
    if not tracked:
        return

    write()
    warning(f"{len(tracked)} matching file(s) are already tracked, so .gitignore alone will not affect them:")
    for path in tracked[:10]:
        write(f"  - {path}")
    if len(tracked) > 10:
        write(f"  ... and {len(tracked) - 10} more")
    info("Untracking keeps them on your disk. Once you push, they are deleted for anyone who pulls.")

    if not confirm(f"Stop tracking {len(tracked)} file(s)? (y/n): "):
        info("They are still tracked. Run this again with --yes to untrack them.")
        return

    untrack(tracked, top)
    success(f"Stopped tracking {len(tracked)} file(s).")
    info("Run 'gitgo push' to commit the change.")
    if find_sensitive(tracked):
        warning("Earlier commits still contain these files. If a password or key was pushed, replace it.")
