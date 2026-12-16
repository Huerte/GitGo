from pygitgo.exceptions import DeclinedError, GitGoError
from pygitgo.main import main
import pytest
import sys


@pytest.fixture
def _patch_startup(mocker):
    mocker.patch("pygitgo.main.ensure_first_run_setup")
    mocker.patch("pygitgo.main.check_for_updates_background")
    mocker.patch("pygitgo.main.cached_update_notice", return_value=None)


def test_main_version_flag(mocker, capsys):
    mocker.patch.object(sys, "argv", ["gitgo", "-v"])
    mocker.patch("pygitgo.main.get_version", return_value="1.8.2")
    mock_notice = mocker.patch("pygitgo.main.cached_update_notice", return_value=None)

    main()

    captured = capsys.readouterr()
    assert "GitGo 1.8.2" in captured.out
    mock_notice.assert_called_once_with("1.8.2")


def test_main_ready_flag(mocker, capsys):
    mocker.patch.object(sys, "argv", ["gitgo", "--ready"])
    mocker.patch("pygitgo.main.get_version", return_value="1.8.2")

    main()

    captured = capsys.readouterr()
    assert "GitGo 1.8.2" in captured.out


def test_main_no_command_prints_help(mocker, capsys, _patch_startup):
    mocker.patch.object(sys, "argv", ["gitgo"])
    mock_banner = mocker.patch("pygitgo.utils.banner.show_banner")

    main()

    mock_banner.assert_called_once()



@pytest.mark.parametrize("command,target", [
    ("jump", "pygitgo.commands.jump.jump_operation"),
    ("link", "pygitgo.commands.link.link_operation"),
    ("push", "pygitgo.commands.push.push_operation"),
    ("state", "pygitgo.commands.state.state_operation"),
    ("user", "pygitgo.commands.user.user_operation"),
    ("config", "pygitgo.commands.config.config_operation"),
    ("undo", "pygitgo.commands.undo.undo_operation"),
    ("pull", "pygitgo.commands.pull.pull_operation"),
    ("repo", "pygitgo.commands.repo.repo_operation"),
    ("new", "pygitgo.commands.new.new_operation"),
    ("init", "pygitgo.commands.init.init_operation"),
    ("log", "pygitgo.commands.log.log_operation"),
])
def test_main_dispatches_command(mocker, _patch_startup, command, target):
    mocker.patch.object(sys, "argv", ["gitgo", command] + _argv_tail(command))
    mock_handler = mocker.patch(target)

    main()

    mock_handler.assert_called_once()


def _argv_tail(command):
    tails = {
        "jump": ["feature"],
        "link": ["https://github.com/user/repo.git"],
        "push": [],
        "state": ["list"],
        "user": [],
        "config": ["get", "default-branch"],
        "undo": ["commit"],
        "pull": [],
        "repo": [],
        "new": ["my-app"],
        "init": ["my-app"],
        "log": [],
    }
    return tails[command]


def test_main_init_passes_standalone(mocker, _patch_startup):
    mocker.patch.object(sys, "argv", ["gitgo", "init", "my-app"])
    mock_init = mocker.patch("pygitgo.commands.init.init_operation")

    main()

    mock_init.assert_called_once()
    assert mock_init.call_args.kwargs["standalone"] is True


def test_main_declined_error_exits_three(mocker, _patch_startup):
    mocker.patch.object(sys, "argv", ["gitgo", "push"])
    mocker.patch("pygitgo.commands.push.push_operation", side_effect=DeclinedError("needs terminal"))
    mock_error = mocker.patch("pygitgo.main.error")

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 3
    mock_error.assert_called_once_with("needs terminal")


def test_main_gitgo_error_exits_one(mocker, _patch_startup):
    mocker.patch.object(sys, "argv", ["gitgo", "push"])
    mocker.patch("pygitgo.commands.push.push_operation", side_effect=GitGoError("push failed"))
    mock_error = mocker.patch("pygitgo.main.error")

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
    mock_error.assert_called_once_with("push failed")


def test_main_keyboard_interrupt_exits_130(mocker, _patch_startup):
    mocker.patch.object(sys, "argv", ["gitgo", "push"])
    mocker.patch("pygitgo.commands.push.push_operation", side_effect=KeyboardInterrupt())
    mock_warning = mocker.patch("pygitgo.main.warning")

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 130
    mock_warning.assert_called_once_with("Operation canceled.")
