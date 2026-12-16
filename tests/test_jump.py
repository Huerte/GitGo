from pygitgo.commands.jump import undo_jump_operation, jump_operation, _jump_interrupt_cleanup
from pygitgo.exceptions import GitCommandError, GitGoError
from conftest import capture_system_exit_code
from argparse import Namespace
from pathlib import Path
import pytest

def make_args(branch, nested=False, sync=True):
    return Namespace(branch=branch, nested=nested, sync=sync)

def test_undo_jump_operation_no_stash(mocker):
    fake_run = mocker.patch('pygitgo.commands.jump.run_command', return_value='')
    fake_pop = mocker.patch('pygitgo.commands.jump.git_stash_pop', return_value=True)

    undo_jump_operation("original_branch", False)

    fake_run.assert_any_call(
        ["git", "reset", "--hard", "HEAD"],
        loading_msg="Canceling... Putting your files back exactly how they were...",
        ok_text="Files restored to original state."
    )
    fake_run.assert_any_call(
        ['git', 'checkout', "original_branch"],
        loading_msg="Jumping you back to the original branch 'original_branch'...",
        ok_text="Canceled safely. Back on 'original_branch'."
    )
    fake_pop.assert_not_called()

def test_undo_jump_operation_with_stash(mocker):
    fake_run = mocker.patch('pygitgo.commands.jump.run_command', return_value='')
    fake_pop = mocker.patch('pygitgo.commands.jump.git_stash_pop', return_value=True)

    undo_jump_operation("original_branch", True)

    fake_run.assert_any_call(
        ["git", "reset", "--hard", "HEAD"],
        loading_msg="Canceling... Putting your files back exactly how they were...",
        ok_text="Files restored to original state."
    )
    fake_run.assert_any_call(
        ['git', 'checkout', "original_branch"],
        loading_msg="Jumping you back to the original branch 'original_branch'...",
        ok_text=None
    )
    fake_pop.assert_called_once_with(ok_text="Canceled safely. Back on 'original_branch'. Your code is safe.")

def test_undo_jump_operation_deletes_ghost_branch(mocker):
    fake_run = mocker.patch('pygitgo.commands.jump.run_command', return_value='')
    fake_pop = mocker.patch('pygitgo.commands.jump.git_stash_pop', return_value=True)

    undo_jump_operation("original_branch", True, created_branch="ghost-branch")

    fake_run.assert_any_call(
        ['git', 'checkout', "original_branch"],
        loading_msg="Jumping you back to the original branch 'original_branch'..."
    )
    fake_run.assert_any_call(
        ["git", "branch", "-D", "ghost-branch"],
        loading_msg="Removing the empty branch 'ghost-branch'...",
        ok_text=None
    )
    fake_pop.assert_called_once_with(ok_text="Canceled safely. Back on 'original_branch'. Your code is safe.")

def test_jump_operation_same_branch(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='main')
    fake_warning = mocker.patch('pygitgo.commands.jump.warning')

    assert capture_system_exit_code(lambda: jump_operation(make_args('main'))) == 0
    fake_warning.assert_called_with("Already on branch 'main'.")

