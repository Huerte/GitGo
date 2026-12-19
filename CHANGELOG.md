# Changelog

All notable changes to GitGo are documented here.

Versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added

- `gitgo cleanup` deletes local and `origin` branches that are already merged into the main branch, after listing them and asking you to confirm. `--local-only` and `--remote-only` limit it to one side.
- A download site at https://huerte.github.io/GitGo/, built from the latest release by `scripts/build_site.py` and published by the new Website workflow. It picks the right download for your system and lists every file with its size and SHA-256.
- The site shows PyPI downloads (from pypistats.org), GitHub release downloads and stars, and lists `pipx install pygitgo` and `pip install pygitgo` next to the other ways to install. The numbers refresh every day.
- A new section in the troubleshooting guide for people who downloaded `gitgo.exe` and need to add it to their Path.

### Fixed
- The background update check no longer runs without a terminal, and GitGo waits briefly for it to finish on exit, fixing an intermittent segfault on macOS.
- `gitgo user login` no longer says "Logged in. Your SSH key is registered on GitHub." after you decline to add GitGo's key.
- `gitgo config set default-branch` is no longer ignored when Git's `init.defaultBranch` is set. GitGo's setting is checked first, then Git's, then `main`.

---

## [1.12.0] - 2026-12-16

### Added
- `gitgo tag` lists local tags and creates lightweight or annotated tags at HEAD. Use `--from-manifest` to read the version from `package.json` or `pyproject.toml`.
- Added global `-y`/`--yes` to confirm non-destructive prompts in scripts and IDE tasks; destructive prompts still require an interactive terminal.
- Added `--local-only` to `gitgo undo commit` to allow undoing an already-pushed commit locally when intended.
- Added `.gitattributes` for consistent line endings across Windows and Unix checkouts.
- `gitgo completion` adds Tab completion for commands, flags, and branch names in PowerShell, Bash, and Zsh.
- `gitgo clone` downloads a repository from a URL or a GitHub `owner/repo`, and removes the unfinished folder if canceled.
- `gitgo jump` with no branch name opens a list of branches to pick from.
- `gitgo doctor` checks the Git setup and the current repository for common problems and prints how to fix each one.
- Added `--dry-run` for `push`, `pull`, `sync`, and `jump`, and `--show-git` to print the Git commands a command runs.
- `gitgo history` lists recent GitGo actions in the repository, and `gitgo undo` with no action reverses the last one when that is safe (push, pull, jump, link).
- `gitgo status` shows the branch, ahead/behind counts, changed files, any paused merge or rebase, and the command to run next.
- `gitgo ignore <pattern>...` adds entries to `.gitignore` and offers to untrack files that already match, keeping them on disk.
- `gitgo resolve` finishes a paused merge, cherry-pick, or revert, and conflicts left by a stash pop, in addition to a rebase. `gitgo resolve --abort` cancels a paused merge, cherry-pick, or revert.

### Changed
- Commands that are declined or need confirmation without a terminal now exit with code `3`; `gitgo resolve` exits `0` when no conflict is in progress.
- `gitgo push` no longer rewrites HTTPS remote URLs to SSH or runs an SSH check on every push; SSH switching now happens behind a prompt in `gitgo link` and `gitgo user login`.
- Lazy-loaded command modules and `urllib.request`, and removed synchronous network update checks from `--version` and `--ready`.
- `gitgo push`, `pull`, `sync`, `undo push`, and `jump --sync` use the remote the branch tracks instead of always using `origin`. Push also honors `branch.<name>.pushRemote` and `remote.pushDefault`.
- Success messages are shorter: a small box in the terminal and one plain line when output is piped, replacing the all-caps banners.
- Release workflow now runs the test matrix and smoke-tests the built wheel and Windows executable before publishing.

