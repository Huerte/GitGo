from pygitgo.commands.git_core import git_commit, git_push, ensure_has_remote, has_unmerged_files, ensure_inside_git_repository, begin_pull_record, finish_pull_record
from pygitgo.utils.cli_io import info, error, banner, write
from pygitgo.commands.git_branch import get_current_branch
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.commands.pull import _pull_interrupt_cleanup
from pygitgo.utils.executor import run_command, extract_stdout, err_text
from pygitgo.utils.config import get_config
from pygitgo.utils.interrupt import exit_interrupted
from pygitgo.utils.repo_context import remote_for, push_remote_for
from pygitgo.commands.git_core import is_rebase_in_progress


def _sync_push_interrupt_cleanup():
    info("If a commit was made, it is saved locally.")
    info("Run 'gitgo push' to retry pushing.")


def sync_operation(args):
    ensure_inside_git_repository()

    message = getattr(args, 'message', None)
    try:
        branch = get_current_branch(safe=True)
    except GitCommandError as e:
        raise GitGoError(f"Could not determine current branch: {e}")

    info(f"Starting sync process for branch '{branch}'...")

    remote = remote_for(branch)
    rebase_was_paused = is_rebase_in_progress()

    remote_exists = True
    try:
        run_command(["git", "ls-remote", "--exit-code", "--heads", remote, branch])
    except GitCommandError as e:
        # 'ls-remote --exit-code' uses 2 for "no such branch". Anything else means it never got an answer.
        if e.returncode != 2:
            ensure_has_remote()
            raise GitGoError(
                f"Could not reach '{remote}', so nothing was committed or pushed.\n"
                f"{err_text(e)}\n"
                "Check your connection, or run 'gitgo doctor'."
            )
        remote_exists = False
        info(f"Branch '{branch}' does not exist on the remote yet.")

    if remote_exists:
        try:
            begin_pull_record(branch)
            pull_stdout = extract_stdout(run_command(
                ["git", "pull", "--rebase=merges", "--autostash", remote, branch],
                loading_msg=f"Downloading latest updates for '{branch}'...",
                ok_text="Checked remote.",
                return_complete=True,
            ))
            finish_pull_record()
            # Git exits 0 even when putting the autostashed edits back conflicts.
            if has_unmerged_files():
                raise GitGoError(
                    f"Sync stopped: your uncommitted changes conflict with the latest '{branch}'. Nothing was pushed.\n"
                    "Fix the conflict lines in your files, run 'gitgo resolve', then run 'gitgo sync' again.\n"
                    "A copy of your changes is also kept in the stash."
                )
            if "already up to date" not in pull_stdout.lower():
                info("Latest changes pulled from remote.")
        except KeyboardInterrupt:
            exit_interrupted("Sync interrupted (Ctrl+C).", _pull_interrupt_cleanup, rebase_was_paused)
        except GitCommandError as e:
            error_msg = err_text(e).lower()
            if "conflict" in error_msg or "rebase in progress" in error_msg:
                error("Merge conflict while pulling.")
                write()
                info("Fix the conflicts in your editor, then run 'gitgo resolve'.", required=True)
                raise GitGoError("Sync paused: resolve conflicts to continue.")
            else:
                raise GitGoError(f"Failed to pull from remote: {e}")

    if not message:
        message = get_config("default-message", "chore: new changes applied")
        info(f"No commit message provided. Using default: '{message}'\n")

    try:
        if git_commit(message, allow_sensitive=getattr(args, 'allow_sensitive', False)):
            git_push(branch)    
        else:
            try:
                if remote_exists:
                    unpushed = run_command(["git", "log", "--oneline", f"{push_remote_for(branch)}/{branch}..HEAD"])
                else:
                    unpushed = run_command(["git", "log", "--oneline", "HEAD"])

                if unpushed.strip():
                    info("No new changes to commit, but found unpushed commits.")
                    git_push(branch)
                else:
                    info("Working tree is clean and already up to date with remote.")
                    return
            except GitCommandError:
                git_push(branch)
    except KeyboardInterrupt:
        exit_interrupted("Sync interrupted during push (Ctrl+C).", _sync_push_interrupt_cleanup)
    
    banner(f"Synced '{branch}' with {remote}/{branch}.")
