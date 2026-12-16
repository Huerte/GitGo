from pygitgo.utils.cli_io import success, warning, error, info, write, banner
from pygitgo.commands.git_core import has_unmerged_files, is_rebase_in_progress, ensure_inside_git_repository, begin_pull_record, finish_pull_record
from pygitgo.commands.git_branch import get_current_branch
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.executor import run_command, extract_stdout
from pygitgo.utils.interrupt import exit_interrupted
from pygitgo.utils.repo_context import remote_for


def _pull_interrupt_cleanup(rebase_was_paused=False):
    if rebase_was_paused:
        info("A rebase was already paused before this command. It was left as it is.")
    elif is_rebase_in_progress():
        warning("A rebase is in progress from the interrupted pull.")
        try:
            run_command(["git", "rebase", "--abort"])
        except GitCommandError:
            error("Could not abort rebase automatically.")
            info("Run manually: git rebase --abort")
    else:
        info("No partial rebase detected. Branch is clean.")

    try:
        stash_list = run_command(["git", "stash", "list"])
        if stash_list and "autostash" in stash_list.lower():
            info("An autostash entry was found. Your local changes are safe.")
            info("Run 'gitgo state list' to find it, then 'gitgo state load <id>' to restore it.")
    except GitCommandError:
        pass


def pull_operation(args):
    ensure_inside_git_repository()
    branch = args.branch

    if not branch:
        branch = get_current_branch(safe=True)
        info(f"No branch provided. Pulling latest updates for '{branch}'...")

    remote = remote_for(branch)
    rebase_was_paused = is_rebase_in_progress()

    try:
        try:
            ls_stdout = extract_stdout(run_command(
                ["git", "ls-remote", "--heads", remote, branch],
                loading_msg=f"Checking if '{branch}' exists on remote...",
                return_complete=True,
            ))
            if not ls_stdout.strip():
                error(f"Branch '{branch}' does not exist on the remote.")
                info("Push your local branch first, or verify the branch name.")
                raise GitGoError("Pull aborted: branch not found on remote.")
            else:
                success(f"Branch '{branch}' found on remote.")
        except GitCommandError:
            error(f"Branch '{branch}' does not exist on the remote.")
            info("Push your local branch first, or verify the branch name.")
            raise GitGoError("Pull aborted: branch not found on remote.")

        begin_pull_record(branch)
        pull_stdout = extract_stdout(run_command(
            ["git", "pull", "--rebase=merges", "--autostash", remote, branch],
            loading_msg=f"Downloading latest updates for '{branch}' (auto-saving your code)...",
            ok_text=f"Checked '{branch}'.",
            return_complete=True,
        ))

        finish_pull_record()
        # Git exits 0 even when putting the autostashed edits back conflicts.
        if has_unmerged_files():
            raise GitGoError(
                f"'{branch}' was pulled, but your uncommitted changes conflict with it.\n"
                "Fix the conflict lines in your files, then run 'gitgo resolve'.\n"
                "A copy of your changes is also kept in the stash."
            )
        already_synced = "already up to date" in pull_stdout.lower()

        if already_synced:
            info(f"Already up to date. Your work is already in sync with '{branch}'. Nothing was pulled.")
        else:
            banner(f"Pulled latest updates into '{branch}'.")

    except KeyboardInterrupt:
        exit_interrupted("Pull interrupted (Ctrl+C).", _pull_interrupt_cleanup, rebase_was_paused)

    except GitCommandError as e:
        error_msg = str(e).lower()
        if "conflict" in error_msg or "rebase in progress" in error_msg:
            error("Merge conflict while pulling.")
            write()
            info("1. Open your code editor.")
            info("2. Fix the conflict lines in your files.")
            info("3. Save the files.")
            info("4. Run: gitgo resolve")
            write()
            info("Or, to cancel the pull and go back to how things were:")
            info("Run: gitgo resolve --abort")
            write()
            raise GitGoError("Pull failed: resolve conflicts to continue.")
        else:
            raise GitGoError(f"Failed to pull from remote: {e}")