### Fixed
- `gitgo undo commit` now refuses merge commits and commits already on the upstream unless `--local-only` is given.
- `gitgo undo add` now works on an unborn branch with no commits yet.
- Pressing Ctrl+C during `gitgo jump`, `pull`, or `sync` no longer aborts a rebase that was already paused before the command started.
- GitGo runs Git with English messages, so error detection works when the system language is not English.
- Selective staging and conflict resolution treat file names such as `app/[id].tsx` literally.
- The secret-file check no longer blocks a commit that removes a file such as `.env` from the repository.
- `gitgo push <branch> <message>` with a branch that does not exist now stops before committing. Previously it committed to the current branch and then failed to push.
- GitGo now uses the SSH command set in `core.sshCommand` or `GIT_SSH`. Previously it overrode both with plain `ssh`, so a custom key that worked with `git push` was ignored by `gitgo push`.
- `gitgo jump` now restores your uncommitted changes if the switch fails, for example when the branch is open in another worktree. Previously they were left in a stash without a message.
- `gitgo jump --sync` merges main into a branch that was already pushed instead of rebasing it. Previously it rewrote the pushed commits and the next push was rejected. `pull` and `sync` keep that merge when they pull.
- `gitgo jump --sync` with uncommitted changes now undoes a conflicting sync. Previously it could return to the original branch while leaving a rebase half-finished.
- A remote whose default branch cannot be determined no longer makes GitGo look for a branch named `(unknown)`.
- `gitgo sync` stops when your uncommitted changes conflict with the pulled commits. Previously it committed and pushed the conflict markers.
- `gitgo push` and `gitgo sync` refuse to commit while files have unresolved conflicts.
- `gitgo pull` and `gitgo jump --sync` no longer report success when they stop on a conflict.
- `gitgo push --select` no longer reports a push when nothing was committed, and `gitgo new` no longer reports a push for an empty folder.
- `gitgo new` no longer crashes with `FileNotFoundError` right after creating the project folder.
- Repositories in a folder with non-ASCII characters, such as `C:\Users\José`, work again. GitGo read Git's paths in the wrong encoding, so `push` crashed when ignoring a secret file and history was saved to a stray folder next to the repository.
- Spinner output no longer raises `UnicodeEncodeError` when output is piped on Windows.
- `gitgo jump` now checks that you are inside a Git repository before running branch lookups.
- `gitgo push` with no upstream and local commits now pushes those commits instead of telling you to run `gitgo push` again.
- `gitgo push` and `gitgo sync` stop before committing when the repository has no remote, and `gitgo sync` stops before committing when the remote cannot be reached.
- `gitgo undo commit --local-only` warns that the commit is still on the remote and the next push will be rejected.
- A locked repository (`index.lock`) is explained in plain words instead of showing Git's raw error.
- `gitgo undo link` now asks for confirmation and refuses repositories with more than one commit. It undoes a single unpushed initial commit; if that commit was already pushed, it removes the remote and keeps the commit.
- `gitgo push`, `gitgo sync`, `gitgo link`, and `gitgo new` now stage the whole repository (`git add -A`), unstage excluded secret files from the repository root, and write `.gitignore` entries at the repository root when run from a subfolder.
- `gitgo resolve`, `gitgo resolve --abort`, `gitgo undo pull`, and `gitgo jump` now locate Git state files through `git rev-parse` instead of `.git/...` relative to the current directory, fixing subfolder and worktree runs.
- Interactive prompts now check for an attached terminal and handle closed standard input as a clean error instead of raising `EOFError`.
- Commit messages keep leading and trailing quotes and apostrophes instead of stripping them.

## [1.11.0] - 2026-10-19

### Added
- `gitgo push`, `gitgo sync`, `gitgo link` and `gitgo new` now stop before committing files that look like secrets, such as `.env`, `*.pem` and private keys. You can ignore them, commit them anyway, or abort. Use `--allow-sensitive` to skip the check.
- GitGo now tells you how many files are about to be committed and lists the first few names.
- `gitgo push` now asks "Did you mean ...?" when the branch name you typed looks like a typo of an existing branch, instead of using it as the commit message.
- `gitgo jump --sync` and `gitgo config set jump-sync true` pull the latest main into the target branch when you want that.
- `gitgo undo changes --permanent` discards changes without saving a backup.
- `gitgo log` now takes `--author`, `--since`, `--grep` and `--graph`. It shows branch and tag labels next to each commit, marks commits that are not pushed yet, and says when nothing matches your filters.
- `gitgo user login` copies your new SSH public key to the clipboard when your system has a clipboard tool.
- When `gitgo new` cannot delete the repository it just created because the saved token lacks the `delete_repo` scope, it now asks for a one-time token with that scope. That token is used once and never saved.
- `gitgo user login` can now log in through the browser using GitHub's OAuth device flow. It shows a short code, you approve it on GitHub, and GitGo registers the key as both an authentication and a signing key. Nothing is pasted by hand, and the temporary token is never saved. It is used automatically when a GitHub OAuth App client ID is configured through the build or `GITGO_GITHUB_CLIENT_ID`, and falls back to the manual steps otherwise or if you cancel.

