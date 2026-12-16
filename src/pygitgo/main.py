from pygitgo.utils.update_checker import check_for_updates_background, cached_update_notice
from pygitgo.utils.cli_io import info, warning, error, write, _highlight_cmd, set_verbosity
from pygitgo.utils.bootstrap import ensure_first_run_setup
from pygitgo.exceptions import DeclinedError, GitGoError
import argparse
from importlib import import_module
import sys



def get_version():
    try:
        from importlib.metadata import version
        return version("pygitgo")
    except Exception:
        return "dev"


class ColorHelpFormatter(argparse.RawDescriptionHelpFormatter):
    def _format_action(self, action):
        result = super()._format_action(action)
        return _highlight_cmd(result)

    def format_help(self):
        result = super().format_help()
        return _highlight_cmd(result)


def _add_subcommand(subparsers, name, help, epilog=None, description=None):
    kwargs = {
        "help": help,
        "formatter_class": ColorHelpFormatter
    }
    if epilog is not None:
        kwargs["epilog"] = epilog
    if description is not None:
        kwargs["description"] = description
    sub = subparsers.add_parser(name, **kwargs)
    sub.add_argument("-y", "--yes", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    return sub


def main():
    parser = argparse.ArgumentParser(
        prog='gitgo',
        description="GitGo CLI - Your Fast Git Companion",
        epilog="Use 'gitgo <command> -h' for help on a specific command."
    )
    
    parser.add_argument("-v", "-V", "--version", action="store_true", help="show program's version number and exit")
    parser.add_argument("-r", "--ready", action="store_true", help=argparse.SUPPRESS)

    parser.add_argument("-y", "--yes", action="store_true", help="Answer yes to non-destructive confirmation prompts")
    parser.add_argument("-q", "--quiet", action="store_true", help="Hide all non-error output")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose debug output")

    subparsers = parser.add_subparsers(title="Commands", dest="command")
    subparsers.required = False

    jump_parser = _add_subcommand(
        subparsers,
        "jump",
        help="Switch to another branch, saving your current work automatically if needed",
        epilog="Examples:\n  gitgo jump feature/login          Switch to 'feature/login' branch"
    )
    jump_parser.add_argument("--sync", action="store_true", default=None, help="Also pull the latest main into the target branch (rebase). Off by default.")
    jump_parser.add_argument("branch", help="The name of the branch to jump to")

    link_parser = _add_subcommand(
        subparsers,
        "link",
        help="Connect a local project to a remote repository (initializes if needed)",
        epilog=(
            "Examples:\n"
            "  gitgo link https://github.com/user/repo.git               Connect to a remote repo\n"
            "  gitgo link https://github.com/user/repo.git 'First commit' Connect with a custom first commit message"
        )
    )
    link_parser.add_argument("--allow-sensitive", action="store_true", help="Commit files that look like secrets (.env, *.pem, private keys) without asking")
    link_parser.add_argument("url", help="The GitHub repository URL to link")
    link_parser.add_argument("message", nargs="?", default="Initial commit", help="Custom commit message")

    push_parser = _add_subcommand(
        subparsers,
        "push",
        help="Commit and push changes to remote",
        epilog=(
            "Examples:\n"
            "  gitgo push                        Push current branch using defaults (shows which defaults are used)\n"
            "  gitgo push main 'fix auth bug'    Push to 'main' with a specific message\n"
            "  gitgo push 'fix auth bug'         Push current branch with a custom message\n"
            "                                    (a single argument that is not a branch name is treated as the message)\n"
            "  gitgo push -n feature/login 'add login'   Create new branch and push\n"
            "  gitgo push -s main 'fix bug'      Pick which files to include before pushing"
        )
    )
    push_parser.add_argument("-n", "--new", action="store_true", help="Create a new branch before pushing")
    push_parser.add_argument("-s", "--select", action="store_true", help="Interactively select which files to stage")
    push_parser.add_argument("--allow-sensitive", action="store_true", help="Commit files that look like secrets (.env, *.pem, private keys) without asking")
    push_parser.add_argument("branch", nargs="?", default=None, help="Branch to push to (default: current branch)")
    push_parser.add_argument("message", nargs="?", default=None, help="Commit message")

    state_parser = _add_subcommand(
        subparsers,
        "state",
        help="Temporarily save and restore your work-in-progress",
        epilog=(
            "Examples:\n"
            "  gitgo state list                  Show all saved snapshots\n"
            "  gitgo state save 'halfway done'   Save current work with a name\n"
            "  gitgo state load 1                Restore a snapshot by its number\n"
            "  gitgo state delete 1              Delete a specific snapshot\n"
            "  gitgo state delete -a             Delete all snapshots"
        )
    )
    state_parser.add_argument(
        "action",
        nargs="?",
        choices=["list", "save", "load", "delete"],
        metavar="action",
        default=None,
        help="list, save, load, delete"
    )
    state_parser.add_argument(
        "identifier",
        nargs="?",
        default=None,
        help="Optional name or number"
    )
    state_parser.add_argument(
        "-a", "--all",
        action="store_true",
        help="Apply action to all snapshots (for example: delete all)"
    )
    
    user_parser = _add_subcommand(
        subparsers,
        "user", 
        help="Manage Git user identity",
        epilog=(
            "Examples:\n"
            "  gitgo user login                  Authenticate with Git provider\n"
            "  gitgo user logout                 Remove authentication credentials"
        )
    )
    user_parser.add_argument("action", nargs="?", choices=["login", "logout"], default=None, help="login or logout")

    config_parser = _add_subcommand(
        subparsers,
        "config",
        help="Manage GitGo default settings",
        epilog=(
            "Examples:\n"
            "  gitgo config set default-branch master\n"
            "  gitgo config set default-message 'WIP'\n"
            "  gitgo config get default-branch"
        )
    )
    config_parser.add_argument("action", choices=["set", "get"], help="Action to perform")
    config_parser.add_argument("key", choices=["default-branch", "default-message", "jump-sync"], help="The setting to change")
    config_parser.add_argument("value", nargs="?", help="The new value (required for 'set')")

    undo_parser = _add_subcommand(
        subparsers,
        "undo",
        help="Safely undo mistakes",
        epilog=(
            "Examples:\n"
            "  gitgo undo commit       Undo your last commit (your files stay safe)\n"
            "  gitgo undo add          Undo 'git add' (files are no longer ready to commit)\n"
            "  gitgo undo changes      DANGER: Throw away all new changes permanently\n"
            "  gitgo undo link         Remove the remote and undo the first commit\n"
            "  gitgo undo push         DANGER: Undo the last push with a force-push\n"
            "  gitgo undo pull         Revert the branch to how it was before the last pull"
        )
    )
    undo_parser.add_argument("--permanent", action="store_true", help="With 'changes': discard without saving a backup first")
    undo_parser.add_argument("--local-only", action="store_true", help="With 'commit': undo a pushed commit locally without touching the remote")
    undo_parser.add_argument(
        "action",
        choices=["commit", "add", "changes", "link", "push", "pull"],
        help="What to undo: 'commit', 'add', 'changes' (destructive), 'link', 'push' (destructive), or 'pull'"
    )

    pull_parser = _add_subcommand(
        subparsers,
        "pull", 
        help="Safely pull the latest code without losing your changes",
        epilog=(
            "Examples:\n"
            "  gitgo pull                Safely pull updates for your current branch\n"
            "  gitgo pull main           Safely pull updates from the 'main' branch\n"
        )
    )
    pull_parser.add_argument("branch", nargs="?", default=None, help="The branch to pull from (default is your current branch)")

    resolve_parser = _add_subcommand(
        subparsers,
        "resolve",
        help="Finish a merge conflict after you have fixed the files",
        description="Run this after you fix the conflicting lines in your files. GitGo will stage the fixed files and complete the merge automatically.",
        epilog=(
            "Examples:\n"
            "  gitgo resolve                     Finish a merge conflict after fixing your files\n"
            "  gitgo resolve --abort             Cancel and go back to how things were before the conflict"
        )
    )
    resolve_parser.add_argument("--abort", action="store_true", help="Abort the current merge/rebase and revert to the pre-pull state")

    init_parser = _add_subcommand(
        subparsers,
        "init",
        help="Scaffold a new project structure",
        epilog=(
            "Examples:\n"
            "  gitgo init my-app python          Scaffold a Python project locally\n"
            "  gitgo init my-app --template owner/repo  Download a template locally\n"
        )
    )
    init_parser.add_argument(
        "name",
        metavar="NAME",
        help="Project name or path to scaffold"
    )
    init_parser.add_argument(
        "lang",
        nargs="?",
        default=None,
        metavar="LANG",
        help="Language to scaffold (e.g. python, node, rust, go)."
    )
    init_parser.add_argument(
        "--template",
        default=None,
        metavar="OWNER/REPO",
        help="GitHub template repo to clone instead of a language scaffold."
    )

    repo_parser = _add_subcommand(
        subparsers,
        "repo",
        help="Create a remote GitHub repository",
        epilog=(
            "Examples:\n"
            "  gitgo repo                         Use current directory name as repo name\n"
            "  gitgo repo my-app                  Create repo 'my-app' on GitHub\n"
            "  gitgo repo my-app --private        Create a private repo\n"
        )
    )
    repo_parser.add_argument(
        "name",
        default=None,
        nargs="?",
        metavar="NAME",
        help="Repository name. Defaults to current directory name."
    )
    repo_parser.add_argument(
        "-p", "--private",
        default=False,
        action="store_true",
        help="Create a private repository."
    )
    repo_parser.add_argument(
        "-d", "--description",
        default="",
        metavar="TEXT",
        help="Short repository description shown on GitHub."
    )

    new_parser = _add_subcommand(
        subparsers,
        "new",
        help="Scaffold, create remote repo, and push in one command",
        epilog=(
            "Examples:\n"
            "  gitgo new my-app python            Scaffold a Python project and push it\n"
            "  gitgo new my-app --private         Private repo, no language scaffold\n"
            "  gitgo new my-app rust --private    Private Rust project\n"
        )
    )
    new_parser.add_argument("--allow-sensitive", action="store_true", help="Commit files that look like secrets (.env, *.pem, private keys) without asking")
    new_parser.add_argument(
        "name",
        metavar="NAME",
        help="Project name. Used for both the local folder and the GitHub repo."
    )
    new_parser.add_argument(
        "lang",
        nargs="?",
        default=None,
        metavar="LANG",
        help="Language to scaffold (e.g. python, node, rust, go)."
    )
    new_parser.add_argument(
        "--template",
        default=None,
        metavar="OWNER/REPO",
        help="GitHub template repo to clone instead of a language scaffold."
    )
    new_parser.add_argument(
        "-p", "--private",
        default=False,
        action="store_true",
        help="Create a private repository."
    )
    new_parser.add_argument(
        "-d", "--description",
        default="",
        metavar="TEXT",
        help="Short repository description shown on GitHub."
    )

    log_parser = _add_subcommand(
        subparsers,
        "log",
        help="Show commit history",
        epilog=(
            "Examples:\n"
            "  gitgo log                         Show last 5 commits for current branch\n"
            "  gitgo log -n 10                   Show last 10 commits\n"
            "  gitgo log -b main                 Show commits for the 'main' branch\n"
            "  gitgo log -b feature -n 3         Show last 3 commits for 'feature' branch\n"
            "  gitgo log --author alice          Only commits by authors matching 'alice'\n"
            "  gitgo log --since \"2 weeks ago\"    Only commits from the last two weeks\n"
            "  gitgo log --grep fix              Only commits whose message mentions 'fix'\n"
            "  gitgo log --graph -n 15           Show branches and merges as a graph"
        )
    )
    log_parser.add_argument(
        "-n", "--number",
        dest="number",
        type=int,
        default=5,
        metavar="NUMBER",
        help="Number of commits to show."
    )
    log_parser.add_argument(
        "-b", "--branch",
        default=None,
        metavar="BRANCH",
        help="Branch to show commits for."
    )
    log_parser.add_argument("--author", default=None, metavar="NAME", help="Only show commits by authors matching NAME.")
    log_parser.add_argument("--since", default=None, metavar="WHEN", help="Only show commits after WHEN (e.g. '2 weeks ago', '2026-01-01').")
    log_parser.add_argument("--graph", action="store_true", help="Draw the branch and merge structure beside the commits.")
    log_parser.add_argument("--grep", default=None, metavar="TEXT", help="Only show commits whose message matches TEXT.")

    sync_parser = _add_subcommand(
        subparsers,
        "sync",
        help="Pull the latest changes, commit your work, and push, all at once",
        epilog=(
            "Examples:\n"
            "  gitgo sync                        Sync with the default commit message\n"
            "  gitgo sync 'Fix navbar'           Sync and commit with a custom message\n"
        )
    )
    sync_parser.add_argument("--allow-sensitive", action="store_true", help="Commit files that look like secrets (.env, *.pem, private keys) without asking")
    sync_parser.add_argument("message", nargs="?", default=None, help="Commit message for your local changes")

    tag_parser = _add_subcommand(subparsers, "tag", help="List tags or create a local tag at HEAD")
    source = tag_parser.add_mutually_exclusive_group()
    source.add_argument("name", nargs="?", help="Tag name (omit to list tags)")
    source.add_argument("--from-manifest", nargs="?", const="", metavar="PATH",
                        help="Read a version from package.json or pyproject.toml")
    tag_parser.add_argument("-m", "--message", help="Create an annotated tag with this message")

    args = parser.parse_args()

    set_verbosity(
        quiet=args.quiet,
        verbose=getattr(args, 'verbose', False),
        assume_yes=getattr(args, 'yes', False),
    )

    if getattr(args, 'version', False):
        current_v = get_version()
        print(f"GitGo {current_v}")
        print("Support GitGo: https://ko-fi.com/huerte")
        notice = cached_update_notice(current_v)
        if notice:
            print(notice)
        return

    if args.ready:
        print(f"GitGo {get_version()}")
        return

    if not args.command:
        from pygitgo.utils.banner import show_banner
        show_banner()
        return

    ensure_first_run_setup()
    check_for_updates_background(get_version())

    COMMAND_TARGETS = {
        "push": ("pygitgo.commands.push", "push_operation"),
        "link": ("pygitgo.commands.link", "link_operation"),
        "jump": ("pygitgo.commands.jump", "jump_operation"),
        "state": ("pygitgo.commands.state", "state_operation"),
        "user": ("pygitgo.commands.user", "user_operation"),
        "resolve": ("pygitgo.commands.resolve", "resolve_operation"),
        "config": ("pygitgo.commands.config", "config_operation"),
        "undo": ("pygitgo.commands.undo", "undo_operation"),
        "pull": ("pygitgo.commands.pull", "pull_operation"),
        "repo": ("pygitgo.commands.repo", "repo_operation"),
        "new": ("pygitgo.commands.new", "new_operation"),
        "init": ("pygitgo.commands.init", "init_operation"),
        "log": ("pygitgo.commands.log", "log_operation"),
        "sync": ("pygitgo.commands.sync", "sync_operation"),
        "tag": ("pygitgo.commands.tag", "tag_operation"),
    }

    try:
        target = COMMAND_TARGETS.get(args.command)
        if target:
            mod_name, attr_name = target
            handler = getattr(import_module(mod_name), attr_name)
            if args.command == "init":
                handler(args, standalone=True)
            else:
                handler(args)
            notice = cached_update_notice(get_version())
            if notice:
                write()
                write(notice)
    except DeclinedError as e:
        error(f"{e}")
        sys.exit(3)
    except GitGoError as e:
        error(f"{e}")
        sys.exit(1)
    except KeyboardInterrupt:
        write()
        warning("Operation canceled.")
        sys.exit(130)
    except Exception as e:
        error(f"Unexpected error ({type(e).__name__}): {e}")
        info("If this keeps happening, report it: https://github.com/Huerte/GitGo/issues")
        sys.exit(1)

if __name__ == "__main__":
    main()
