# GitGo commands

Everything GitGo can do, explained one command at a time, with pictures.

**You don't need to read this whole page.** Find what you want to do in the table, click it, and read only that part.

[Back to the README](../README.md)

## What do you want to do?

| I want to... | Command |
|---|---|
| **Start** | |
| Log in to GitHub | [`gitgo user login`](#gitgo-user) |
| Download a project from GitHub | [`gitgo clone`](#gitgo-clone) |
| Start a new project and put it on GitHub | [`gitgo new`](#gitgo-new) |
| Start a new project, only on my computer | [`gitgo init`](#gitgo-init) |
| Make an empty project on GitHub | [`gitgo repo`](#gitgo-repo) |
| Connect a folder I already have to GitHub | [`gitgo link`](#gitgo-link) |
| **Every day** | |
| See what I changed | [`gitgo status`](#gitgo-status) |
| Send my work to GitHub | [`gitgo push`](#gitgo-push) |
| Get the newest work from GitHub | [`gitgo pull`](#gitgo-pull) |
| Get the newest work *and* send mine | [`gitgo sync`](#gitgo-sync) |
| Work on something else for a bit | [`gitgo jump`](#gitgo-jump) |
| Put unfinished work aside | [`gitgo state`](#gitgo-state) |
| **When something goes wrong** | |
| Take back what I just did | [`gitgo undo`](#gitgo-undo) |
| See what I did recently | [`gitgo history`](#gitgo-history) |
| Fix a conflict | [`gitgo resolve`](#gitgo-resolve) |
| Find out what's broken | [`gitgo doctor`](#gitgo-doctor) |
| **Extras** | |
| See the list of saved versions | [`gitgo log`](#gitgo-log) |
| Give a version a name, like `v1.0.0` | [`gitgo tag`](#gitgo-tag) |
| Keep a file off GitHub | [`gitgo ignore`](#gitgo-ignore) |
| Delete branches that are already merged | [`gitgo cleanup`](#gitgo-cleanup) |
| Change GitGo's settings | [`gitgo config`](#gitgo-config) |
| Finish commands with the Tab key | [`gitgo completion`](#gitgo-completion) |
| See what a command will do before it does it | [`--dry-run`](#previewing-and-learning) |

## Read this first (1 minute)

Four words come up again and again. That's all the vocabulary you need:

| Word | What it means |
|---|---|
| **repository** (or **repo**) | A project folder that Git is keeping track of |
| **commit** | A save point. A snapshot of your project that you can come back to |
| **push** / **pull** | Push = send your work to GitHub. Pull = get work from GitHub |
| **branch** | A separate copy of your project where you can try things. The normal one is called `main` |

And three rules for typing commands:

1. **Open your terminal inside your project folder first.** Most commands work on the folder you're in. To go into a folder, type `cd` and the folder's name, like `cd my-app`.
2. **Words in `<angle brackets>` are for you to replace.** If you see `gitgo jump <branch>`, you type something like `gitgo jump dark-mode`. Don't type the brackets.
3. **Put quotes around anything with spaces**, like `gitgo push "fixed the menu"`.

Lost? Type `gitgo` by itself. It shows you where you are and whether everything is saved:

<img src="../assets/screenshots/commands/welcome.png" alt="Running gitgo with no command shows your name, branch, and whether everything is saved" width="750">

---

# Start

### `gitgo user`

**Use this to** connect your computer to your GitHub account. You do it once.

1. Type `gitgo user login` and press `Enter`.
2. GitGo shows you a code. Press `Enter`, and GitHub opens in your browser.
3. Paste the code there and click **Authorize**.
4. Go back to the terminal. When it says **Logged in.**, you're done.

<img src="../assets/guides/login/browser-2-your-code.png" alt="gitgo user login showing a one-time code to paste on GitHub" width="750">

Want every click explained? Follow the [Login Guide](login-guide.md).

| Type this | What it does |
|---|---|
| `gitgo user login` | Logs you in |
| `gitgo user` | Shows the name and email your work is saved under |
| `gitgo user logout` | Logs you out. It asks first, keeps a backup of GitGo's key, and asks separately about clearing your name and email |

Logging out doesn't remove the key from your GitHub account. You do that at [github.com/settings/keys](https://github.com/settings/keys).

---

### `gitgo clone`

**Use this to** download a project from GitHub onto your computer.

1. Go to the folder where you keep your projects.
2. Type `gitgo clone`, then who owns the project, a `/`, and the project's name:

   ```bash
   gitgo clone octocat/my-app
   ```

3. Wait for **Cloned into**. Then go into the new folder with `cd my-app`.

<img src="../assets/screenshots/commands/clone.png" alt="gitgo clone downloading a project and saying Cloned into my-app" width="750">

Other ways to type it:

| Type this | What it does |
|---|---|
| `gitgo clone octocat/my-app my-folder` | Downloads it into a folder called `my-folder` |
| `gitgo clone https://gitlab.com/group/project.git` | Downloads from any full link, not only GitHub |

If you press `Ctrl` + `C` halfway, GitGo removes the half-downloaded folder. It never deletes a folder that was already there.

---

### `gitgo new`

**Use this to** start a brand new project *and* put it on GitHub, in one go.

```bash
gitgo new my-app python
```

That one line:

1. Makes a folder called `my-app`
2. Puts some starter files in it for Python
3. Creates `my-app` on your GitHub account
4. Sends the files there

The first time, GitHub needs to give GitGo permission to create projects. GitGo opens the right page and asks you to paste a **token** (a long password made for apps). See [`gitgo repo`](#gitgo-repo) for how that works.

| Add this | What it does |
|---|---|
| `python`, `node`, `rust`, `go`, `cs`... | Adds starter files for that language. Leave it out for no starter files |
| `--private` or `-p` | Only you can see the project on GitHub |
| `-d "My recipe app"` | Adds a short description on GitHub |
| `--template owner/repo` | Starts from a GitHub template instead of a language |

If sending the files fails after the GitHub project was made, GitGo offers to delete that empty project. If you press `Ctrl` + `C`, it tries to delete it for you.

---

### `gitgo init`

**Use this to** start a new project on your computer only. Nothing goes to GitHub yet.

```bash
gitgo init my-app python
```

<img src="../assets/screenshots/commands/init.png" alt="gitgo init creating a Python project folder and listing the next steps" width="750">

You get a folder called `my-app` with a README, a `.gitignore` (the list of files that should never be uploaded), and starter files for your language.

| Language | Type |
|---|---|
| Python | `python` or `py` |
| JavaScript / TypeScript | `node`, `js`, or `ts` |
| Rust | `rust` or `rs` |
| Go | `go` or `golang` |
| C# | `csharp`, `cs`, or `.net` |
| Dart / Flutter | `dart` or `flutter` |
| Something else | Try its name. If GitHub has a `.gitignore` for it, you get a README and that file |

To start from a template instead: `gitgo init my-app --template owner/repo`

The folder must not exist yet, or must be empty.

---

### `gitgo repo`

**Use this to** create an empty project on your GitHub account. It doesn't touch the files on your computer.

```bash
gitgo repo my-app
```

**The first time, GitGo asks for a token.** A token is a long password that GitHub makes for apps. (This is separate from logging in. Logging in lets you *send* work. The token lets GitGo *create projects*.)

1. GitGo opens the right GitHub page in your browser.
2. Make a token there with the box named **repo** ticked.
3. Copy the token GitHub shows you.
4. Paste it into the terminal and press `Enter`.

GitGo remembers it, in your computer's password storage if it has one. If the token expires later, GitGo notices and asks for a new one.

| Add this | What it does |
|---|---|
| *(no name)* | Uses the name of the folder you're in |
| `--private` or `-p` | Only you can see it |
| `-d "My recipe app"` | Adds a short description |

---

### `gitgo link`

**Use this to** connect a folder that's already on your computer to a project on GitHub.

1. Make an empty project on GitHub and copy its link.
2. In your terminal, go into your folder.
3. Type `gitgo link` and paste the link:

   ```bash
   gitgo link https://github.com/octocat/my-site.git
   ```

4. If GitGo asks `Switch ... to SSH so pushes use your key?`, type `y` and press `Enter`.

<img src="../assets/screenshots/commands/link.png" alt="gitgo link saving the files in a folder and sending them to GitHub" width="750">

What happens depends on your folder:

- **Git has never been used in it:** GitGo saves everything and sends it to GitHub. If the GitHub project already has files, they are combined with yours first.
- **Git is already used in it:** GitGo only makes the connection. Nothing is sent until you run `gitgo push`.

Want your own message on that first save? Add it at the end: `gitgo link <link> "my first version"`

---

# Every day

### `gitgo status`

**Use this to** see what you changed. It's always safe to run. It changes nothing.

```bash
gitgo status
```

<img src="../assets/screenshots/status.png" alt="gitgo status showing one modified file, one new file, and a suggestion to run gitgo push" width="750">

It tells you which branch you're on, which files changed, and **what to type next**.

It doesn't ask GitHub anything, so "ahead" and "behind" are as of the last time you pulled or pushed.

---

### `gitgo push`

**Use this to** send your work to GitHub.

1. Save your files in your editor.
2. Type `gitgo push`, then a short note about what you did, in quotes:

   ```bash
   gitgo push "fixed the login page"
   ```

3. Wait for the green box. Your work is on GitHub.

<img src="../assets/screenshots/push.png" alt="gitgo push saving two files and sending them to GitHub" width="750">

GitGo sends **everything you changed in the project**, even if you're in a subfolder. If a file looks like it has passwords in it (like `.env`), GitGo stops and asks you first.

Other ways to type it:

| Type this | What it does |
|---|---|
| `gitgo push` | Sends to the branch you're on, with the default note `chore: new changes applied` |
| `gitgo push "fixed the menu"` | Sends to the branch you're on, with your note |
| `gitgo push dark-mode "new colors"` | Sends to the branch `dark-mode`, with your note. If you're not on it, GitGo asks to switch first and brings your changes along |
| `gitgo push -n dark-mode "new colors"` | Makes a new branch called `dark-mode`, then sends to it |
| `gitgo push -s "fixed the menu"` | Lets you pick which files to send |
| `gitgo push "fixed the menu" --allow-sensitive` | Sends files that look like secrets without asking. **Only if you're sure** |

Good to know:

- If you type one word and it's the name of a branch, GitGo treats it as the branch. Otherwise it's your note. If it looks like a misspelled branch, GitGo asks `Did you mean ...?`
- If you changed nothing but have commits that were never sent, GitGo just sends those.
- You can change the default note with [`gitgo config`](#gitgo-config).

---

### `gitgo pull`

**Use this to** get the newest work from GitHub, like when a teammate added something.

```bash
gitgo pull
```

<img src="../assets/screenshots/commands/pull.png" alt="gitgo pull downloading the latest updates into main" width="750">

You don't have to save your work first. GitGo puts your unfinished changes aside, downloads the new work, then puts your changes back.

To pull from another branch, name it: `gitgo pull main`

If it says there's a **conflict**, don't panic. Go to [`gitgo resolve`](#gitgo-resolve).

---

### `gitgo sync`

**Use this to** do both at once: get the newest work from GitHub, then send yours.

```bash
gitgo sync "added the contact page"
```

<img src="../assets/screenshots/commands/sync.png" alt="gitgo sync downloading new work, saving local changes, and sending them" width="750">

It does three things in order: **pull**, **commit**, **push**. If the pull runs into a conflict, it stops there and doesn't save or send anything.

---

### `gitgo jump`

**Use this to** move to another branch. Your unfinished work comes with you, so you don't lose anything.

```bash
gitgo jump dark-mode
```

If that branch doesn't exist yet, GitGo asks if you want to make it. Type `y`.

<img src="../assets/screenshots/commands/jump-new.png" alt="gitgo jump asking whether to create a branch called dark-mode, then switching to it" width="750">

**Don't remember the name?** Type `gitgo jump` by itself and pick from a list:

<img src="../assets/screenshots/jump.png" alt="gitgo jump showing a menu of three branches to pick from" width="750">

| Type this | What it does |
|---|---|
| `gitgo jump` | Shows your branches, most recently used first. Branches that are open in another worktree are left out |
| `gitgo jump main` | Goes back to `main` |
| `gitgo jump dark-mode --sync` | Goes to `dark-mode` and also brings in the newest work from `main` |

If your work can't be put back cleanly on the other branch, GitGo offers to cancel and return you to where you were.

<details>
<summary>How <code>--sync</code> combines the work</summary>

<br>

If the branch's commits are only on your computer, it rebases the branch onto main. If you've already pushed the branch, it merges main into it, so published commits are never rewritten. If the sync conflicts while you have uncommitted changes, the sync is undone and you land on the branch unsynced.

To sync on every jump, run `gitgo config set jump-sync true`.

</details>

---

### `gitgo state`

**Use this to** put unfinished work aside without sending it anywhere, and get it back later.

**1. Put it aside**, with a name you'll recognize:

```bash
gitgo state save "halfway through navbar"
```

<img src="../assets/screenshots/commands/state-save.png" alt="gitgo state save putting work aside under the name halfway through navbar" width="750">

Your files go back to how they were at your last commit. That's normal. Your work is safe.

**2. See what you put aside.** Each one has a number:

```bash
gitgo state list
```

<img src="../assets/screenshots/state.png" alt="gitgo state list showing two saved items with numbers" width="750">

**3. Get it back**, using its number:

```bash
gitgo state load 1
```

<img src="../assets/screenshots/commands/state-load.png" alt="gitgo state load 1 bringing the saved work back" width="750">

Getting it back doesn't delete the save. When you don't need it anymore:

| Type this | What it does |
|---|---|
| `gitgo state delete 1` | Deletes save number 1 |
| `gitgo state delete -a` | Deletes **all** your saves |

Forgot the number? Leave it out, and GitGo shows you the list and asks.

---

# When something goes wrong

### `gitgo undo`

**Use this to** take back a mistake.

The simplest way is to type it by itself. GitGo works out what you did last, tells you what it's going to do, and asks before doing it:

```bash
gitgo undo
```

Or say exactly what you want to take back:

| What happened | Type this | Are my files safe? |
|---|---|---|
| I made a commit too early, or with the wrong message | `gitgo undo commit` | Yes |
| I marked files to be committed by accident | `gitgo undo add` | Yes |
| I want to pull back out of a pull | `gitgo undo pull` | It puts your branch back to how it was before the pull |
| I linked the wrong GitHub project | `gitgo undo link` | Yes |
| I changed things and want them gone | `gitgo undo changes` | Your changes are removed, but **a backup is saved first**. Get it back with `gitgo state load` |
| I changed things and want them gone **forever** | `gitgo undo changes --permanent` | **No. This can't be undone** |
| I pushed something I shouldn't have | `gitgo undo push` | **Careful.** This removes your last commit from GitHub too |

For example, taking back a commit:

<img src="../assets/screenshots/commands/undo-commit.png" alt="gitgo undo commit saying the last commit was undone and the files are untouched" width="750">

> [!WARNING]
> If you pushed a **password or secret key**, undoing the push is not enough. Someone may have seen it already. Change that password first.

<details>
<summary>When GitGo says no</summary>

<br>

GitGo refuses when undoing could lose work:

- `undo commit` won't undo a merge commit, or a commit that's already pushed. For a pushed commit, `gitgo undo commit --local-only` undoes it on your computer and leaves GitHub alone.
- `undo push` won't run if you have commits that were never pushed, or if GitHub has commits you don't have.
- `undo link` won't run if the project has more than one commit. If the first commit was already pushed, it removes the connection and keeps the commit.

</details>

---

### `gitgo history`

**Use this to** see what you did with GitGo recently, and what `gitgo undo` would do if you ran it now.

```bash
gitgo history
```

<img src="../assets/screenshots/history.png" alt="gitgo history listing recent actions, followed by gitgo undo asking for confirmation" width="750">

To see more lines, add a number: `gitgo history -n 30`

This list stays on your computer. It's never sent to GitHub.

<details>
<summary>What a plain <code>gitgo undo</code> can take back</summary>

<br>

A push of one commit, a commit whose push failed, a pull, a jump, and a link. It asks first, and it refuses if the project has changed since then or if the last action was something else, such as a sync.

</details>

---

### `gitgo resolve`

A **conflict** means you and someone else changed the same line, and Git doesn't know whose version to keep. You choose, then GitGo finishes the job.

**1. Open the file GitGo names.** You'll see something like this:

```text
<<<<<<< HEAD
Welcome!
=======
Hello there!
>>>>>>> c83e07e (my title)
```

The top part is one version. The bottom part is the other. The `=======` line is just the divider.

**2. Make the text look the way you want it.** Keep one, keep both, or write something new. **Delete the three lines with `<<<<<<<`, `=======` and `>>>>>>>`.** For example, the whole thing above could become:

```text
Hello there, welcome!
```

**3. Save the file.**

**4. Tell GitGo you're done:**

```bash
gitgo resolve
```

<img src="../assets/screenshots/commands/resolve.png" alt="gitgo resolve saying the conflicts are resolved" width="750">

**Changed your mind, or it's too messy?** This cancels the whole thing and puts you back where you were:

```bash
gitgo resolve --abort
```

---

### `gitgo doctor`

**Use this when** something isn't working and you don't know why. It checks your setup and your project, and tells you what to type to fix each problem. It changes nothing.

```bash
gitgo doctor
```

When everything is fine:

<img src="../assets/screenshots/commands/doctor-ok.png" alt="gitgo doctor with every check saying ok" width="750">

When something is wrong, look for the lines marked `fail` or `warn`. The line under each one is the fix:

<img src="../assets/screenshots/doctor.png" alt="gitgo doctor reporting a leftover lock file and a committed .env file, with the fix for each" width="750">

No internet right now? `gitgo doctor --offline` skips the connection test.

<details>
<summary>Everything it checks</summary>

<br>

Your Git version (2.22 or newer), your name and email, your commit signing key, paused merges, unresolved conflicts, a detached HEAD, a leftover lock file, a missing remote, committed files that look like secrets, tokens saved in a remote URL, and whether the remote is reachable. The exit code is 1 if it finds a problem, and 0 if there are only warnings or nothing at all.

</details>

---

# Extras

### `gitgo log`

**Use this to** see the list of save points (commits) in your project. Newest is on top.

```bash
gitgo log
```

<img src="../assets/screenshots/commands/log.png" alt="gitgo log listing three commits, two marked as not pushed yet" width="750">

`[unpushed]` means it's only on your computer so far.

| Type this | What you see |
|---|---|
| `gitgo log -n 10` | The last 10, instead of the last 5 |
| `gitgo log -b main` | The ones on the branch `main` |
| `gitgo log --author alice` | Only the ones made by Alice |
| `gitgo log --since "2 weeks ago"` | Only the recent ones |
| `gitgo log --grep fix` | Only the ones with "fix" in the message |
| `gitgo log --graph -n 15` | A drawing of how the branches split and joined |

---

### `gitgo tag`

**Use this to** give the current save point a name, usually a version number.

```bash
gitgo tag v1.0.0
```

<img src="../assets/screenshots/commands/tag.png" alt="gitgo tag v1.0.0 saying the tag was created" width="750">

The tag is made on your computer. A name that's already taken is never replaced.

| Type this | What it does |
|---|---|
| `gitgo tag` | Lists your tags |
| `gitgo tag v1.0.0 -m "First release"` | Makes the tag with a message attached |
| `gitgo tag --from-manifest` | Reads the version number from your `package.json` or `pyproject.toml` |
| `gitgo tag --from-manifest packages/app/package.json` | Same, from a file you point at. Needed if you have both files |

<details>
<summary>Where <code>--from-manifest</code> looks for the version</summary>

<br>

`version` in `package.json`, or `project.version` or `tool.poetry.version` in `pyproject.toml`. The tag is always `v<version>`: a missing `v` is added, and an existing one is kept.

</details>

---

### `gitgo ignore`

**Use this to** keep a file off GitHub. Good for passwords, notes to yourself, and junk files.

```bash
gitgo ignore passwords.txt
```

You can name several at once. `*` means "anything", so `"*.log"` is every file ending in `.log`. Put quotes around it.

<img src="../assets/screenshots/commands/ignore.png" alt="gitgo ignore adding log files and passwords.txt to .gitignore" width="750">

| Type this | What it ignores |
|---|---|
| `gitgo ignore .env` | One file |
| `gitgo ignore dist/` | A whole folder |
| `gitgo ignore "*.log" dist/` | Every `.log` file, and a folder |
| `gitgo ignore -- -notes.txt` | A file whose name starts with a dash. Put `--` before it |

If the file is **already** on GitHub, GitGo offers to stop tracking it. It stays on your computer. Run `gitgo push` afterwards to make that happen on GitHub too. (Older copies stay in the project's history.)

---

### `gitgo cleanup`

**Use this to** tidy up old branches whose work is already in `main`, both on your computer and on GitHub.

```bash
gitgo cleanup
```

GitGo lists every merged branch first and only deletes them after you confirm. Deleting a branch on GitHub cannot be undone with GitGo.

| Type this | What it does |
|---|---|
| `gitgo cleanup` | Local and GitHub branches |
| `gitgo cleanup --local-only` | Only branches on your computer |
| `gitgo cleanup --remote-only` | Only branches on GitHub |

It never deletes `main`, `master`, `develop`, `dev`, `staging`, `production`, or the branch you are on. A new local branch that has no commits of its own and was never pushed is left alone. Branches merged by "squash" are not detected, because Git cannot tell they were merged.

---

### `gitgo config`

**Use this to** change what GitGo does when you don't tell it otherwise.

```bash
gitgo config set default-message "small update"
```

<img src="../assets/screenshots/commands/config.png" alt="gitgo config set saying the configuration was saved" width="750">

To see what a setting is now, use `get`: `gitgo config get default-message`

| Setting | What it changes | Starts as |
|---|---|---|
| `default-message` | The note on your commit when you run `gitgo push` without one | `chore: new changes applied` |
| `default-branch` | What your main branch is called | Git's own `init.defaultBranch` if you've set that, otherwise `main` |
| `jump-sync` | Set it to `true` and every `gitgo jump` also brings in the newest work from main | `false` |

---

### `gitgo completion`

**Use this to** let the `Tab` key finish your typing. Type `gitgo ju`, press `Tab`, and it becomes `gitgo jump`. It works for branch names too.

Pick your terminal, add the line to the file named, then close the terminal and open a new one.

**Windows (PowerShell).** Type `notepad $PROFILE` to open the file, then add:

```powershell
gitgo completion powershell | Out-String | Invoke-Expression
```

If PowerShell says running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

**Mac (Zsh).** Add this to the file `~/.zshrc`:

```bash
eval "$(gitgo completion zsh)"
```

**Linux (Bash).** Add this to the file `~/.bashrc`:

```bash
eval "$(gitgo completion bash)"
```

---

### Previewing and learning

**Scared to run something?** Add `--dry-run`. GitGo shows you what it *would* do, and does nothing at all. It works with `push`, `pull`, `sync`, and `jump`.

```bash
gitgo push "fix login" --dry-run
```

<img src="../assets/screenshots/dry-run.png" alt="gitgo push --dry-run listing the files and the Git commands it would run, without running them" width="750">

**Want to learn Git as you go?** Add `--show-git` to any command. It runs normally, and prints each Git command that changes something (the lines starting with `$`).

```bash
gitgo push "fix typo" --show-git
```

<img src="../assets/screenshots/commands/show-git.png" alt="gitgo push --show-git printing each Git command as it runs" width="750">

---

### Global Flags

These are small extras you can use with GitGo.

| Type this | What it does |
|---|---|
| `gitgo --help` | Lists all the commands |
| `gitgo push -h` | Explains one command (here, `push`) |
| `gitgo -v` | Shows which version of GitGo you have |
| `gitgo -r` | Checks that GitGo is installed and runs |
| `gitgo -y <command>` | Answers "yes" to the safe questions for you. Dangerous questions are still asked |
| `gitgo -q <command>` | Quiet. Only shows errors |
| `gitgo --verbose <command>` | Shows extra detail, useful when reporting a bug |

---

## For developers

You can skip this unless you're writing scripts around GitGo or are curious how it works.

<details>
<summary>Exit codes</summary>

<br>

| Code | Meaning |
|------|---------|
| `0` | Finished |
| `1` | Failed |
| `2` | Invalid command or flag |
| `3` | You declined, or a confirmation was needed and could not be asked |
| `130` | Canceled with Ctrl+C |

Destructive prompts always need an interactive terminal. `--yes` does not confirm them.

</details>

<details>
<summary>Environment variables</summary>

<br>

| Variable | Effect |
|----------|--------|
| `GITGO_NO_CREDENTIAL_HELPER=1` | Store the GitHub token in GitGo's private file instead of using Git's credential helper |
| `GITGO_GITHUB_CLIENT_ID` | OAuth App client ID to use for browser login in `gitgo user login` |
| `NO_COLOR` | Turn off colored output |

</details>

<details>
<summary>How it works</summary>

<br>

- **SSH and signing:** `gitgo user login` creates a dedicated `ed25519` key and registers it on GitHub twice (authentication and signing), through the OAuth device flow or by walking you through it. GitGo routes `github.com` to that key through a marked block in `~/.ssh/config`. Commits made with GitGo are signed with it using temporary `-c` flags. If the key is missing, GitGo disables signing locally so commits still go through.
- **Tokens:** The token for `gitgo repo` and `gitgo new` is saved through Git's credential helper or, if none is configured, in a file only you can read. Tokens that older versions saved in `~/.gitconfig` are moved automatically.
- **Remotes:** If SSH works and a remote uses HTTPS, `gitgo link` and `gitgo user login` offer to switch it. `gitgo push` never changes your remote URL. It pushes to the remote your branch tracks, and respects `branch.<name>.pushRemote` and `remote.pushDefault`.
- **Update checker:** When run in a terminal, a background thread checks PyPI for newer versions. Results are cached for 7 days.
- **Termux:** Detected through environment variables. GitGo adjusts binary locations (`$PREFIX/bin`), uses `termux-open` for browser actions, and patches the `detected dubious ownership` Git error.
- **State:** `gitgo state` wraps `git stash` with named saves and numbered access.

</details>