### Changed
- GitGo now keeps its own SSH key at `~/.ssh/gitgo_ed25519` instead of `~/.ssh/id_ed25519`, and points only `github.com` at it through a marked block in `~/.ssh/config`. If an older GitGo created `id_ed25519`, it is copied (not moved) on first use, so your original stays untouched and GitHub needs no re-registration.
- `gitgo user login` no longer asks you to replace an existing `id_ed25519`. If GitHub already accepts one of your keys, it offers to add GitGo's key next to it, and you can say no.
- `gitgo user logout` removes only GitGo's key and its `~/.ssh/config` block. Your other keys are not touched.
- `gitgo user logout` now asks for confirmation, moves its SSH key to a timestamped backup instead of deleting it, and asks separately before clearing your global Git identity.
- `gitgo undo pull` now uses a record GitGo saves at pull time instead of Git's shared `ORIG_HEAD`, and uses `git reset --keep` so it can never overwrite uncommitted work.
- `gitgo resolve` now stages only the files that were in conflict.
- `gitgo undo changes` now lists what will be discarded and saves a backup first. Restore it with `gitgo state load`.
- `gitgo undo push` now shows the commit it will remove. It refuses if you have commits that were never pushed, or if the remote has newer commits than your local branch.
- `gitgo jump` no longer pulls main into the target branch unless you ask for it with `--sync` or the `jump-sync` setting. It also finds the main branch from local data instead of making a network call.
- `gitgo repo` now warns when it is about to create a public repository.
- Errors and warnings now print to stderr, so piped output stays clean.
- The "update available" notice now shows at most once a day after any command, and gives the upgrade command that matches how GitGo was installed.

### Security
- The GitHub token is no longer stored in plaintext in `~/.gitconfig`. It goes to your system credential store through Git's credential helper, or to a file only your user can read. A token saved by an older version is moved automatically on first use.
- GitGo adds GitHub's published SSH host keys to `known_hosts` instead of trusting whatever answers the first connection. Entries are matched by exact host name, including hashed entries, so a similarly named host no longer counts as GitHub. The host key error message now says what to compare against before removing an old entry.
- The one-time `delete_repo` token is used once and never stored, so the saved token keeps the narrower `repo` scope.
- The OAuth device-flow token is used only for the login and SSH key registration process and is never saved to disk.

### Fixed
- Saving or reading the GitHub token can no longer freeze GitGo. Credential-helper calls ignore `GIT_ASKPASS` (which VS Code and some terminals set), time out after a few seconds, and on a timeout GitGo switches to its private token file for the rest of that run. Set `GITGO_NO_CREDENTIAL_HELPER=1` to skip the helper entirely.
- `gitgo resolve` no longer commits files that still contain conflict markers (`<<<<<<<` / `>>>>>>>`). It lists them and stops.
- `gitgo undo pull` no longer resets to an unrelated `ORIG_HEAD` (for example after `gitgo undo commit`) and discards your work. It refuses if the branch changed or moved since the last pull.
- `gitgo push -s` file picker: the first file no longer loses its first character, and filenames containing spaces work.
- Output no longer crashes with `UnicodeEncodeError` on terminals or pipes using legacy encodings such as cp1252; box and check characters fall back to ASCII.
- The Ctrl+C cleanup in `gitgo push` no longer misdetects staged files.
- `gitgo init --lang` no longer fails when GitHub's API rate limit is reached. It now saves the language list for a week and falls back to a built-in list when GitHub is unreachable.

---

## [1.10.4] - 2026-09-24

### Added
- `gitgo pull` now checks if the remote branch exists before pulling, failing gracefully if you haven't pushed it yet.

### Changed
- Commit signing is now optional. If your SSH key is missing, GitGo disables signing locally so you can still commit your code.
- GitHub tokens are now hidden as you type them when creating remote repositories.

