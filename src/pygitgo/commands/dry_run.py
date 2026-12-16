"""`--dry-run`: say what push, pull, sync and jump would do, without doing it.

This reads the repository and prints a plan. It deliberately does not call the
real command functions, which write files as well as running Git. The tests in
test_dry_run_real_git.py hold each plan to what the real command executes.
It does not contact the remote.
"""
from pygitgo.commands.git_branch import ensure_push_target, is_branch_exist, suggest_branch
from pygitgo.commands.git_core import _removed_paths, paused_operation
from pygitgo.commands.staging import parse_porcelain_z
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.cli_io import write
from pygitgo.utils.config import get_config
from pygitgo.utils.executor import extract_stdout, run_command
from pygitgo.utils.git_commands import format_command
from pygitgo.utils.repo_context import push_remote_for, remote_for
from pygitgo.utils.safety import find_sensitive

class Plan:
    def __init__(self):
        self.files = []
        self.steps = []
        self.notes = []

    def add(self, *args):
        self.steps.append(["git"] + list(args))


def _git(*args):
    try:
        return run_command(["git"] + list(args)).strip()
    except GitCommandError:
        return None


def _current_branch():
    branch = _git("branch", "--show-current")
    if not branch:
        raise GitGoError("You are in a detached HEAD state. GitGo would stop and ask you to create a branch first.")
    return branch


def _pending():
    raw = extract_stdout(run_command(
        ["git", "--no-optional-locks", "status", "--porcelain", "-z", "-uall"], return_complete=True
    ))
    return raw, parse_porcelain_z(raw)


def _plan_commit_and_push(plan, branch, message, allow_sensitive, pulling=False):
    raw, entries = _pending()
    remote = push_remote_for(branch)

    if entries:
        paths = [e["path"] for e in entries]
        if not allow_sensitive:
            removed = _removed_paths(raw)
            flagged = find_sensitive([p for p in paths if p not in removed])
            if flagged:
                listed = "\n".join(f"  - {p}" for p in flagged[:10])
                raise GitGoError(
                    "GitGo would stop before committing, because these files look like secrets:\n"
                    f"{listed}\nNothing was changed."
                )
        plan.files = [f"{e['label']}: {e['path']}" for e in entries]
        plan.add("add", "-A")
        plan.add("commit", "-m", message)
        plan.add("push", "-u", remote, branch)
        return

    if _git("rev-parse", "--quiet", "--verify", "HEAD") is None:
        plan.notes.append("There are no commits and no changes, so there is nothing to push.")
        return

    ahead = _git("rev-list", "--count", f"refs/remotes/{remote}/{branch}..HEAD")
    if ahead == "0":
        plan.notes.append("There is nothing to commit or push.")
        if pulling:
            plan.notes.append("If the pull brings in new commits, there will still be nothing to push.")
        return
    plan.add("push", "-u", remote, branch)


def _plan_push(args, plan):
    if getattr(args, "select", False):
        raise GitGoError("--dry-run cannot preview --select, because the files are picked interactively.")

    current = _current_branch()
    branch, message = args.branch, args.message

    if args.new:
        if not branch:
            raise GitGoError("Branch name required when using --new flag.")
        if _git("branch", "--list", branch):
            raise GitGoError(f"Branch '{branch}' already exists. GitGo would ask whether to switch to it instead.")
        plan.add("checkout", "-b", branch)
    elif branch and message and branch == current:
        pass
    elif branch and not is_branch_exist(branch):
        if message:
            ensure_push_target(branch, current)
        suggestion = suggest_branch(branch)
        if suggestion:
            plan.notes.append(f"GitGo would first ask whether you meant the branch '{suggestion}'. This plan assumes not.")
        message, branch = branch, current
    elif branch and branch != current:
        raise GitGoError(
            f"You are on '{current}'. GitGo would ask to switch to '{branch}' before pushing.\n"
            f"To preview that, run 'gitgo jump {branch} --dry-run'."
        )
    else:
        branch = current

    message = message or get_config("default-message", "chore: new changes applied")
    _plan_commit_and_push(plan, branch, message, getattr(args, "allow_sensitive", False))


