from pygitgo.utils.cli_io import warning, info, success, error, confirm, banner, write
from pygitgo.commands.git_branch import (
    is_branch_exist, get_current_branch, git_new_branch, get_main_branch,
)
from pygitgo.commands.stash import (
    git_stash_pop, git_stash_push, git_stash_apply, git_stash_drop
)
from pygitgo.commands.git_core import ensure_inside_git_repository, git_dir_path, is_rebase_in_progress, paused_operation
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.executor import run_command, extract_stdout, err_text
from pathlib import Path
from pygitgo.utils.interrupt import exit_interrupted
from pygitgo.utils.repo_context import remote_for
from pygitgo.utils.config import get_config


def has_pushed_commits(ref, remote, main_branch):
    """True if `ref` has commits of its own that are already on a remote.

    Rebasing those would rewrite published history. If Git cannot tell us, assume
    they are published, because merging is the choice that rewrites nothing.
    """
    base = f"refs/remotes/{remote}/{main_branch}"
    try:
        own = int(run_command(["git", "rev-list", "--count", ref, "--not", base]))
        private = int(run_command(["git", "rev-list", "--count", ref, "--not", base, "--remotes"]))
    except (GitCommandError, ValueError):
        return True
    return own > private


def sync_pull_command(ref, remote, main_branch):
    if has_pushed_commits(ref, remote, main_branch):
        return ["git", "pull", "--no-rebase", "--ff", "--no-edit", "--autostash", remote, main_branch]
    return ["git", "pull", "--rebase=merges", "--autostash", remote, main_branch]


def _sync_with_main(target_branch, stashed_code, paused_before):
    """Bring main into the current branch. Returns False if it stopped on a conflict."""
    main_branch = get_main_branch()
    remote = remote_for(main_branch)
    command = sync_pull_command("HEAD", remote, main_branch)
    if "--no-rebase" in command:
        info(f"'{target_branch}' has commits you already pushed, so '{main_branch}' will be merged in instead of rebased.")

    try:
        pull_stdout = extract_stdout(run_command(
            command,
            loading_msg=f"Syncing '{target_branch}' with latest from '{main_branch}'...",
            ok_text=f"Checked '{main_branch}'.",
            return_complete=True,
        ))
    except GitCommandError:
        paused = paused_operation() if paused_before is None else None
        if paused not in ("merge", "rebase"):
            warning(f"Could not sync from '{main_branch}': no remote or no internet.")
            info(f"On '{target_branch}', but not yet synced with '{main_branch}'.")
            return True

        warning(f"Sync from '{main_branch}' hit a conflict.")
        if not stashed_code:
            info("Fix the conflict files, then run: gitgo resolve")
            info("Or cancel the sync with: gitgo resolve --abort")
            return False

        # Local changes cannot be restored into a half-finished merge or rebase.
        try:
            run_command(["git", paused, "--abort"])
        except GitCommandError as e:
            raise GitGoError(
                f"Could not undo the {paused}: {err_text(e)}\n"
                "Your uncommitted changes are safe in a stash. Run 'gitgo state list' to see them."
            )
        info(f"You have uncommitted changes, so the sync was undone and '{target_branch}' was not synced.")
        info(f"To sync later, commit your work, then run: git {paused} {remote}/{main_branch}")
        return True

    if "already up to date" in pull_stdout.lower():
        info(f"'{target_branch}' was already up to date with '{main_branch}'.")
    else:
        info(f"'{target_branch}' synced with latest commits from '{main_branch}'.")
    return True


def undo_jump_operation(original_branch, stashed_code, created_branch=None):
    if created_branch:
        run_command(["git", "checkout", original_branch], loading_msg=f"Jumping you back to the original branch '{original_branch}'...")
        try:
            ok_text = None if stashed_code else f"Canceled safely. Back on '{original_branch}'."
            run_command(["git", "branch", "-D", created_branch], loading_msg=f"Removing the empty branch '{created_branch}'...", ok_text=ok_text)
        except GitCommandError:
            warning(f"Could not delete branch '{created_branch}'. Remove it manually with: git branch -D {created_branch}")
    else:
        run_command(["git", "reset", "--hard", "HEAD"], loading_msg="Canceling... Putting your files back exactly how they were...", ok_text="Files restored to original state.")
        ok_text = None if stashed_code else f"Canceled safely. Back on '{original_branch}'."
        run_command(['git', 'checkout', original_branch], loading_msg=f"Jumping you back to the original branch '{original_branch}'...", ok_text=ok_text)

    if stashed_code:
        pop_result = git_stash_pop(ok_text=f"Canceled safely. Back on '{original_branch}'. Your code is safe.")
        if not pop_result:
            warning("Could not restore your unsaved changes automatically. Run 'gitgo state list' to recover them.")


def _jump_interrupt_cleanup(original_branch, stashed_code, created_branch, rebase_was_paused=False, merge_may_be_ours=False):
    if merge_may_be_ours:
        try:
            run_command(["git", "merge", "--abort"])
            info("In-progress merge aborted.")
        except GitCommandError:
            pass

    if not rebase_was_paused:
        try:
            run_command(["git", "rebase", "--abort"])
            info("In-progress rebase aborted.")
        except GitCommandError:
            pass

    try:
        current_branch = get_current_branch()
    except GitCommandError:
        current_branch = original_branch

    if current_branch != original_branch:
        try:
            undo_jump_operation(original_branch, stashed_code, created_branch)
        except GitCommandError:
            warning(f"Could not auto-revert. You are on '{current_branch}'.")
            warning(f"Run manually: git checkout {original_branch}")
            if stashed_code:
                warning("Then restore your stash: git stash pop")
    elif stashed_code:
        pop_result = git_stash_pop(ok_text="Your stashed changes have been restored.")
        if not pop_result:
            warning("Could not restore stash automatically. Run 'gitgo state list' to find it.")
    else:
        success("No git state was changed. Your files are safe.")


