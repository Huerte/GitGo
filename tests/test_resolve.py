from pygitgo.commands.resolve import resolve_operation
from pygitgo.exceptions import GitCommandError, GitGoError
from unittest.mock import patch, MagicMock
from argparse import Namespace
import pytest

@patch("pygitgo.commands.resolve.abort_pull_conflict")
def test_resolve_abort_flag(mock_abort):
    args = Namespace(abort=True)
    resolve_operation(args)
    mock_abort.assert_called_once()

@patch("pygitgo.commands.resolve.ensure_inside_git_repository")
@patch("pygitgo.commands.resolve.is_rebase_in_progress", return_value=False)
@patch("pygitgo.commands.resolve.info")
def test_resolve_no_conflict(mock_info, mock_rebase, mock_ensure_git):
    args = Namespace(abort=False)
    resolve_operation(args)
    mock_info.assert_called_once_with("No conflict resolution is currently in progress.")

@patch("pygitgo.commands.resolve.ensure_inside_git_repository")
@patch("pygitgo.commands.resolve.run_command")
@patch("pygitgo.commands.resolve.is_rebase_in_progress", return_value=True)
@patch("pygitgo.commands.resolve.banner")
def test_resolve_success(mock_banner, mock_rebase, mock_run, mock_ensure_git):
    mock_run.side_effect = ["", ""]

    args = Namespace(abort=False)
    with patch("pygitgo.commands.resolve.get_unmerged_files", return_value=["a.py"]), \
         patch("pygitgo.commands.resolve.files_with_conflict_markers", return_value=[]), \
         patch("pygitgo.commands.resolve.read_pull_record", return_value=None):
        resolve_operation(args)

    mock_ensure_git.assert_called_once()
    assert mock_run.call_count == 2
    mock_run.assert_any_call(["git", "add", "--", ":(top,literal)a.py"], loading_msg="Staging resolved files...", ok_text="Conflict fixes staged.")
    mock_run.assert_any_call(["git", "rebase", "--continue"], loading_msg="Finishing rebase...", extra_env={"GIT_EDITOR": "true"})
    
    mock_banner.assert_called_once()

@patch("pygitgo.commands.resolve.ensure_inside_git_repository")
def test_resolve_status_error(mock_ensure_git):
    mock_ensure_git.side_effect = GitGoError("Not inside a git repository. Run 'gitgo init' or 'gitgo link' first.")
    
    args = Namespace(abort=False)
    with pytest.raises(GitGoError, match="Not inside a git repository"):
        resolve_operation(args)

@patch("pygitgo.commands.resolve.ensure_inside_git_repository")
@patch("pygitgo.commands.resolve.run_command")
@patch("pygitgo.commands.resolve.is_rebase_in_progress", return_value=True)
def test_resolve_still_conflicted(mock_rebase, mock_run, mock_ensure_git):
    mock_run.side_effect = [
        "",
        GitCommandError(["git", "rebase", "--continue"], stderr="you must edit all merge conflicts", returncode=1)
    ]

    args = Namespace(abort=False)
    with patch("pygitgo.commands.resolve.get_unmerged_files", return_value=["a.py"]), \
         patch("pygitgo.commands.resolve.files_with_conflict_markers", return_value=[]):
        with pytest.raises(GitGoError, match="You still have unresolved conflicts"):
            resolve_operation(args)

@patch("pygitgo.commands.resolve.ensure_inside_git_repository")
@patch("pygitgo.commands.resolve.run_command")
@patch("pygitgo.commands.resolve.is_rebase_in_progress", return_value=True)
def test_resolve_other_error(mock_rebase, mock_run, mock_ensure_git):
    mock_run.side_effect = [
        "",
        GitCommandError(["git", "rebase", "--continue"], stderr="some weird error occurred", returncode=1)
    ]
    
    args = Namespace(abort=False)
    with patch("pygitgo.commands.resolve.get_unmerged_files", side_effect=[["a.py"], []]), \
         patch("pygitgo.commands.resolve.files_with_conflict_markers", return_value=[]):
        with pytest.raises(GitGoError, match="Resolve failed: some weird error occurred"):
            resolve_operation(args)
