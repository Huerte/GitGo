"""Facts about the current repository, read from Git in one place."""
from pathlib import Path
from typing import NamedTuple, Optional

from pygitgo.exceptions import GitCommandError
from pygitgo.utils.executor import run_command


class RepoContext(NamedTuple):
    toplevel: Path
    git_dir: Path
    branch: Optional[str]
    upstream: Optional[str]

    def git_path(self, name):
        return self.git_dir / name


def _git(args, cwd=None):
    try:
        return run_command(["git"] + args, cwd=cwd).strip() or None
    except GitCommandError:
        return None


def repo_context(cwd=None):
    """Return a RepoContext, or None outside a Git working tree."""
    top = _git(["rev-parse", "--show-toplevel"], cwd)
    git_dir = _git(["rev-parse", "--absolute-git-dir"], cwd)
    if not top or not git_dir:
        return None
    return RepoContext(
        toplevel=Path(top),
        git_dir=Path(git_dir),
        branch=_git(["symbolic-ref", "--quiet", "--short", "HEAD"], cwd),
        upstream=_git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], cwd),
    )


def _tracked_remote(branch):
    """The remote `branch` tracks, only if it tracks a branch of the same name.

    A feature branch cut from upstream/main tracks 'main'. Pushing or pulling
    that branch against 'upstream' because of it would be a surprise.
    """
    remote = _git(["config", "--get", f"branch.{branch}.remote"])
    merge = _git(["config", "--get", f"branch.{branch}.merge"])
    if remote and remote != "." and merge == f"refs/heads/{branch}":
        return remote
    return None


def _default_remote():
    remotes = (_git(["remote"]) or "").split()
    if len(remotes) == 1:
        return remotes[0]
    return "origin"


def remote_for(branch):
    """The remote to pull `branch` from."""
    return _tracked_remote(branch) or _default_remote()


def push_remote_for(branch):
    """The remote to push `branch` to, following Git's own precedence."""
    return (
        _git(["config", "--get", f"branch.{branch}.pushRemote"])
        or _git(["config", "--get", "remote.pushDefault"])
        or remote_for(branch)
    )