### Fixed
- Fixed messy error traces when pressing `Ctrl+C` (KeyboardInterrupt) during `gitgo pull`, `gitgo sync`, and `gitgo resolve`. They now clean up properly.
- Fixed `gitgo init` not returning to your original directory if initialization fails.
- Fixed `gitgo state delete --all` flags and terminal prompts for managing saved states.

---

## [1.10.3] - 2026-08-07

### Fixed
- Fixed a bug where hitting Ctrl+C during any command with a loading spinner (like `gitgo pull`, `gitgo jump`, or `gitgo link`) would cause the spinner to keep running and leave broken text on the terminal. The spinner is now stopped cleanly on interrupt, including manual spinners in SSH checks, template downloads, and repo creation.
- Fixed `gitgo init --template` and `gitgo link` failing with cryptic errors when using non-GitHub URLs (like GitLab or self-hosted servers). The SSH checks and template downloads now correctly detect and handle the remote host.

---

## [1.10.2] - 2026-08-07

### Added
- Added robust Unicode print fallback for `show_banner` to prevent crashes on legacy Windows terminals.
- Added `is_agent_loaded(key_path)` to check if an SSH key is currently held by the SSH agent.
- Added `get_remote_host(url)` to extract the hostname from any SSH or HTTPS remote URL.

### Fixed
- Fixed target directory lock issues on Windows inside `gitgo init` on scaffolding failures by returning to the original directory before cleanup.
- Safely handle non-git repository executions in `gitgo` banner by displaying human-readable status instead of throwing exception tracebacks.
- Added git repository validation across commands (`push`, `pull`, `state`, `undo`, `resolve`) to output friendly error messages when executed outside a git repository.
- Fixed misleading success banners from appearing when `pull` or `sync` operations did not actually fetch any new commits.
- Fixed `gitgo push` silently failing with authentication errors on private Gitea and GitLab servers. HTTPS remotes on non-GitHub hosts are no longer converted to SSH, letting the user's existing HTTPS credentials work.
- Fixed commit signing configuration checking in `sanitize_signing_config` to verify the SSH key file exists on disk, disabling commit signing gracefully if it is missing to prevent failures.
- Fixed `gitgo push` with no arguments only showing one of the two default values. Both the default branch and the default commit message are now shown before anything happens.
- Fixed `gitgo state` letter aliases (`-l`, `-s`, `-o`, `-d`) causing confusion for new users. The aliases are removed. Use the full action words: `list`, `save`, `load`, `delete`.

### Changed
- Expanded and cleaned test suite coverage (now at 93% total coverage) across commands and utility modules with clean, uncommented test cases.
- Unified banner box borders to be consistently green across all CLI outputs.
- Rewrote all CLI help text for `push`, `sync`, `link`, `jump`, `resolve`, `undo`, and `state` in plain English that is clear to users who are new to Git or non-native English speakers.
- `ensure_known_host` is now host-aware and works for any server. The existing `ensure_github_known_host` alias is kept for backward compatibility.
- `convert_https_to_ssh` now matches any hostname, not just `github.com`.
- Updated `README.md`: documented the both-defaults behavior for `gitgo push`, removed state aliases from docs, updated descriptions for `sync`, `link`, `jump`, `resolve`, and `undo`.

---

## [1.10.1] - 2026-07-17

### Added
- **Installers:** Created a new robust Windows installation script (`install.ps1`) and improved the existing Linux/macOS script (`install.sh`) with dependency checks and better cross-platform support.
- **Community:** Added `CODE_OF_CONDUCT.md` and `SECURITY.md` for community guidelines and security policy.
- **CI/CD:** Integrated Codecov in GitHub Actions workflow and Pytest config to track test coverage. Added the Codecov badge to `README.md`.

### Changed
- **Documentation:** Updated the bug report issue template and troubleshooting documentation to direct security-related issues to `SECURITY.md`.

---

## [1.10.0] - 2026-07-16

