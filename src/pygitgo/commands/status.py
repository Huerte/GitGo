"""`gitgo status`: where the repository stands and what to run next. Read-only."""
from pygitgo.commands.git_core import paused_operation
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.cli_io import write
from pygitgo.utils.colors import CYAN, GREEN, RED, RESET, YELLOW
from pygitgo.utils.executor import err_text, extract_stdout, run_command

_MAX_FILES = 10
_LABELS = {
    "M": "modified",
    "A": "added",
    "D": "deleted",
    "R": "renamed",
    "C": "copied",
    "T": "type changed",
}


def parse_status(raw):
    """Parse `git status --porcelain=v2 --branch -z`."""
    state = {
        "oid": None, "head": None, "upstream": None, "ahead": None, "behind": None,
        "conflicts": [], "staged": [], "changed": [], "untracked": [],
    }
    tokens = iter(raw.split("\0"))
    for token in tokens:
        if token.startswith("# branch."):
            key, _, value = token[len("# branch."):].partition(" ")
            if key == "ab":
                ahead, behind = value.split()
                state["ahead"], state["behind"] = int(ahead[1:]), int(behind[1:])
            elif key in ("oid", "head", "upstream"):
                state[key] = value
        elif token.startswith("1 "):
            fields = token.split(" ", 8)
            _add_change(state, fields[1], fields[8])
        elif token.startswith("2 "):
            fields = token.split(" ", 9)
            original = next(tokens, "")
            _add_change(state, fields[1], fields[9], original)
        elif token.startswith("u "):
            state["conflicts"].append(token.split(" ", 10)[10])
        elif token.startswith("? "):
            state["untracked"].append(token[2:])
    return state


def _add_change(state, xy, path, original=None):
    index, worktree = xy[0], xy[1]
    for code, group in ((index, "staged"), (worktree, "changed")):
        if code == ".":
            continue
        shown = f"{original} -> {path}" if original and code in "RC" else path
        state[group].append(f"{_LABELS.get(code, 'changed')}: {shown}")


def describe_branch(state):
    if state["head"] == "(detached)":
        return f"Detached HEAD at {(state['oid'] or '')[:7]}"
    line = f"On branch {state['head']}"
    if state["oid"] == "(initial)":
        return line + " (no commits yet)"
    return line


def describe_upstream(state):
    upstream = state["upstream"]
    if state["head"] == "(detached)" or state["oid"] == "(initial)":
        return None
    if not upstream:
        return "No upstream branch."
    ahead, behind = state["ahead"], state["behind"]
    if ahead is None:
        return f"Upstream '{upstream}' no longer exists."
    if ahead and behind:
        return f"Diverged from {upstream}: {ahead} to push, {behind} to pull."
    if ahead:
        return f"{_commits(ahead)} to push to {upstream}."
    if behind:
        return f"{_commits(behind)} to pull from {upstream}."
    return f"Up to date with {upstream}, as of the last fetch."


def _commits(count):
    return f"{count} commit" if count == 1 else f"{count} commits"


def next_step(state, operation, has_remote):
    if operation == "stash":
        return "Fix the conflicted files, then run 'gitgo resolve'."
    if operation:
        return f"Run 'gitgo resolve' to finish the {operation}, or 'gitgo resolve --abort' to cancel it."
    if state["head"] == "(detached)":
        return "Run 'git switch -c <name>' to keep work from here on a branch."

    branch = state["head"]
    dirty = state["staged"] or state["changed"] or state["untracked"]
    if not has_remote:
        if state["oid"] == "(initial)" and not dirty:
            return "Add some files, then run 'gitgo link <url>'."
        return "Run 'gitgo link <url>' to connect this repository to a remote."

    upstream = state["upstream"] or ""
    behind = state["behind"] if upstream.endswith(f"/{branch}") else 0
    if behind and (dirty or state["ahead"]):
        return "Run 'gitgo sync' to pull the new commits and push yours."
    if behind:
        return "Run 'gitgo pull' to get the new commits."
    if dirty:
        return "Run 'gitgo push' to commit and push these changes."
    if state["oid"] == "(initial)":
        return "Add some files, then run 'gitgo push'."
    if state["ahead"] or state["ahead"] is None:
        return "Run 'gitgo push' to push this branch."
    return None


def _print_group(title, items, color):
    if not items:
        return
    write(required=True)
    write(f"{color}{title} ({len(items)}){RESET}", required=True)
    for item in items[:_MAX_FILES]:
        write(f"  {item}", required=True)
    if len(items) > _MAX_FILES:
        write(f"  ... and {len(items) - _MAX_FILES} more", required=True)


def _count_saved_states():
    try:
        return len(run_command(["git", "stash", "list"]).splitlines())
    except GitCommandError:
        return 0


def status_operation(args):
    try:
        raw = extract_stdout(run_command(
            ["git", "--no-optional-locks", "status", "--porcelain=v2", "--branch", "-z"],
            return_complete=True,
        ))
    except GitCommandError as e:
        message = err_text(e)
        if "not a git repository" in message.lower():
            raise GitGoError("Not inside a git repository. Run 'gitgo init' or 'gitgo link' first.")
        if "must be run in a work tree" in message.lower():
            raise GitGoError("This repository has no working tree, so there is no status to show.")
        raise GitGoError(f"Could not read the repository status: {message}")

    state = parse_status(raw)
    operation = paused_operation()
    try:
        has_remote = bool(run_command(["git", "remote"]).strip())
    except GitCommandError:
        has_remote = False

    write(describe_branch(state), required=True)
    upstream = describe_upstream(state)
    if upstream:
        write(upstream, required=True)
    if operation == "stash":
        write(f"{RED}Conflicts from applying a stash.{RESET}", required=True)
    elif operation:
        write(f"{RED}A {operation} is paused.{RESET}", required=True)

    _print_group("Conflicts", state["conflicts"], RED)
    _print_group("Staged", state["staged"], GREEN)
    _print_group("Not staged", state["changed"], YELLOW)
    _print_group("Untracked", state["untracked"], CYAN)

    if not any(state[k] for k in ("conflicts", "staged", "changed", "untracked")):
        write(required=True)
        write("Working tree is clean.", required=True)

    saved = _count_saved_states()
    if saved:
        write(required=True)
        noun = "saved state" if saved == 1 else "saved states"
        write(f"{saved} {noun}. See them with 'gitgo state list'.", required=True)

    suggestion = next_step(state, operation, has_remote)
    if suggestion:
        write(required=True)
        write(f"Next: {suggestion}", required=True)
