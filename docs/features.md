# GitGo feature tour

The short version of what GitGo does, one screenshot at a time. For every flag and option, see the [command reference](commands.md).

[Back to the README](../README.md)

## See where you are

Your branch, what changed, and the command to run next.

```bash
gitgo status
```

![gitgo status showing one modified file, one untracked file, and a suggestion to run gitgo push](../assets/screenshots/status.png)

## Commit and push

Stages, commits, and pushes in one go. Add `-s` to pick which files to include.

```bash
gitgo push "fix: pass user to login"
```

![gitgo push staging, committing and pushing two files](../assets/screenshots/push.png)

## Keep secrets out

If a `.env`, a `*.pem`, or a private key is about to be committed, GitGo stops and asks first.

![gitgo push stopping because of a .env file, with options to ignore, commit anyway, or abort](../assets/screenshots/secret-guard.png)

## Switch branches

Pick a branch from a list, or name it. Uncommitted work is stashed and restored for you.

```bash
gitgo jump
gitgo jump feat/search
```

![gitgo jump showing a menu of three branches with their last commit](../assets/screenshots/jump.png)

## Save work for later

Like `git stash`, but your saves have names.

```bash
gitgo state save "halfway through navbar"
gitgo state list
gitgo state load 1
```

![gitgo state list showing two named saves](../assets/screenshots/state.png)

## Fix a merge conflict

When a pull conflicts, GitGo tells you the steps. Fix the files and run `gitgo resolve`, or back out with `gitgo resolve --abort`.

![gitgo pull hitting a merge conflict and listing the steps to fix or cancel it](../assets/screenshots/conflict.png)

## Undo a mistake

`gitgo history` tells you what `gitgo undo` would do. Anything dangerous asks before it runs.

```bash
gitgo history
gitgo undo
```

![gitgo history followed by gitgo undo asking for confirmation before a force-push](../assets/screenshots/history.png)

## Read the history

Branches, merges, and which commits you haven't pushed yet.

```bash
gitgo log --graph
```

![gitgo log --graph showing a merged feature branch with unpushed commits marked](../assets/screenshots/log-graph.png)

## Find problems

Checks your Git setup and the repository, and prints the fix for each problem. It changes nothing.

```bash
gitgo doctor
```

![gitgo doctor reporting a leftover lock file and a committed .env file](../assets/screenshots/doctor.png)

## Preview first

See the files and the exact Git commands before anything happens. Works with `push`, `pull`, `sync`, and `jump`. To see the Git commands while a command really runs, use `--show-git`.

```bash
gitgo push "fix: pass user to login" --dry-run
```

![gitgo push --dry-run listing two files and the three git commands it would run](../assets/screenshots/dry-run.png)