### Added
- **Sync:** Added `gitgo sync [message]` command to seamlessly synchronize with the remote. It automatically pulls latest changes with rebase/autostash, commits any staged files, and pushes to the remote in one go.
- **Color Detection:** Added capability detection (`_supports_color()`) to check for Windows VT support, `NO_COLOR`, and `dumb` terminals, preventing raw ANSI escape codes on incompatible terminals.
- **Log:** Added `gitgo log` command to view commit history with a color-coded and structured output.
- **CLI Docs:** Improved help documentation (`-h`) across all commands (like `resolve`, `push`, `undo`, `jump`, `link`, `user`) by adding examples and consistent formatting.

### Changed
- **CLI Architecture:** Refactored subparser creation in `main.py` using a new `_add_subcommand` factory to reduce boilerplate and centralize help formatting.
- **UI:** Redesigned the success/command banner to use modern box-drawing borders and centered text alignment.
- **Quiet Mode Safety:** Added `required=True` to critical I/O functions across all commands to ensure important prompts remain visible even when `--quiet` mode is active.
- **Safety:** Changed `gitgo undo push` to use `--force-with-lease` to prevent accidentally overwriting remote changes.
- **UX:** Updated the confirm prompt to accept "yes" as a valid input.
- **Consistency:** Refactored `resolve.py` and `config.py` to use `run_command` instead of raw subprocess calls for better reliability and testing.
- **CI:** Expanded GitHub Actions to test on Ubuntu, Windows, and macOS across Python 3.8, 3.10, and 3.12.
- **Dependencies:** Downgraded `yaspin` requirement to `>=2.0` to restore compatibility with Python 3.8.

### Fixed
- Fixed a bug where the `commit.gpgsign` config wasn't completely cleared when invalid during account setup.
- Fixed the help command documentation in README.

---

## [1.9.0] - 2026-07-14

### Added
- **Resolve Conflict:** Added a new command `gitgo resolve`. If you get a merge conflict, this command helps you finish it easily. It stages your fixed files and finishes the sync so you don't get stuck in the Vim editor. You can also run `gitgo resolve --abort` to cancel the conflict and go back to normal.
- **Undo Pull:** Added `gitgo undo pull` to undo a pull. It puts your branch back to how it looked before you pulled. It does the same thing as `gitgo resolve --abort`.
- **Docs**: Added a step-by-step guide for first time contributors in `docs/first-contribution.md`.
- **Docs**: Added a troubleshooting guide for common git errors in `docs/troubleshooting.md`.
- **Templates**: Added GitHub issue templates for bug reports and questions.

### Changed
- **Jump command update:** Changed how `gitgo jump` works. It now auto-saves your changes automatically without asking. It also pulls better and warns you if git is locked or stuck.
- **Better Error Messages:** Checked all commands and fixed 11 bad error messages. Now, if push or link fails, it tells you exactly why (like internet problem, or wrong password) instead of giving a generic error.
- **Default-message:** Changed the default commit message from "New Project Update" to "chore: new changes applied".

---

## [1.8.3] - 2026-06-18

### Fixed
- Fixed the connection check spinner displaying the success message while it was still loading in login flow.
- Fixed the CLI freezing and terminal output corruption on remote operations by disabling Git interactive prompts (`GIT_TERMINAL_PROMPT=0`) and SSH passphrase prompts (`BatchMode=yes`) in the command executor. The existing `stdin=DEVNULL` only blocked stdin; Git bypassed it by writing directly to the terminal device.
- Fixed `gitgo link` failing on new SSH connections by adding a GitHub known host check.
- Fixed `gitgo link <https-url>` failing to push when the remote had existing content. HTTPS-to-SSH conversion now happens at the start of `link_core`, before `ls-remote` runs, so the remote branch check succeeds and the required `--allow-unrelated-histories` pull is performed correctly.
- Fixed `gitgo link` crashing with a confusing push error on a completely empty local folder linked to an empty remote. The executor now checks for local commits with `git rev-parse HEAD` before attempting a push, and prints an actionable message if there is nothing to push.
- Fixed the command executor silently overwriting a user-defined `GIT_SSH_COMMAND` environment variable. It now appends `-o BatchMode=yes` to the existing value instead of replacing it, preserving custom identity files and proxy commands.

---

## [1.8.2] - 2026-06-17

