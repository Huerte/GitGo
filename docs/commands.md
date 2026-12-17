# GitGo command reference

Every command, flag, and setting. New to GitGo? The [feature tour](features.md) is shorter and has screenshots.

[Back to the README](../README.md)

**Commands:** [new](#gitgo-new) · [init](#gitgo-init) · [repo](#gitgo-repo) · [clone](#gitgo-clone) · [link](#gitgo-link) · [status](#gitgo-status) · [push](#gitgo-push) · [pull](#gitgo-pull) · [sync](#gitgo-sync) · [jump](#gitgo-jump) · [state](#gitgo-state) · [resolve](#gitgo-resolve) · [undo](#gitgo-undo) · [history](#gitgo-history) · [log](#gitgo-log) · [tag](#gitgo-tag) · [ignore](#gitgo-ignore) · [doctor](#gitgo-doctor) · [completion](#gitgo-completion) · [user](#gitgo-user) · [config](#gitgo-config)

**More:** [Previewing and learning](#previewing-and-learning) · [Global flags](#global-flags) · [How it works](#how-it-works)

### `gitgo new`

One-shot quickstart. Scaffolds a local project, creates the GitHub remote repo, and pushes, all in one command.

```bash
gitgo new <name> [lang]
gitgo new my-app python            # scaffold Python project and push
gitgo new my-app rust --private    # private Rust project
gitgo new my-app                   # no scaffold, just create repo and push
```

| Flag | Description |
|------|-------------|
| `lang` | Language to scaffold. Options: `python`, `node`, `rust`, `go`, `cs`, and more |
| `--template OWNER/REPO` | Use a GitHub template repo instead of a language scaffold |
| `-p`, `--private` | Create a private repository |
| `-d`, `--description TEXT` | Short description shown on GitHub |

If the push fails after the GitHub repo was created, GitGo offers to delete that repo. If you press Ctrl+C, it tries to delete it for you.

### `gitgo init`

Scaffolds a project folder locally. Creates a README, `.gitignore` (fetched from GitHub's official templates), and language-specific starter files.

```bash
gitgo init my-app python                                       # generates pyproject.toml and .python-version
gitgo init my-app node                                         # generates package.json and index.js
gitgo init my-app cs                                           # generates .csproj and Program.cs
gitgo init my-app --template owner/repo                        # slug format
gitgo init my-app --template https://github.com/owner/repo    # full URL accepted too
```

Languages with starter files: `python` (`py`), `node` (`js`, `ts`), `rust` (`rs`), `go` (`golang`), `csharp` (`cs`, `.net`), `dart`, and `flutter`. Any other language with a `.gitignore` template on GitHub gets a README and that `.gitignore`.

The target folder must not exist yet, or must be empty.

### `gitgo repo`

Creates a remote GitHub repository without touching your local files.

```bash
gitgo repo [name]                  # use current directory name if no name given
gitgo repo my-app --private
gitgo repo my-app -d "My project description"
```

| Flag | Description |
|------|-------------|
| `-p`, `--private` | Create a private repository |
| `-d`, `--description TEXT` | Short description shown on GitHub |

On first run, GitGo opens GitHub's PAT page and prompts you to paste a token with `repo` scope. The token is saved in your system's credential store (via Git's credential helper) or, if none is configured, in a file only you can read. It is no longer written to `~/.gitconfig`; tokens saved there by older versions are moved automatically. If the token expires, GitGo detects the 401 and re-prompts automatically.

### `gitgo push`

Stage, commit, and push in one command.

```bash
gitgo push [branch] [message]
gitgo push -n [branch] [message]   # create new branch first
gitgo push -s [branch] [message]   # interactively select files to stage
```

> [!TIP]
> Use `gitgo push -h` to see all available flags and examples.

| Flag | Description |
|------|-------------|
| `-n`, `--new` | Create a new branch before pushing |
| `-s`, `--select` | Interactively select which files to include in the push |
| `--allow-sensitive` | Commit files that look like secrets (`.env`, `*.pem`, private keys) without asking. Also accepted by `sync`, `link`, and `new` |

**How arguments work:**
- Two arguments: first is the branch, second is the commit message.
- One argument: if it matches an existing branch, it is used as the branch; otherwise it is used as the commit message and the current branch is used. If it looks like a typo of an existing branch, GitGo asks "Did you mean ...?" first.
- If you name a different branch that already exists, GitGo asks to switch to it first and brings your changes along.
- Before committing, GitGo stops if a file looks like a secret (`.env`, `*.pem`, private keys). `.env.example` is fine.
- No arguments: GitGo always pushes to whatever branch you're currently on, it doesn't read `default-branch` for this. Only the commit message falls back to your configured default. Both are shown before anything happens, for example:
  ```
  No branch given. Using current branch: 'feature/login'
  No commit message given. Using: 'chore: new changes applied'
  ```
  You can change the default commit message with `gitgo config set default-message`.

If there are no new changes but unpushed commits exist, GitGo detects this and pushes without creating an empty commit.

Everything in the repository is staged, even if you run it from a subfolder. The push goes to the remote your branch tracks, and `branch.<name>.pushRemote` and `remote.pushDefault` are respected.

### `gitgo pull`

Pulls updates from the remote your branch tracks. Stashes any uncommitted work first, checks if the remote branch exists, runs a rebase pull, then pops the stash.

```bash
gitgo pull             # Pull updates for the current branch
gitgo pull <branch>    # Pull updates from a specific branch
```

### `gitgo tag`

List tags or tag the current commit locally. Existing tags are never replaced.

```bash
gitgo tag
gitgo tag v1.2.3
gitgo tag --from-manifest
gitgo tag --from-manifest packages/app/package.json -m "Release the app"
```

With no path, `--from-manifest` looks in the current directory for exactly one
of `package.json` and `pyproject.toml`. Specify a path if both exist. The version
comes from `version` in JSON or `project.version` or `tool.poetry.version` in TOML.
`--from-manifest` always tags as `v<version>`: a missing `v` prefix is added,
and an existing one is kept. Supply `-m` or `--message` for an annotated tag.

### `gitgo ignore`

Adds files, folders, or patterns to the `.gitignore` at the root of the repository. If Git already tracks a matching file, GitGo offers to stop tracking it. The file stays on your disk.

```sh
gitgo ignore .env
gitgo ignore "*.log" dist/
gitgo ignore -- -notes.txt   # put -- before a name that starts with a dash
```

Untracking is staged, not committed. Run `gitgo push` to commit it. Quote patterns that contain `*` so your shell does not expand them.

### `gitgo sync`

Pulls the latest changes with `--rebase` and `--autostash`, commits your work, then pushes everything in one step.

```bash
gitgo sync [message]
```

If the pull conflicts, including with your uncommitted changes, `sync` stops before committing or pushing anything.

### `gitgo link`

Connects a local project to a remote repository. What it does depends on the folder:

- **Not a Git repository yet:** initializes Git on your `default-branch`, commits everything, and pushes. If the remote already has that branch, its history is merged in first.
- **Already a Git repository:** only adds the remote. Nothing is committed or pushed; run `gitgo push` when you are ready.

If you pass an HTTPS URL and your SSH key works, GitGo offers to switch it to SSH.

```bash
gitgo link <repo_url> [commit_message]
```

### `gitgo resolve`

Finishes a paused rebase, merge, cherry-pick, or revert, and conflicts left by a stash pop. Fix the conflict markers in your editor first: GitGo checks that they are gone, stages the files that were in conflict, and continues. If nothing is in conflict, it says so and exits with code `0`.

```bash
gitgo resolve
gitgo resolve --abort   # cancel and go back to how things were
```

### `gitgo jump`

Switches to another branch while saving your current work automatically. Stashes your changes, moves to the target branch, then restores your work. Add `--sync` to also pull the latest main into the target branch (or run `gitgo config set jump-sync true` to always do this). If restoring causes a conflict, GitGo offers to cancel the switch and put everything back.

`--sync` rebases a branch whose commits are only on your machine, and merges main into a branch you have already pushed, so published commits are never rewritten. If the sync conflicts while you have uncommitted changes, it is undone and you land on the branch unsynced.

```bash
gitgo jump <branch>
gitgo jump <branch> --sync   # also bring the latest main into <branch>
```

If the branch does not exist, GitGo asks whether to create it.

Run `gitgo jump` with no branch name to pick from a list, most recently used first. Branches that are already open in another worktree are left out.

### `gitgo undo`

Undo recent actions with subcommands named for what they undo.

```bash
gitgo undo commit    # Undo the last commit without losing files
gitgo undo commit --local-only   # ...even if it was already pushed (the remote is not touched)
gitgo undo add       # Unstage files
gitgo undo changes   # Discard all uncommitted edits. A backup is saved first (restore with 'gitgo state load')
gitgo undo changes --permanent   # DANGER (destructive): discard with no backup
gitgo undo link      # Remove the remote and undo the initial commit
gitgo undo push      # DANGER (destructive): remove the last pushed commit with a force-push
gitgo undo pull      # Revert the branch to its state before the last pull
```

When GitGo refuses:

- `undo commit` will not undo a merge commit, or a commit that is already pushed (unless you add `--local-only`).
- `undo push` will not run if you have commits that were never pushed, or if the remote has commits you don't have.
- `undo link` will not run on a repository with more than one commit. If the first commit was already pushed, it removes the remote and keeps the commit.

### `gitgo history`

Lists what recent GitGo commands did in this repository, and what a bare `gitgo undo` would do right now.

```bash
gitgo history
gitgo history -n 30
gitgo undo          # undo the last GitGo action
```

`gitgo undo` with no action can reverse a push of one commit, a commit whose push failed, a pull, a jump, and a link. It asks first, and it refuses if the repository has changed since the action or if the last action is something else, such as a sync. The history is stored inside `.git` and is never pushed.

### `gitgo state`

Save and restore snapshots of your work-in-progress. Built on top of `git stash` with named saves and numbered access.

```bash
gitgo state list              # show all saved snapshots
gitgo state save [name]       # save current work (default name: Auto-Save)
gitgo state load [id]         # restore a snapshot by its number
gitgo state delete [id]       # delete a snapshot by its number
gitgo state delete -a         # delete all saved snapshots
```

Leave out the number with `load` or `delete` and GitGo shows the list and asks. Loading a snapshot does not remove it, so you can load it again.

### `gitgo status`

Shows the current branch, how far it is ahead of or behind its upstream, changed files, and the GitGo command to run next. It reads local state only and does not fetch, so ahead and behind counts are as of the last fetch.

```bash
gitgo status
```

### `gitgo doctor`

Checks your Git version (2.22 or newer), your name and email, your commit signing key, and the current repository: paused merges, unresolved conflicts, a detached HEAD, a leftover lock file, a missing remote, committed files that look like secrets, tokens saved in a remote URL, and whether the remote is reachable. Each problem comes with the command that fixes it. It changes nothing.

```bash
gitgo doctor
gitgo doctor --offline   # skip the connection test
```

The exit code is 1 if it finds a problem, and 0 if there are only warnings or nothing at all.

### `gitgo clone`

Downloads a repository. For GitHub, `owner/repo` is enough: it clones over SSH if your key works and over HTTPS if not. A full URL is used as typed.

```bash
gitgo clone Huerte/GitGo
gitgo clone Huerte/GitGo my-folder
gitgo clone https://gitlab.com/group/project.git
```

If you cancel with Ctrl+C, the unfinished folder is removed. A folder that existed before the clone is never deleted.

### `gitgo completion`

Tab completion for commands, flags, and your branch names: `gitgo ju<Tab>` becomes `gitgo jump`, and `gitgo jump fea<Tab>` becomes `gitgo jump feature/login`. Add one line to your shell's startup file and open a new terminal.

PowerShell (run `notepad $PROFILE` to open the file):

```powershell
gitgo completion powershell | Out-String | Invoke-Expression
```

Bash, in `~/.bashrc`:

```bash
eval "$(gitgo completion bash)"
```

Zsh, in `~/.zshrc`:

```bash
eval "$(gitgo completion zsh)"
```

If PowerShell says running scripts is disabled, allow your own profile to load with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### `gitgo log`

Show commit history with a color-coded output.

```bash
gitgo log                  # show last 5 commits for current branch
gitgo log -n 10            # show last 10 commits
gitgo log -b main          # show commits for the main branch
gitgo log --author alice   # only commits by authors matching 'alice'
gitgo log --since "2 weeks ago"   # only recent commits
gitgo log --grep fix       # only commits whose message mentions 'fix'
gitgo log --graph -n 15    # draw branches and merges; unpushed commits are marked
```

`-n` is short for `--number`, and `-b` for `--branch`.

### `gitgo user`

```bash
gitgo user              # show current Git identity
gitgo user login        # generate SSH key and configure Git identity
gitgo user logout       # remove GitGo's SSH key
```

`login` does not replace keys you already have. If GitHub already accepts one of them, GitGo asks before adding its own.

`logout` asks first, keeps a backup of GitGo's key, and asks separately before clearing your global Git name and email. It does not remove the key from your GitHub account; do that at [github.com/settings/keys](https://github.com/settings/keys).

### `gitgo config`

Manage your GitGo defaults.

```bash
gitgo config set <key> <value>
gitgo config get <key>
```

| Key | Description | Default |
|-----|-------------|---------|
| `default-branch` | The branch `link` uses, and the fallback name of your main branch | `main` |
| `default-message` | The commit message used for push | `chore: new changes applied` |
| `jump-sync` | Set to `true` to pull the latest main into the target branch on every `jump` | `false` |

### Previewing and learning

`--dry-run` shows the files and Git commands that `push`, `pull`, `sync`, or `jump` would use, without changing anything or contacting the remote. Other commands reject the flag.

```bash
gitgo push "fix login" --dry-run
```

`--show-git` works with any command. It runs the command normally and prints each Git command that changes something, as it runs.

```bash
gitgo push "fix login" --show-git
```

### Global Flags

```bash
gitgo --help       # show all commands
gitgo <cmd> -h     # help for one command
gitgo -v           # version
gitgo -r           # check that GitGo is installed and runs
gitgo -y <cmd>     # --yes: answer yes to non-destructive prompts
gitgo -q <cmd>     # --quiet: hide all non-error output
gitgo --verbose <cmd>   # show debug output
```

`-y` never confirms destructive prompts; those need an interactive terminal.

Running `gitgo` with no command shows the welcome screen.

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Finished |
| `1` | Failed |
| `2` | Invalid command or flag |
| `3` | You declined, or a confirmation was needed and could not be asked |
| `130` | Canceled with Ctrl+C |

### Environment variables

| Variable | Effect |
|----------|--------|
| `GITGO_NO_CREDENTIAL_HELPER=1` | Store the GitHub token in GitGo's private file instead of using Git's credential helper |
| `GITGO_GITHUB_CLIENT_ID` | OAuth App client ID to use for browser login in `gitgo user login` |
| `NO_COLOR` | Turn off colored output |

---

## How It Works

- **SSH Auto-Setup & Signing:** `gitgo user login` generates a dedicated `ed25519` SSH key and gets it onto GitHub twice (for authentication and signing). With browser login you approve a short code on GitHub and GitGo registers both entries for you; otherwise it copies the key to your clipboard and walks you through adding it. GitGo only routes `github.com` to its key through a marked block in `~/.ssh/config`. GitGo then injects temporary `-c` flags into every commit to automatically sign them with this key, without touching your global git config. If your key is missing, GitGo gracefully disables signing locally so your commits still go through.
- **HTTPS to SSH:** If SSH works and a remote uses HTTPS, `gitgo link` and `gitgo user login` offer to switch it. `gitgo push` never changes your remote URL.
- **Auto-Update Checker:** When run in a terminal, a background thread checks PyPI for newer versions. Results are cached locally for 7 days to prevent unnecessary network requests.
- **Termux Compatibility:** Detects Termux via environment variables, adjusts binary locations (`$PREFIX/bin`), uses `termux-open` for browser actions, and patches the `detected dubious ownership` Git error.
- **State Management:** `gitgo state` wraps `git stash` with named saves, indexed listing, and confirmation prompts.