def test_jump_operation_not_valid_repo(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.warning')
    mocker.patch(
        'pygitgo.commands.jump.run_command',
        side_effect=GitCommandError(['git', 'status'], stderr='not a repo', returncode=128)
    )

    assert capture_system_exit_code(lambda: jump_operation(make_args('main'))) == 1

def test_jump_operation_has_changes_exit(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.run_command', return_value='M file.txt')
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=False)
    mocker.patch('pathlib.Path.exists', return_value=False)
    
    with pytest.raises(GitGoError, match="Jump aborted: could not save local changes."):
        jump_operation(make_args('main'))

def test_jump_operation_has_changes_moves_to_branch(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    fake_stash = mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=True)
    mocker.patch('pygitgo.commands.jump.git_stash_apply', return_value=True)
    fake_drop = mocker.patch('pygitgo.commands.jump.git_stash_drop', return_value=True)
    mocker.patch('pygitgo.commands.jump.run_command', side_effect=lambda *a, **kw: 'M file.txt' if a[0] == ['git', 'status', '--porcelain'] else 'ok')

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0
    fake_stash.assert_called_once()
    fake_drop.assert_called_once()

def test_jump_operation_no_changes(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.has_pushed_commits', return_value=False)
    mocker.patch('pygitgo.commands.jump.run_command', side_effect=['', 'ok', 'ok'])

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0

def test_jump_operation_save_changes_error(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.run_command', return_value='M file.txt')
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=False)
    mocker.patch('pathlib.Path.exists', return_value=True) 
    fake_warning = mocker.patch('pygitgo.commands.jump.warning')

    with pytest.raises(GitGoError):
        jump_operation(make_args('main'))
    fake_warning.assert_any_call("A stale lock file is blocking git.")

def test_jump_operation_branch_not_exist_cancel_operation(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=False)
    mocker.patch('pygitgo.commands.jump.confirm', return_value=False)

    fake_info = mocker.patch('pygitgo.commands.jump.info')
    mocker.patch('pygitgo.commands.jump.run_command', return_value='M file.txt')
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=True)
    fake_pop = mocker.patch('pygitgo.commands.jump.git_stash_pop', return_value=True)

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0

    fake_info.assert_any_call("Jump canceled.")
    fake_pop.assert_called_once()

def test_jump_operation_branch_not_exist_create_branch(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=False)
    fake_new_branch = mocker.patch('pygitgo.commands.jump.git_new_branch', return_value=None)
    mocker.patch('pygitgo.commands.jump.confirm', return_value=True)

    mocker.patch(
        'pygitgo.commands.jump.run_command',
        side_effect=lambda *a, **kw: 'M file.txt' if a[0] == ['git', 'status', '--porcelain'] else 'ok'
    )
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=True)
    fake_apply = mocker.patch('pygitgo.commands.jump.git_stash_apply', return_value=True)
    fake_drop = mocker.patch('pygitgo.commands.jump.git_stash_drop', return_value=True)

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0
    fake_new_branch.assert_called_once()
    fake_apply.assert_called_once()
    fake_drop.assert_called_once()

def test_jump_operation_sync_fail_stay(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)

    fake_info = mocker.patch('pygitgo.commands.jump.info')

    def _run(*args, **kwargs):
        cmd = args[0]
        if cmd == ['git', 'status', '--porcelain']:
            return ''
        if cmd[1] == 'pull':
            raise GitCommandError(cmd, stderr='no internet', returncode=1)
        return 'ok'

    mocker.patch('pygitgo.commands.jump.run_command', side_effect=_run)

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0
    fake_info.assert_any_call("On 'feature', but not yet synced with 'main'.")

def test_jump_operation_merge_conflict_cancel(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.undo_jump_operation', return_value=None)
    mocker.patch('pygitgo.commands.jump.confirm', return_value=False)

    fake_error = mocker.patch('pygitgo.commands.jump.error')

    mocker.patch(
        'pygitgo.commands.jump.run_command',
        side_effect=lambda *a, **kw: 'M file.txt' if a[0] == ['git', 'status', '--porcelain'] else 'ok'
    )
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=True)
    mocker.patch('pygitgo.commands.jump.git_stash_apply', return_value=False)

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0
    fake_error.assert_any_call("CONFLICT: Your local changes clash with the target branch.")

def test_jump_operation_merge_conflict_stay(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.confirm', return_value=True)

    fake_success = mocker.patch('pygitgo.commands.jump.success')
    fake_warning = mocker.patch('pygitgo.commands.jump.warning')

    mocker.patch(
        'pygitgo.commands.jump.run_command',
        side_effect=lambda *a, **kw: 'M file.txt' if a[0] == ['git', 'status', '--porcelain'] else 'ok'
    )
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=True)
    mocker.patch('pygitgo.commands.jump.git_stash_apply', return_value=False)

    assert capture_system_exit_code(lambda: jump_operation(make_args('feature'))) == 0
    fake_success.assert_any_call("On 'feature'. Fix the conflict markers in your files.")
    fake_warning.assert_any_call("Your stash backup is still saved. Run 'gitgo state list' to see it.")