### Added
- **Nested Folder Guard:** Added a directory validation check to `gitgo new` that aborts the operation if you are already inside a folder with the same name, preventing accidental nested projects.
- **SSH Key Guard:** Added an overwrite confirmation prompt during `gitgo user login` if an existing SSH key is detected.
- **Orphan Repo Recovery:** `gitgo new` can delete the GitHub repo it just created if linking fails, so you're not left with a remote you didn't mean to keep.

### Changed
- **UI Architecture:** Centralized all terminal output logic into `pygitgo.utils.cli_io`. Removed old print wrappers from `colors.py`, which now strictly handles ANSI constants.
- **Prompts:** Replaced raw `input()` calls across the codebase with a unified `cli_io.confirm()` helper for consistent yes/no gating.
- **Copywriting:** Updated prompt text to be friendlier for beginners (e.g., "unsaved changes" is now "unsaved edits", and error messages use calmer punctuation). Fixed typo "Commiting" to "Committing".
- **Success States:** Added prominent `banner()` printouts for successful completion of major workflows like `pull`, `jump`, `undo`, `init`, and `repo`.
- **Undo Refactor:** Re-architected `undo.py` to return success flags so it prints exactly one success banner at the very end, preventing duplicate output spam.
- **Error Handling:** Shifted manual `error()` print statements to raised `GitGoError` exceptions in `config.py` and `link.py` for better error propagation.
- **Authentication Retry:** Added an automatic 3-retry limit for invalid tokens in `gitgo repo` before hard-failing.
- **`gitgo init`:** Standalone init now points to `gitgo repo` and `gitgo link` instead of suggesting `gitgo new` again.

### Fixed
- Fixed `gitgo new` showing a success banner when linking failed. Failures now exit with an error and skip the banner.
- Fixed `confirm_remote_link` failing silently on existing repos. Connection errors now raise `GitGoError`.
- Fixed `gitgo push` auto-switching branches without asking. It now confirms before calling `jump`.
- Fixed visual freezes by adding loading spinners to the network check in `gitgo pull` and local reset actions in `gitgo undo` commands.
- Fixed the login flow UX by making the background `ssh-agent` check silent during key generation, preventing disjointed warning messages.
- Fixed the fallback manual browser URL in the login flow printing unconditionally even when the browser opens successfully.
- Fixed spinner states getting stuck on loading text across `push`, `link`, `init`, `user`, `repo`, `undo`, `pull`, and `stash` operations by adding default success messages.

---

## [1.8.1] - 2026-06-16

### Changed
- **Performance:** Cached the SSH handshake response so it doesn't run twice during login.
- **UX:** Added a loading spinner to the GitHub connection check so the terminal doesn't freeze silently.
- **Performance:** Removed a redundant network check that ran the first time you used any command.
- **UX Refactoring:** Merged success and error messages with loading spinners across all commands. Success text now prints inline via `ok_text`, and failure text via `err_text`/`fail_text`, eliminating trailing blank lines and duplicate output.
- **Documentation:** Added `docs/login-guide.md`, a step-by-step login guide covering the full `gitgo user login` flow.

### Fixed
- Fixed the 4-10 second silent delay during `gitgo user login`.

---

## [1.8.0] - 2026-06-12

### Added
- **Remote Repo Creation:** Added `gitgo repo` to create a remote GitHub repository without leaving the terminal.
- **Quickstart Command:** Added `gitgo new <name> [lang]` as a one-shot command that scaffolds a local project, creates the GitHub repo, and pushes it all in sequence.

### Changed
- **Internal Utils:** Centralized browser opening logic and updated the auth manager to support repo creation tokens.
- `gitgo new` token prompt now opens the classic PAT page by default, making it easier to create non-expiring tokens.
- **Python Scaffolding:** `gitgo init <name> python` now generates a modern `pyproject.toml` and `.python-version` file instead of `requirements.txt`.
- **Template URLs:** `gitgo init --template` now supports full GitHub URLs (e.g., `https://github.com/owner/repo` or `.git` extensions) in addition to the short `owner/repo` format.
- Cleaned up old commented-out code in `manager.py`.

### Fixed
- Fixed `gitgo new` skipping the initial commit and push due to a double `git init` bug. It now properly deploys the scaffolded files.
- Fixed `gitgo new` opening the browser on every call. It now saves the token to git config (`gitgo.github-token`) after the first paste.
- Fixed `gitgo new` crashing when an old token expires. It now clears the dead token and re-prompts automatically.