def _plan_pull(args, plan):
    branch = args.branch or _current_branch()
    remote = remote_for(branch)
    plan.add("pull", "--rebase=merges", "--autostash", remote, branch)

    behind = _git("rev-list", "--count", f"HEAD..refs/remotes/{remote}/{branch}")
    if behind is None:
        plan.notes.append(f"'{remote}/{branch}' has never been fetched here. If it is not on the remote, the pull will stop.")
    elif behind == "0":
        plan.notes.append(f"As of the last fetch, there is nothing new on '{remote}/{branch}'.")
    else:
        plan.notes.append(f"As of the last fetch, {behind} commit(s) would come in from '{remote}/{branch}'.")
    if _pending()[1]:
        plan.notes.append("Your uncommitted changes would be stashed for the pull and restored afterwards.")


def _plan_sync(args, plan):
    branch = _current_branch()
    remote = remote_for(branch)
    known = _git("rev-parse", "--quiet", "--verify", f"refs/remotes/{remote}/{branch}") is not None
    if known:
        pull = Plan()
        pull.add("pull", "--rebase=merges", "--autostash", remote, branch)
        plan.steps += pull.steps
    else:
        plan.notes.append(f"'{remote}/{branch}' has never been fetched here. If it exists on the remote, GitGo would pull it first.")

    message = getattr(args, "message", None) or get_config("default-message", "chore: new changes applied")
    _plan_commit_and_push(plan, branch, message, getattr(args, "allow_sensitive", False), pulling=known)


def _plan_jump(args, plan):
    target = args.branch
    if target is None:
        raise GitGoError("Name the branch to preview, for example: gitgo jump main --dry-run")
    current = _current_branch()
    if current == target:
        plan.notes.append(f"You are already on '{target}'.")
        return

    dirty = bool(_pending()[1])
    if dirty:
        plan.add("stash", "push", "-u", "-m", "GitGo Jump Auto-Stash")

    if is_branch_exist(target):
        plan.add("checkout", target)
        sync = getattr(args, "sync", None)
        if not isinstance(sync, bool):
            sync = get_config("jump-sync", "false").lower() == "true"
        if sync:
            head = _git("symbolic-ref", "--short", "refs/remotes/origin/HEAD") or ""
            main = head[len("origin/"):] if head.startswith("origin/") else get_config("default-branch", "main")
            from pygitgo.commands.jump import sync_pull_command
            local = _git("rev-parse", "--quiet", "--verify", f"refs/heads/{target}") is not None
            ref = f"refs/heads/{target}" if local else f"refs/remotes/origin/{target}"
            plan.add(*sync_pull_command(ref, remote_for(main), main)[1:])
    else:
        plan.notes.append(f"'{target}' does not exist. GitGo would ask before creating it.")
        plan.add("checkout", "-b", target)

    if dirty:
        plan.add("stash", "apply")
        plan.add("stash", "drop")
        plan.notes.append("If your changes conflict with the other branch, GitGo would ask whether to stay or go back.")


def dry_run_operation(args):
    if _git("rev-parse", "--is-inside-work-tree") != "true":
        raise GitGoError("Not inside a git repository. Run 'gitgo init' or 'gitgo link' first.")
    operation = paused_operation()
    if operation:
        raise GitGoError("Git is in the middle of resolving conflicts. Run 'gitgo status' to see what to do first.")

    plan = Plan()
    {"push": _plan_push, "pull": _plan_pull, "sync": _plan_sync, "jump": _plan_jump}[args.command](args, plan)

    write("Dry run. Nothing will be changed, and the remote is not contacted.", required=True)
    if plan.files:
        write(required=True)
        write(f"Files to commit ({len(plan.files)}):", required=True)
        for line in plan.files[:10]:
            write(f"  {line}", required=True)
        if len(plan.files) > 10:
            write(f"  ... and {len(plan.files) - 10} more", required=True)
    if plan.steps:
        write(required=True)
        write("GitGo would run:", required=True)
        for number, step in enumerate(plan.steps, 1):
            write(f"  {number}. {format_command(step)}", required=True)
    if plan.notes:
        write(required=True)
        for note in plan.notes:
            write(note, required=True)
