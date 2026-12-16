from pygitgo.utils.cli_io import warning, error, info, confirm, ask
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.executor import run_command
from pygitgo.utils.config import get_config
from argparse import Namespace


def get_current_branch(safe=False):
    branch = run_command(["git", "branch", "--show-current"]).strip()
    if not branch:
        # We are in a detached HEAD state.
        commit_hash = run_command(["git", "rev-parse", "--short", "HEAD"]).strip()
        
        if safe:
            warning("You are in a 'detached HEAD' state (not on any branch).", required=True)
            warning("If you switch away now, your current commits could be lost.", required=True)
            if confirm("Would you like to create a new branch here to save your work? (y/n): "):
                new_branch = ask("Enter a name for the new branch: ")
                if new_branch:
                    run_command(["git", "checkout", "-b", new_branch])
                    return new_branch
            raise GitGoError("Operation aborted to prevent data loss in detached HEAD state.")
            
        return f"detached HEAD ({commit_hash})"
    return branch


def get_main_branch():
    default_main_branch = get_config("default-branch", "main")

    # Fast path: read the locally cached default branch, no network call.
    try:
        ref = run_command(["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"]).strip()
        if ref.startswith("origin/") and len(ref) > len("origin/"):
            return ref[len("origin/"):]
    except GitCommandError:
        pass

    try:
        output = run_command(['git', 'remote', 'show', 'origin'])
    except GitCommandError:
        return default_main_branch

    if "HEAD branch:" not in output:
        return default_main_branch

    name = output.split("HEAD branch:")[-1].strip().splitlines()[0].strip()
    if name == "(unknown)":  # the remote's HEAD points at a branch it does not have
        return default_main_branch
    return name


def get_all_branch_names():
    """Local branches plus origin branches, without the 'origin/' prefix."""
    try:
        out = run_command(["git", "for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/remotes/origin"])
    except GitCommandError:
        return []
    names = []
    for line in out.splitlines():
        name = line.strip()
        if name.startswith("origin/"):
            name = name[len("origin/"):]
        if name and name != "HEAD" and name not in names:
            names.append(name)
    return names


def suggest_branch(text, cutoff=0.7):
    """Closest existing branch to `text`, or None. Multi-word text is a commit message, never a typo."""
    import difflib
    if not text or any(ch.isspace() for ch in text):
        return None
    matches = difflib.get_close_matches(text, get_all_branch_names(), n=1, cutoff=cutoff)
    return matches[0] if matches else None


def ensure_push_target(branch, current):
    """Stop before anything is staged or committed if `branch` cannot be pushed.

    The current branch is always allowed: before its first commit it is unborn,
    and Git does not list it as existing yet.
    """
    if branch == current or is_branch_exist(branch):
        return
    lines = [f"Branch '{branch}' does not exist. Nothing was committed or pushed."]
    suggestion = suggest_branch(branch)
    if suggestion:
        lines.append(f"Did you mean '{suggestion}'?")
    lines.append(f"To create '{branch}' and push to it, run the same command with --new.")
    raise GitGoError("\n".join(lines))


def is_branch_exist(branch):
    try:
        # Check locally first
        local = run_command(["git", "branch", "--list", branch]).strip()
        if local:
            return True
            
        # Check remote (origin)
        remote = run_command(["git", "branch", "-r", "--list", f"origin/{branch}"]).strip()
        return bool(remote)
    except GitCommandError:
        return False


def git_new_branch(branch, ok_text=None):
    try:
        if not ok_text:
            ok_text = f"Branch '{branch}' created."
        run_command(["git", "checkout", "-b", branch], loading_msg=f"Creating branch '{branch}'...", ok_text=ok_text)
    except GitCommandError:
        try:
            current = get_current_branch()
        except GitCommandError:
            current = ""

        if current == branch:
            info(f"Already on branch '{branch}'. Continuing...")
        else:
            error(f"Failed to create branch '{branch}'. It may already exist.")
            if confirm(f"Switch to the existing branch '{branch}' instead? (y/n): "):
                from pygitgo.commands.jump import jump_operation
                jump_operation(Namespace(branch=branch))
            else:
                raise GitGoError(f"Operation canceled. Branch '{branch}' already exists.")

    return branch


def get_head_sha(short=False):
    args = ["git", "rev-parse"]
    if short:
        args.append("--short")
    args.append("HEAD")
    return run_command(args).strip()