---
 
## [1.7.1] - 2026-06-03

### Added
- **Expanded Undo:** Added `gitgo undo link` to cleanly remove an initialized remote and undo the initial commit, and `gitgo undo push` to force-revert the last remote push.
- **Dynamic Branch Initialization:** `gitgo link` and core init routines now dynamically resolve the default branch name. It respects your global `init.defaultBranch` setting, falls back to the `gitgo.default-branch` config, and defaults to `main` if neither is found.

### Fixed
- Fixed misleading post-action hints in `gitgo link` and `gitgo push` that incorrectly suggested `undo commit` instead of a full link/push revert.
- Fixed `gitgo pull` autostash recovery hint hardcoding the stash index to 1.

---

## [1.7.0] - 2026-06-02

### Added
- **Auto SSH Commit Signing:** GitGo now uses the SSH key generated during `gitgo user login` to automatically sign all commits using temporary `-c` flags, giving you the Verified badge on GitHub without modifying global git configs.
- **Safe Interruptions:** Hitting `Ctrl+C` (KeyboardInterrupt) mid-command now triggers smart, command-specific cleanup routines. It aborts in-progress rebases, unstages partial commits, and tells you exactly what state your files are in.

### Changed
- Removed redundant confirmation prompts during branch switches and deployments, replacing them with automatic actions and post-action undo hints for a smoother UX.
- Removed the `allow_fail` flag from `run_command` and switched to a robust `try/except` exception-based architecture to prevent silent failures.
- Refactored CLI messaging to use a consistent tone, removing robotic phrases and filler words.
- Standardized terminal output spacing and colors across all commands.
- Updated success banners to a concise, military-style format for major operations.
- Improved error messages to provide actionable next steps instead of generic advice.
- Refactored codebase to standardize internal API returns, remove redundant checks, and optimize stash operations.
- Split `git_operations.py` into `git_core.py`, `git_branch.py`, and `git_remote.py` for cleaner separation of concerns.
- Moved `config_operation` out of `utils/config.py` into `commands/config.py`.
- Moved `user_management` and `display_current_user` out of `main.py` into `commands/user.py`.
- Renamed `stash_operation.py` to `stash.py`, `platform_utils.py` to `platform.py`, and `setup.py` to `bootstrap.py`.
- Renamed all command handler entry points to a consistent `*_operation` naming pattern (`state_operation`, `undo_operation`, `user_operation`).
- Moved `validate_repo_url` out of `commands/link.py` into `utils/validators.py`.
- Removed dead code: `get_status_content()`, `create_main_branch()`, unused `from json import load` import, and 11 installer-only functions from `platform.py`.

### Fixed
- Fixed GitGo hanging indefinitely during login if an SSH passphrase prompt was triggered invisibly.
- Fixed the browser failing to open in some environments by always printing the GitHub URL as a fallback.
- Improved login failure messaging to suggest concrete fixes (like checking the SSH agent).
- Fixed `gitgo state` not parsing short-form aliases (`-l`, `-s`, `-o`, `-d`) correctly.
- Fixed chronological ordering in `gitgo state list` (now displays old to new, numbered 1, 2, 3) and accurately maps IDs to Git's internal stash index.
- Fixed `gitgo state` crashing when parsing stashes that output dates instead of indices.
- Fixed `gitgo state load` attempting to run even when no states exist.
- Fixed `gitgo state` silently accepting conflicting inputs (like `gitgo state list -s`).
- Fixed `-a / --all` flag applying to all state actions; it is now strictly locked to `delete`.
- Fixed `gitgo link` running `git add .` on existing repositories, which staged unwanted files.
- Fixed `gitgo push --select` ignoring your selection and committing everything anyway.
- Fixed `gitgo user login` crashing when an invalid email was provided or if `ssh-keygen` failed.
- Fixed `gitgo user logout` wiping git config even if SSH key deletion failed.
- Fixed `gitgo jump` running a slow network pull when creating a brand new local branch.

---

## [1.6.2] - 2026-05-29

### Fixed
- Fixed `gitgo push` stopping after a branch jump. It now completes the commit and push automatically.

---

## [1.6.1] - 2026-04-23