def _restore_after_failed_switch(stashed_code):
    """The switch did not happen, so put back what was stashed for it."""
    if not stashed_code:
        return
    if git_stash_pop(loading_msg="Restoring your local changes..."):
        info("Your local changes are back where they were.")
    else:
        warning("Your local changes are saved in a stash but could not be restored automatically.")
        warning("Run 'gitgo state list' to recover them.")


def jump_operation(args):
    ensure_inside_git_repository()
    rebase_was_paused = is_rebase_in_progress()
    target_branch = args.branch
    if target_branch is None:
        from pygitgo.commands.branch_picker import pick_branch
        target_branch = pick_branch()
        if target_branch is None:
            return
    sync = getattr(args, "sync", None)
    if not isinstance(sync, bool):
        sync = get_config("jump-sync", "false").lower() == "true"
    paused_before = paused_operation() if sync else None
    original_branch = get_current_branch(safe=True)

    if original_branch == target_branch:
        warning(f"Already on branch '{target_branch}'.")
        return

    try:
        has_changes = run_command(["git", "status", "--porcelain"], loading_msg="Checking for local changes...")
    except GitCommandError as e:
        stderr = err_text(e)
        if "not a git repository" in stderr.lower():
            raise GitGoError("Not inside a git repository. Run 'gitgo init' or 'gitgo link' first.")
        raise GitGoError(f"Could not check repository status: {stderr}")

    stashed_code = False
    created_branch = None

    try:
        if has_changes.strip():
            stash_result = git_stash_push(label="GitGo Jump Auto-Stash", loading_msg="Auto-saving local changes before switching...")
            if not stash_result:
                git_dir = git_dir_path() or Path(".git")
                lock_file = git_dir / "index.lock"
                if lock_file.exists():
                    warning("A stale lock file is blocking git.")
                    info(f"Delete this file and try again: {lock_file.absolute()}")
                elif is_rebase_in_progress():
                    warning("A rebase is in progress. Finish or abort it first.")
                    info("Abort with: gitgo resolve --abort")
                else:
                    warning("Could not auto-save changes before switching.")
                    info("Run: git status to see what is blocking the stash.")
                raise GitGoError("Jump aborted: could not save local changes.")
            stashed_code = True

        if not is_branch_exist(target_branch):
            write()
            warning(f"Branch '{target_branch}' does not exist.")
            try:
                confirmed = confirm(f"Create '{target_branch}' and switch to it? (y/n): ", require_tty=True)
            except GitGoError:
                if stashed_code:
                    pop_result = git_stash_pop(loading_msg="Restoring your local changes...")
                    if not pop_result:
                        warning("Could not restore changes automatically. Run 'gitgo state list' to recover them.")
                raise
            if not confirmed:
                info("Jump canceled.")
                if stashed_code:
                    pop_result = git_stash_pop(loading_msg="Restoring your local changes...")
                    if not pop_result:
                        warning("Could not restore changes automatically. Run 'gitgo state list' to recover them.")
                return

            ok_text = f"Branch '{target_branch}' created." if stashed_code else f"On '{target_branch}'."
            try:
                git_new_branch(target_branch, ok_text=ok_text)
            except GitGoError:
                _restore_after_failed_switch(stashed_code)
                raise
            created_branch = target_branch
        else:
            try:
                run_command(
                    ["git", "checkout", target_branch],
                    loading_msg=f"Switching to '{target_branch}'...",
                    ok_text=f"Switched to '{target_branch}'."
                )
            except GitCommandError as e:
                _restore_after_failed_switch(stashed_code)
                raise GitGoError(f"Could not switch to '{target_branch}': {err_text(e)}")
            if sync:
                if not _sync_with_main(target_branch, stashed_code, paused_before):
                    raise GitGoError(f"You are on '{target_branch}', but the sync stopped on a conflict.")
            else:
                info(f"On '{target_branch}'. Not synced with main (use 'gitgo jump --sync' or 'gitgo config set jump-sync true').")

        if stashed_code:
            apply_result = git_stash_apply(loading_msg="Restoring your local changes...")
            if not apply_result:
                write()
                error("CONFLICT: Your local changes clash with the target branch.")
                write()
                info("Option [Y]: Stay here and fix the conflict lines in your files.")
                info("Option [N]: Undo the switch and go back to where you started.")
                write()
                if not confirm("Fix the conflicts yourself? (y = stay / n = go back): "):
                    undo_jump_operation(original_branch, stashed_code, created_branch)
                    return
                else:
                    write()
                    success(f"On '{target_branch}'. Fix the conflict markers in your files.")
                    warning("Your stash backup is still saved. Run 'gitgo state list' to see it.")
                    return
            else:
                drop_result = git_stash_drop(loading_msg="Cleaning up temporary stash...", ok_text=f"On '{target_branch}'. Your changes came with you.")
                if not drop_result:
                    warning("Could not clean up the temporary stash. Run 'gitgo state list' to remove it manually.")

        if not getattr(args, "nested", False):
            sub = "Local changes carried over." if stashed_code else ""
            banner(f"Switched to '{target_branch}'.", sub)
        return

    except KeyboardInterrupt:
        exit_interrupted("Jump interrupted (Ctrl+C).", _jump_interrupt_cleanup, original_branch, stashed_code, created_branch, rebase_was_paused, sync and paused_before is None)

