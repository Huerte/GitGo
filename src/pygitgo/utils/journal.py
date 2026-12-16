"""A per-repository record of what GitGo commands changed.

Kept in the Git directory, so it is never committed or pushed. Recording is best
effort: a problem here must not fail the command the user actually ran.
"""
import hashlib
import json
import os
import re
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from pygitgo.exceptions import GitCommandError
from pygitgo.utils.executor import run_command

RECORDED_COMMANDS = frozenset(
    {"push", "pull", "sync", "jump", "link", "resolve", "ignore", "tag", "state"}
)
MAX_ENTRIES = 200
_URL_CREDENTIALS = re.compile(r"(://)[^/@\s]+@")


def _git(*args):
    try:
        return run_command(["git"] + list(args)).strip() or None
    except GitCommandError:
        return None


def _read_config():
    """All branch.* and remote.* settings, in one Git call."""
    settings = {}
    output = _git("config", "-z", "--get-regexp", r"^(branch|remote)\.") or ""
    for record in output.split("\0"):
        key, _, value = record.partition("\n")
        if key:
            settings[key] = value
    return settings


def _push_remote(branch, settings, remotes):
    """Same precedence as repo_context.push_remote_for, from already-read config."""
    explicit = settings.get(f"branch.{branch}.pushremote") or settings.get("remote.pushdefault")
    if explicit:
        return explicit
    tracked = settings.get(f"branch.{branch}.remote")
    if tracked and tracked != "." and settings.get(f"branch.{branch}.merge") == f"refs/heads/{branch}":
        return tracked
    return next(iter(remotes)) if len(remotes) == 1 else "origin"


def snapshot():
    """The parts of the repository state that undo decisions depend on."""
    paths = (_git("rev-parse", "--absolute-git-dir", "--show-toplevel") or "").splitlines()
    if len(paths) != 2:
        return None
    git_dir, top = paths

    branch = _git("symbolic-ref", "--quiet", "--short", "HEAD")
    commit = (_git("log", "-1", "--format=%H %P", "HEAD", "--") or "").split()

    settings = _read_config()
    remotes = {
        key[len("remote."):-len(".url")]
        for key in settings
        if key.startswith("remote.") and key.endswith(".url")
    }

    refs = {}
    listing = _git("for-each-ref", "--format=%(refname) %(objectname)", "refs/tags", "refs/stash", "refs/remotes") or ""
    for line in listing.splitlines():
        name, _, sha = line.rpartition(" ")
        refs[name] = sha

    remote = None
    if branch:
        remote = refs.get(f"refs/remotes/{_push_remote(branch, settings, remotes)}/{branch}")

    other = hashlib.sha256()
    for name, sha in sorted(refs.items()):
        if not name.startswith("refs/remotes/"):
            other.update(f"{name} {sha}\0".encode("utf-8", "replace"))
    try:
        other.update((Path(top) / ".gitignore").read_bytes())
    except OSError:
        pass

    return {
        "git_dir": git_dir,
        "branch": branch,
        "head": commit[0] if commit else None,
        "parent": commit[1] if len(commit) > 1 else None,
        "remote": remote,
        "has_origin": "origin" in remotes,
        "other": other.hexdigest(),
    }


def _path(git_dir):
    return Path(git_dir) / "gitgo" / "history.jsonl"


def load(git_dir):
    """Recorded entries, oldest first. Unreadable lines are skipped."""
    try:
        lines = _path(git_dir).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    entries = []
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and "id" in entry and "after" in entry:
            entries.append(entry)
    return entries


def _save(git_dir, entries):
    path = _path(git_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    text = "".join(json.dumps(e) + "\n" for e in entries[-MAX_ENTRIES:])
    temporary.write_text(text, encoding="utf-8")
    os.replace(str(temporary), str(path))


def mark_undone(git_dir, entry_id):
    entries = load(git_dir)
    for entry in entries:
        if entry["id"] == entry_id:
            entry["undone"] = True
    _save(git_dir, entries)


def describe_argv(argv):
    words = [f'"{a}"' if (" " in a or not a) else a for a in argv]
    return _URL_CREDENTIALS.sub(r"\1", " ".join(["gitgo"] + words))


@contextmanager
def recording(command, argv):
    if command not in RECORDED_COMMANDS:
        yield
        return

    try:
        before = snapshot()
    except Exception:
        before = None
    try:
        yield
    finally:
        # Runs on failure and Ctrl+C too: a commit whose push failed still needs an entry.
        try:
            after = snapshot()
            if after is not None and after != before:
                entries = load(after["git_dir"])
                entries.append({
                    "id": uuid.uuid4().hex,
                    "time": int(time.time()),
                    "command": command,
                    "line": describe_argv(argv),
                    "before": before,
                    "after": after,
                    "undone": False,
                })
                _save(after["git_dir"], entries)
        except Exception:
            pass
