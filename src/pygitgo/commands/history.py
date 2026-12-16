"""`gitgo history` and bare `gitgo undo`.

This module only decides which undo applies. The undo itself is done by the same
functions as `gitgo undo push`, `undo pull` and `undo link`, with their own checks
and confirmations.
"""
import time
from argparse import Namespace

from pygitgo.commands.git_core import paused_operation
from pygitgo.exceptions import GitGoError
from pygitgo.utils import journal
from pygitgo.utils.cli_io import confirm, info, write


def classify(entry):
    """Which undo reverses this entry, or None if no single one safely does."""
    before, after = entry.get("before"), entry["after"]
    command = entry["command"]

    if command == "link":
        if after["has_origin"] and not (before and before["has_origin"]):
            return "link"
        return None
    if not before:
        return None

    same_branch = before["branch"] and before["branch"] == after["branch"]
    moved = before["head"] != after["head"]

    if command == "jump":
        if before["branch"] and after["branch"] and not same_branch:
            return "jump"
        return None
    if command == "pull":
        return "pull" if same_branch and moved else None
    # 'sync' is deliberately absent: a sync that pulled one commit from someone
    # else looks the same as one that committed and pushed.
    if command == "push":
        one_new_commit = same_branch and moved and before["head"] and after["parent"] == before["head"]
        if not one_new_commit:
            return None
        if after["remote"] == after["head"]:
            return "push"
        if after["remote"] == before["remote"]:
            return "commit"
    return None


def _already_undone(kind, entry, current):
    before = entry.get("before")
    if kind == "link":
        return not current["has_origin"]
    if kind is None or not before:
        return False
    same = current["branch"] == before["branch"] and current["head"] == before["head"]
    if kind == "push":
        return same and current["remote"] != entry["after"]["head"]
    return same


def _still_matches(kind, entry, current):
    after = entry["after"]
    if current["branch"] != after["branch"] or current["head"] != after["head"]:
        return False
    if kind in ("push", "commit") and current["remote"] != after["remote"]:
        return False
    return True


def _describe(kind, entry):
    before, after = entry.get("before"), entry["after"]
    branch = after["branch"]
    short = (after["head"] or "")[:7]
    if kind == "push":
        return f"remove commit {short} from '{branch}' here and on the remote. Its changes come back staged."
    if kind == "commit":
        return f"remove commit {short} from '{branch}'. It was not pushed. Its changes come back staged."
    if kind == "pull":
        return f"move '{branch}' back to {before['head'][:7]}, where it was before the pull."
    if kind == "jump":
        return f"switch from '{branch}' back to '{before['branch']}'."
    return "remove the remote 'origin' that was added."


_HINTS = {
    "sync": "A sync can pull and push at once. Check 'gitgo log', then use 'gitgo undo push' or 'gitgo undo pull'.",
    "push": "Check 'gitgo log'. 'gitgo undo push' removes the last pushed commit, 'gitgo undo commit' the last local one.",
    "resolve": "Check 'gitgo log' to see what the resolve produced.",
    "ignore": "Edit .gitignore to remove the entry. Files that were untracked can be re-added with 'git add -f <file>'.",
    "tag": "Delete a local tag with 'git tag -d <name>'.",
    "state": "See your saved states with 'gitgo state list'.",
    "jump": "Run 'gitgo jump <branch>' to go where you want.",
    "pull": "Run 'gitgo status' to see where the branch is.",
}


def plan(git_dir, current):
    """Return (entry, kind, problem). `problem` is set when nothing should be run."""
    operation = paused_operation()
    if operation:
        return None, None, (
            "Git is in the middle of resolving conflicts. Run 'gitgo status' to see what to do first.\n"
            "Nothing was changed."
        )

    for entry in reversed(journal.load(git_dir)):
        if entry.get("undone"):
            continue
        kind = classify(entry)
        if _already_undone(kind, entry, current):
            continue
        if kind is None:
            hint = _HINTS.get(entry["command"], "")
            return entry, None, f"The last action was '{entry['line']}', which GitGo cannot undo automatically.\n{hint}".rstrip()
        if not _still_matches(kind, entry, current):
            return entry, None, (
                f"The repository has changed since '{entry['line']}', so undoing it now could remove other work.\n"
                "Nothing was changed. Run 'gitgo log' to see what happened since."
            )
        return entry, kind, None
    return None, None, "There is nothing to undo. GitGo has no recorded actions left in this repository."


def _run(kind, entry):
    from pygitgo.commands import undo

    if kind == "push":
        return undo.undo_push()
    if kind == "link":
        return undo.undo_link()
    if kind == "pull":
        return undo.undo_pull()

    prompt = "Undo this commit? (y/n): " if kind == "commit" else "Switch back? (y/n): "
    if not confirm(prompt, require_tty=True):
        info("Canceled. Nothing was changed.")
        return False
    if kind == "commit":
        return undo.undo_commit()

    from pygitgo.commands.git_branch import get_current_branch, is_branch_exist
    from pygitgo.commands.jump import jump_operation

    target = entry["before"]["branch"]
    if not is_branch_exist(target):
        raise GitGoError(f"Branch '{target}' no longer exists, so GitGo cannot switch back to it.")
    jump_operation(Namespace(branch=target, sync=False, nested=True))
    return get_current_branch() == target


def undo_last():
    current = journal.snapshot()
    if current is None:
        raise GitGoError("Not inside a git repository. Run 'gitgo init' or 'gitgo link' first.")

    entry, kind, problem = plan(current["git_dir"], current)
    if problem:
        raise GitGoError(problem)

    info(f"Last action: {entry['line']} ({_ago(entry['time'])})", required=True)
    info(f"Undo will {_describe(kind, entry)}", required=True)
    if _run(kind, entry):
        journal.mark_undone(current["git_dir"], entry["id"])
        info(f"Undid '{entry['line']}'.")


def _ago(timestamp, now=None):
    seconds = max(0, int((time.time() if now is None else now) - timestamp))
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            count = seconds // size
            return f"{count} {unit}{'' if count == 1 else 's'} ago"
    return "just now"


def history_operation(args):
    if args.number < 1:
        raise GitGoError("-n must be 1 or more.")

    current = journal.snapshot()
    if current is None:
        raise GitGoError("Not inside a git repository. Run 'gitgo init' or 'gitgo link' first.")

    entries = journal.load(current["git_dir"])
    if not entries:
        write("No GitGo actions recorded in this repository yet.", required=True)
        return

    for entry in reversed(entries[-args.number:]):
        suffix = "  (undone)" if entry.get("undone") else ""
        write(f"{_ago(entry['time']):>14}  {entry['line']}{suffix}", required=True)

    entry, kind, problem = plan(current["git_dir"], current)
    write(required=True)
    if kind:
        write(f"'gitgo undo' will {_describe(kind, entry)}", required=True)
    else:
        write(problem, required=True)
