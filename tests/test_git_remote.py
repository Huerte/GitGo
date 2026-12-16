from pygitgo.commands.git_remote import (
    confirm_remote_link, handle_rebase,
    add_remote_origin
)
import pytest



def test_confirm_remote_link_success(mocker):
    fake_run = mocker.patch(
        'pygitgo.commands.git_remote.run_command',
        return_value='ok'
    )

    result = confirm_remote_link()
    assert result == True

    fake_run.assert_called_once_with(
        ["git", "ls-remote", "origin"], 
        loading_msg="Testing connection to remote...",
        ok_text="Remote is reachable."
    )

def test_confirm_remote_link_fallback(mocker):
    from pygitgo.exceptions import GitCommandError, GitGoError
    fake_run = mocker.patch(
        'pygitgo.commands.git_remote.run_command',
        side_effect=GitCommandError(["git", "ls-remote"])
    )
    fake_info = mocker.patch('pygitgo.commands.git_remote.info')

    with pytest.raises(GitGoError, match="Connection failed"):
        confirm_remote_link()

    fake_run.assert_called_once_with(
        ["git", "ls-remote", "origin"],
        loading_msg="Testing connection to remote...",
        ok_text="Remote is reachable."
    )
    fake_info.assert_called_once_with("Run: git remote -v to inspect your current remote.")

def test_handle_rebase(mocker):
    from pygitgo.exceptions import GitGoError
    fake_warning = mocker.patch("pygitgo.commands.git_remote.warning")
    fake_info = mocker.patch("pygitgo.commands.git_remote.info")

    with pytest.raises(GitGoError) as exc_info:
        handle_rebase()

    assert "Push aborted: rebase conflict in progress." in str(exc_info.value)
    fake_warning.assert_called_once_with("Conflict detected during rebase.")
    assert fake_info.call_count == 4

def test_add_remote_origin_switch_origin(mocker):
    fake_run = mocker.patch(
        'pygitgo.commands.git_remote.run_command',
        return_value='https://github.com:Huerte/GitGo'
    )
    mocker.patch('pygitgo.commands.git_remote.isinstance', return_value=False)

    url = ".com:Huerte/New-GitGo.git"
    add_remote_origin(url)

    fake_run.assert_called_with(
        ["git", "remote", "set-url", "origin", url], 
        loading_msg="Updating remote URL...",
        ok_text=f"Remote origin set to: {url}"
    )

def test_add_remote_origin_add_origin(mocker):
    from pygitgo.exceptions import GitCommandError
    fake_run = mocker.patch(
        'pygitgo.commands.git_remote.run_command',
        side_effect=[
            GitCommandError(["git", "remote", "get-url"]),
            "added"
        ]
    )

    url = ".com:Huerte/New-GitGo.git"
    add_remote_origin(url)

    fake_run.assert_called_with(
        ["git", "remote", "add", "origin", url], 
        loading_msg="Adding remote origin...",
        ok_text=f"Remote origin set to: {url}"
    )