def test_jump_keyboard_interrupt_during_checkout(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mock_warning = mocker.patch('pygitgo.utils.interrupt.warning')
    mock_cleanup = mocker.patch('pygitgo.commands.jump._jump_interrupt_cleanup')

    def side_effect(cmd, *args, **kwargs):
        if cmd == ['git', 'status', '--porcelain']:
            return ''
        if cmd == ['git', 'checkout', 'feature']:
            raise KeyboardInterrupt()
        return 'ok'

    mocker.patch('pygitgo.commands.jump.run_command', side_effect=side_effect)

    with pytest.raises(SystemExit) as exc_info:
        jump_operation(make_args('feature'))

    assert exc_info.value.code == 130
    mock_warning.assert_called_with("Jump interrupted (Ctrl+C).")
    mock_cleanup.assert_called_once_with('main', False, None, False, True)

def test_jump_keyboard_interrupt_after_stash(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.confirm', return_value=True)
    mocker.patch('pygitgo.commands.jump.git_stash_push', return_value=True)
    mock_cleanup = mocker.patch('pygitgo.commands.jump._jump_interrupt_cleanup')

    def side_effect(cmd, *args, **kwargs):
        if cmd == ['git', 'status', '--porcelain']:
            return 'M file.txt'
        if cmd[0] == 'git' and cmd[1] == 'checkout':
            raise KeyboardInterrupt()
        return 'ok'

    mocker.patch('pygitgo.commands.jump.run_command', side_effect=side_effect)

    with pytest.raises(SystemExit) as exc_info:
        jump_operation(make_args('feature'))

    assert exc_info.value.code == 130
    mock_cleanup.assert_called_once_with('main', True, None, False, True)

def test_undo_jump_operation_delete_branch_fails(mocker):
    fake_run = mocker.patch('pygitgo.commands.jump.run_command')
    fake_run.side_effect = [
        "",
        GitCommandError(["branch", "-D", "feat"])
    ]
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    undo_jump_operation("main", False, created_branch="feat")
    fake_warning.assert_any_call("Could not delete branch 'feat'. Remove it manually with: git branch -D feat")

def test_undo_jump_operation_pop_fails(mocker):
    mocker.patch('pygitgo.commands.jump.run_command', return_value="")
    mocker.patch("pygitgo.commands.jump.git_stash_pop", return_value=False)
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    undo_jump_operation("main", True)
    fake_warning.assert_any_call("Could not restore your unsaved changes automatically. Run 'gitgo state list' to recover them.")

def test_jump_interrupt_cleanup_exceptions(mocker):
    mocker.patch("pygitgo.commands.jump.run_command", side_effect=GitCommandError(["rebase", "--abort"]))
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="feat")
    mocker.patch("pygitgo.commands.jump.undo_jump_operation", side_effect=GitCommandError(["undo"]))
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    _jump_interrupt_cleanup("main", True, "feat")
    fake_warning.assert_any_call("Could not auto-revert. You are on 'feat'.")

def test_jump_interrupt_cleanup_pop_fails(mocker):
    mocker.patch("pygitgo.commands.jump.run_command", return_value="")
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.git_stash_pop", return_value=False)
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    _jump_interrupt_cleanup("main", True, None)
    fake_warning.assert_any_call("Could not restore stash automatically. Run 'gitgo state list' to find it.")

def test_jump_operation_status_error(mocker):
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.run_command", side_effect=GitCommandError(["status"], stderr="some other error"))
    with pytest.raises(GitGoError) as ex:
        jump_operation(make_args("feat"))
    assert "Could not check repository status" in str(ex.value)

def test_jump_operation_stash_fails_rebase_in_progress(mocker):
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.run_command", side_effect=["M file.py", ""])
    mocker.patch("pygitgo.commands.jump.git_stash_push", return_value=False)
    def mock_exists(self):
        return "rebase-merge" in str(self)
    mocker.patch.object(Path, "exists", mock_exists)
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    with pytest.raises(GitGoError):
        jump_operation(make_args("feat"))
    fake_warning.assert_any_call("A rebase is in progress. Finish or abort it first.")

def test_jump_operation_stash_fails_generic(mocker):
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.run_command", side_effect=["M file.py", ""])
    mocker.patch("pygitgo.commands.jump.git_stash_push", return_value=False)
    mocker.patch("pathlib.Path.exists", return_value=False)
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    with pytest.raises(GitGoError):
        jump_operation(make_args("feat"))
    fake_warning.assert_any_call("Could not auto-save changes before switching.")

def test_jump_operation_new_branch_not_exist_cancel_pop_fails(mocker):
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.is_branch_exist", return_value=False)
    mocker.patch("pygitgo.commands.jump.confirm", return_value=False)
    mocker.patch("pygitgo.commands.jump.run_command", return_value="M file.py")
    mocker.patch("pygitgo.commands.jump.git_stash_push", return_value=True)
    mocker.patch("pygitgo.commands.jump.git_stash_pop", return_value=False)
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    assert capture_system_exit_code(lambda: jump_operation(make_args("feat"))) == 0
    fake_warning.assert_any_call("Could not restore changes automatically. Run 'gitgo state list' to recover them.")

def test_jump_operation_sync_fails_generic(mocker):
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.is_branch_exist", return_value=True)
    mocker.patch("pygitgo.commands.jump.get_main_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.has_pushed_commits", return_value=False)
    mocker.patch("pygitgo.commands.jump.paused_operation", return_value=None)
    mocker.patch("pygitgo.commands.jump.run_command", side_effect=[
        "",
        "",
        GitCommandError(["pull"], stderr="network error")
    ])
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    assert capture_system_exit_code(lambda: jump_operation(make_args("feat"))) == 0
    fake_warning.assert_any_call("Could not sync from 'main': no remote or no internet.")

def test_jump_operation_stash_apply_fails_drop_fails(mocker):
    mocker.patch("pygitgo.commands.jump.get_current_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.is_branch_exist", return_value=True)
    mocker.patch("pygitgo.commands.jump.get_main_branch", return_value="main")
    mocker.patch("pygitgo.commands.jump.git_stash_push", return_value=True)
    mocker.patch("pygitgo.commands.jump.git_stash_apply", return_value=True)
    mocker.patch("pygitgo.commands.jump.git_stash_drop", return_value=False)
    mocker.patch("pygitgo.commands.jump.run_command", side_effect=lambda *a, **kw: "M file.py" if a[0] == ["git", "status", "--porcelain"] else "ok")
    fake_warning = mocker.patch("pygitgo.commands.jump.warning")
    assert capture_system_exit_code(lambda: jump_operation(make_args("feat"))) == 0
    fake_warning.assert_any_call("Could not clean up the temporary stash. Run 'gitgo state list' to remove it manually.")


def test_jump_does_not_pull_main_by_default(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.get_config', return_value='false')
    fake_main = mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    fake_run = mocker.patch('pygitgo.commands.jump.run_command', return_value='')
    fake_info = mocker.patch('pygitgo.commands.jump.info')

    jump_operation(Namespace(branch='feature', nested=False))

    cmds = [c.args[0] for c in fake_run.call_args_list]
    assert ['git', 'checkout', 'feature'] in cmds
    assert not any(c[:2] == ['git', 'pull'] for c in cmds)
    fake_main.assert_not_called()
    assert any("Not synced with main" in str(c) for c in fake_info.call_args_list)


def test_jump_pulls_main_when_config_enabled(mocker):
    mocker.patch('pygitgo.commands.jump.get_current_branch', return_value='master')
    mocker.patch('pygitgo.commands.jump.is_branch_exist', return_value=True)
    mocker.patch('pygitgo.commands.jump.get_config', return_value='true')
    mocker.patch('pygitgo.commands.jump.get_main_branch', return_value='main')
    mocker.patch('pygitgo.commands.jump.has_pushed_commits', return_value=False)
    fake_run = mocker.patch('pygitgo.commands.jump.run_command', return_value='')

    jump_operation(Namespace(branch='feature', nested=False))

    cmds = [c.args[0] for c in fake_run.call_args_list]
    assert ['git', 'pull', '--rebase=merges', '--autostash', 'origin', 'main'] in cmds
