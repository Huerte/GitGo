"""The branch menu shown by `gitgo jump` when no branch is named."""
from pygitgo.utils.cli_io import info, require_terminal
from pygitgo.utils.executor import run_command


def _open_in_worktrees():
    prefix = "branch refs/heads/"
    listing = run_command(["git", "worktree", "list", "--porcelain"])
    return {line[len(prefix):] for line in listing.splitlines() if line.startswith(prefix)}


def _branches():
    """(name, age, subject, remote_only) for local and origin branches, newest first."""
    listing = run_command([
        "git", "for-each-ref", "--sort=-committerdate",
        "--format=%(refname)%09%(committerdate:relative)%09%(subject)",
        "refs/heads", "refs/remotes/origin",
    ])
    local, remote = [], []
    for line in listing.splitlines():
        ref, _, rest = line.partition("\t")
        age, _, subject = rest.partition("\t")
        if ref.startswith("refs/heads/"):
            local.append((ref[len("refs/heads/"):], age, subject, False))
        elif ref != "refs/remotes/origin/HEAD":
            remote.append((ref[len("refs/remotes/origin/"):], age, subject, True))
    names = {branch[0] for branch in local}
    return local + [branch for branch in remote if branch[0] not in names]


def pick_branch():
    """Ask which branch to jump to. Returns None if there is nothing to pick or the user cancels."""
    require_terminal(
        "'gitgo jump' without a branch name opens a menu, which needs an interactive terminal.\n"
        "Or name the branch: gitgo jump <branch>"
    )
    current = run_command(["git", "branch", "--show-current"])
    busy = _open_in_worktrees() - {current}
    choices = [b for b in _branches() if b[0] != current and b[0] not in busy]

    if not choices:
        if busy:
            info("Every other branch is already open in another folder. See them with 'git worktree list'.")
        else:
            info("There are no other branches to jump to. Create one with 'gitgo jump <new-name>'.")
        return None

    width = min(40, max(len(b[0]) for b in choices))
    options = []
    for name, age, subject, remote_only in choices:
        where = " (on origin)" if remote_only else ""
        options.append(f"{name:<{width}}  {age}  {subject}{where}")
    options.append("Cancel")

    title = f"You are on {current or 'a detached HEAD'}. Jump to which branch? (arrows to move, Enter to choose)"
    if busy:
        title += f"\nNot shown: {len(busy)} more open in another folder."

    from pick import pick
    _, index = pick(options, title)
    if index == len(choices):
        info("Jump canceled.")
        return None
    return choices[index][0]
