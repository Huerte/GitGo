"""Delete local and remote branches that are already merged into the main branch."""

from pygitgo.commands.git_branch import get_main_branch
from pygitgo.commands.git_core import ensure_inside_git_repository
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.cli_io import confirm, info, success, warning, write
from pygitgo.utils.executor import err_text, run_command

# Long-lived branches that are never offered for deletion, even when merged.
PROTECTED = frozenset({"main", "master", "develop", "dev", "staging", "production"})


def _ref_exists(ref):
    try:
        run_command(["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
        return True
    except GitCommandError:
        return False


def _merged_refs(base, namespace):
    """(short name, sha) of refs under `namespace` already merged into `base`."""
    out = run_command([
        "git", "for-each-ref", f"--merged={base}",
        "--format=%(refname:short) %(objectname)", namespace,
    ])
    refs = []
    for line in out.splitlines():
        name, _, sha = line.strip().rpartition(" ")
        if name:
            refs.append((name, sha))
    return refs


def _has_origin():
    try:
        return "origin" in run_command(["git", "remote"]).split()
    except GitCommandError:
        return False


def cleanup_operation(args):
    ensure_inside_git_repository()
    do_local = not args.remote_only
    do_remote = not args.local_only

    main = get_main_branch()
    has_origin = _has_origin()
    if do_remote and not has_origin:
        if args.remote_only:
            raise GitGoError("This project has no remote called 'origin'. Nothing was changed.")
        do_remote = False

    if has_origin:
        try:
            run_command(["git", "fetch", "--prune", "origin"],
                        loading_msg="Updating remote branch list...", ok_text="Remote branch list updated.")
        except GitCommandError as exc:
            warning(f"Could not reach the remote, so the branch list may be out of date.\n{err_text(exc)}")

    base = f"origin/{main}" if _ref_exists(f"origin/{main}") else main
    if not _ref_exists(base):
        raise GitGoError(f"Cannot find the main branch '{main}'. Nothing was changed.")
    base_sha = run_command(["git", "rev-parse", base])

    try:
        current = run_command(["git", "branch", "--show-current"])
    except GitCommandError:
        current = ""
    skip = PROTECTED | {main, current}

    local = []
    if do_local:
        # A local branch sitting exactly on the main tip is either fast-forward
        # merged or brand new. It is only safe to delete if it was pushed once.
        local = [
            name for name, sha in _merged_refs(base, "refs/heads")
            if name not in skip and (sha != base_sha or _ref_exists(f"origin/{name}"))
        ]

    remote = []
    if do_remote:
        for ref, _sha in _merged_refs(base, "refs/remotes/origin"):
            if not ref.startswith("origin/"):
                continue
            name = ref[len("origin/"):]
            if name != "HEAD" and name not in skip:
                remote.append(name)

    if not local and not remote:
        success(f"Nothing to clean up. No branches other than '{main}' are merged into it.")
        return

    write(f"Branches already merged into '{main}':")
    for name in local:
        write(f"  local   {name}")
    for name in remote:
        write(f"  remote  origin/{name}")
    write()

    if not confirm("Delete these branches? Remote ones cannot be undone with GitGo. (y/n): ", destructive=True):
        info("Nothing was deleted.")
        return

    failed = []
    deleted = 0
    for name in local:
        try:
            run_command(["git", "branch", "-d", name])
            deleted += 1
        except GitCommandError as exc:
            failed.append(f"local {name}: {err_text(exc)}")
    if remote:
        try:
            run_command(["git", "push", "origin", "--delete", *remote],
                        loading_msg="Deleting remote branches...", ok_text="Remote branches deleted.")
            deleted += len(remote)
        except GitCommandError as exc:
            failed.append(f"remote branches: {err_text(exc)}")

    if deleted:
        success(f"Deleted {deleted} branch{'es' if deleted != 1 else ''}.")
    for line in failed:
        warning(f"Could not delete {line}")
    if failed:
        raise GitGoError("Some branches were not deleted.")
