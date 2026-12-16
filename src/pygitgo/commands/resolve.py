from pygitgo.utils.cli_io import info, warning, error, banner, write, confirm
from pygitgo.utils.interrupt import exit_interrupted
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.executor import run_command, extract_stdout, err_text
from pygitgo.commands.git_core import (
    abort_pull_conflict,
    ensure_inside_git_repository,
    finish_pull_record,
    get_repo_root,
    is_rebase_in_progress,
    paused_operation,
    read_pull_record,
)
from pathlib import Path
import re

# A line that starts with a conflict marker. '=======' alone is too common in
# docs (setext headings), so only the opening/closing markers are checked.
_CONFLICT_MARKER = re.compile(r"^(<{7}|>{7})(?: |$)", re.MULTILINE)


def get_unmerged_files():
    raw = extract_stdout(run_command(["git", "diff", "--name-only", "--diff-filter=U", "-z"], return_complete=True))
    return [p for p in raw.split("\0") if p]


def files_with_conflict_markers(paths):
    root = get_repo_root()
    base = root if root is not None else Path(".")
    bad = []
    for path in paths:
        try:
            text = (base / path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue  # deleted-by-one-side conflicts have no file to scan
        if _CONFLICT_MARKER.search(text):
            bad.append(path)
    return bad


_CONTINUE_COMMANDS = {
    "rebase": ["git", "rebase", "--continue"],
    "merge": ["git", "commit", "--no-edit"],
    "cherry-pick": ["git", "cherry-pick", "--continue"],
    "revert": ["git", "revert", "--continue"],
}


def _abort(operation):
    if operation == "stash":
        raise GitGoError(
            "These conflicts came from applying a stash, and Git has no abort for that.\n"
            "Fix the files and run 'gitgo resolve'. Nothing was changed."
        )
    if not confirm(f"Cancel the {operation} and discard any conflict fixes? (y/n): ", destructive=True):
        info("Canceled. The conflict is still active.")
        return
    try:
        run_command(["git", operation, "--abort"], loading_msg=f"Canceling the {operation}...")
    except GitCommandError as e:
        raise GitGoError(f"Abort failed: {err_text(e)}")
    info(f"The {operation} was canceled.")


def resolve_operation(args):
    ensure_inside_git_repository()

    operation = "rebase" if is_rebase_in_progress() else paused_operation()

    if getattr(args, 'abort', False):
        if operation in (None, "rebase"):
            abort_pull_conflict()
        else:
            _abort(operation)
        return

    if operation is None:
        info("No conflict resolution is currently in progress.")
        return

    unmerged = get_unmerged_files()
    still_conflicted = files_with_conflict_markers(unmerged)
    if still_conflicted:
        error("These files still contain conflict markers (<<<<<<< / >>>>>>>):")
        for path in still_conflicted:
            write(f"  - {path}")
        write()
        raise GitGoError(
            "Fix those files, save them, then run 'gitgo resolve' again.\n"
            "Nothing was staged or committed."
        )

    if unmerged:
        # Stage only the files that were actually in conflict, not the whole tree.
        top_unmerged = [f":(top,literal){p}" for p in unmerged]
        run_command(["git", "add", "--"] + top_unmerged, loading_msg="Staging resolved files...", ok_text="Conflict fixes staged.")

    if operation == "stash":
        banner("Conflicts resolved.", "The files are staged and not committed.")
        info("Git keeps the stash entry after a conflict. Check 'gitgo state list' before deleting it.")
        return

    try:
        run_command(
            _CONTINUE_COMMANDS[operation],
            loading_msg=f"Finishing {operation}...",
            extra_env={"GIT_EDITOR": "true"}
        )
    except KeyboardInterrupt:
        exit_interrupted(
            "Resolve interrupted (Ctrl+C).",
            info, f"The {operation} may still be paused. Run 'gitgo resolve' again when ready.",
        )
    except GitCommandError as e:
        stderr = err_text(e)
        if "must edit all merge conflicts" in stderr.lower() or "still have unmerged paths" in stderr.lower():
            raise GitGoError(
                "You still have unresolved conflicts.\n"
                "Open your editor, fix all the conflict markers, save, and then run 'gitgo resolve' again."
            )
        if is_rebase_in_progress() and get_unmerged_files():
            warning("The next commit being replayed has conflicts too.")
            info("Fix the conflicted files, then run 'gitgo resolve' again.")
            raise GitGoError("Resolve paused: more conflicts to fix.")
        raise GitGoError(f"Resolve failed: {stderr}")

    if operation == "rebase":
        record = read_pull_record()
        if record and record.get("post") is None:
            finish_pull_record()

    banner("Conflicts resolved.", f"{operation.capitalize()} finished.")