### Fixed
- Fixed update checker thread not terminating cleanly on Windows when `gitgo -r` is called.
- Fixed cached version file being written to the wrong path on Termux.
- Fixed incorrect version comparison when PyPI returns a pre-release tag.

---

## [1.6.0] - 2026-04-20

### Added
- **Auto-Update Checker:** Queries PyPI for newer versions using a background thread on startup. GitGo caches these results locally for 7 days.
- Update notification displays a one-line prompt: `GitGo vX.X.X is available! Run: pip install --upgrade pygitgo`.

---

## [1.5.0] - 2026-04-18

### Added
- **`gitgo push -s` / `--select`:** Adds a file picker before you commit. You select the files you want to push. GitGo offers to save files you leave unstaged to a state.

---

## [1.4.0] - 2026-03-29

### Added
- **`gitgo pull`:** Safe pull with automatic stash-before-pull and rebase strategy. Stashes uncommitted work, pulls cleanly with `--rebase`, then re-applies your changes. No accidental merge commits.

---

## [1.3.0] - 2026-03-29

### Added
- **`gitgo undo`:** Three undo targets:
  - `gitgo undo commit` : Soft-resets the last commit. Files stay untouched.
  - `gitgo undo add` : Unstages all staged files (`git reset HEAD`).
  - `gitgo undo changes` : Permanently wipes all uncommitted edits and untracked files. Prompts for confirmation before executing.

---

## [1.2.0] - 2026-03-23

### Added
- **`gitgo config`:** Persist default branch name and default commit message locally so you never have to type them on every command.
  - `gitgo config set default-branch develop`
  - `gitgo config set default-message "WIP: updates"`
  - `gitgo config get default-branch`

---

## [1.1.1] - 2026-03-23

### Fixed
- Fixed pull failing because the wrong branch name was being read from the remote.
- Fixed crash when running commands while in a detached HEAD state.

---

## [1.1.0] - 2026-03-23

### Added
- **`gitgo jump`:** Safe branch switching with the Try-and-Revert engine. Auto-stashes uncommitted work, checks out the target branch, pulls from main, and re-applies the stash. On merge conflict, offers a full revert back to the original state.
- **`gitgo state`:** Human-readable interface over `git stash`. States are named and indexed so you never have to remember cryptic stash refs.
  - `save`, `load`, `list`, `delete` subcommands.
  - Short aliases: `-s`, `-o`, `-l`, `-d`.

---

## [1.0.2] - 2026-03-21

### Fixed
- Fixed silent crash when Git is not installed. GitGo now checks on startup and shows a clear error message.
- Fixed commands exiting without explanation on failure. Errors are now handled and reported to the user.
- Fixed incorrect OS detection on macOS.
- Fixed `gitgo state load` printing raw internal data instead of the saved state name.
- Fixed `gitgo link` accepting malformed URLs. HTTPS and SSH formats are now validated before executing.

---

## [1.0.1] - 2026-03-21

### Changed
- Updated README with revised installation guide, usage examples, and command reference. No functional changes.

---

## [1.0.0] - 2026-03-21

### Added
- **`gitgo push`:** Stage all, commit, and push in one command. Detects unpushed commits and skips an empty commit if nothing new is staged.
- **`gitgo link`:** Initialize a Git repo in the current directory, set the remote, commit everything, and push. Handles already-initialized repos and pulls unrelated histories.
- **`gitgo user login`:** Generates an `ed25519` SSH key, adds it to `ssh-agent`, prints the public key, and opens `github.com/settings/ssh/new` automatically.
- **`gitgo user logout`:** Removes SSH keys and clears Git identity config.
- **`gitgo user`:** Shows current Git name and email.
- **HTTPS to SSH Conversion:** If your remote is HTTPS and SSH is configured, GitGo silently converts the remote URL before pushing.
- **Termux Support:** Detects Termux via environment variables, adjusts binary paths to `$PREFIX/bin`, uses `termux-open` for browser actions, and handles the `detected dubious ownership` Git error natively.
- **URL Validation:** `gitgo link` validates the repository URL format (HTTPS and SSH) before proceeding.
- **Exception Hierarchy:** `GitGoError`, `GitCommandError` for structured error handling across the codebase.
