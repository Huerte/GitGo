# GitGo feature tour

What GitGo can do for you, in about 3 minutes. Each part has one command to try and a picture of what you'll see.

New here? Go from top to bottom. Looking for every option? Use the [commands page](commands.md).

[Back to the README](../README.md)

### Jump to what you need

- [Log in](#log-in)
- [See where you are](#see-where-you-are)
- [Commit and push](#commit-and-push) (send your work to GitHub)
- [Keep secrets out](#keep-secrets-out) (don't upload your passwords)
- [Switch branches](#switch-branches) (work on something else)
- [Save work for later](#save-work-for-later)
- [Fix a merge conflict](#fix-a-merge-conflict)
- [Undo a mistake](#undo-a-mistake)
- [Read the history](#read-the-history)
- [Find problems](#find-problems)
- [Preview first](#preview-first)

---

## Log in

You do this once, so GitHub knows it's you.

1. Type this and press `Enter`:

   ```bash
   gitgo user login
   ```

2. GitGo shows you a code. Press `Enter`, paste the code on the GitHub page that opens, and click **Authorize**.
3. Come back to the terminal. When you see the green box, you're in.

![gitgo user login finishing with a green box that says Logged in](../assets/guides/login/browser-4-done.png)

Every click is explained in the [login guide](login-guide.md).

---

## See where you are

Not sure what you changed, or what to do next? Ask.

```bash
gitgo status
```

![gitgo status showing one modified file, one new file, and a suggestion to run gitgo push](../assets/screenshots/status.png)

It lists the files you changed and tells you what to type next. It changes nothing, so run it as often as you like.

---

## Commit and push

This is the one you'll use most. It saves your work and sends it to GitHub.

1. Save your files in your editor.
2. Type `gitgo push`, then a short note about what you did, in quotes:

   ```bash
   gitgo push "fix: pass user to login"
   ```

3. Wait for the green box. Your work is on GitHub.

![gitgo push saving two files and sending them to GitHub](../assets/screenshots/push.png)

Want to send only some of your files? Add `-s` and GitGo lets you pick.

---

## Keep secrets out

Uploading a password by accident is a very easy mistake. GitGo watches for it.

You don't have to do anything. If a file that looks like a secret is about to go up (like `.env` or a private key), `gitgo push` stops and asks you:

![gitgo push stopping because of a .env file, with options to ignore, commit anyway, or abort](../assets/screenshots/secret-guard.png)

Type one letter and press `Enter`:

| Type | What happens |
|---|---|
| `i` | Leave the file off GitHub and send the rest. **This is usually the one you want** |
| `c` | Send it anyway |
| `a` | Stop. Nothing is sent |

---

## Switch branches

A branch is a separate copy of your project where you can try something without breaking the main one.

**Know the name?** Type it. If it doesn't exist yet, GitGo offers to make it:

```bash
gitgo jump dark-mode
```

![gitgo jump asking whether to create a branch called dark-mode, then switching to it](../assets/screenshots/commands/jump-new.png)

**Don't know the name?** Leave it out and pick from a list:

```bash
gitgo jump
```

![gitgo jump showing a menu of three branches to pick from](../assets/screenshots/jump.png)

Unfinished changes come with you. You don't have to save anything first.

---

## Save work for later

You're halfway through something and need your project clean for a minute.

**1. Put your work aside**, with a name you'll recognize:

```bash
gitgo state save "halfway through navbar"
```

![gitgo state save putting work aside under the name halfway through navbar](../assets/screenshots/commands/state-save.png)

**2. Later, see what you put aside.** Each one has a number:

```bash
gitgo state list
```

![gitgo state list showing two saved items with numbers](../assets/screenshots/state.png)

**3. Get it back** with its number:

```bash
gitgo state load 1
```

![gitgo state load 1 bringing the saved work back](../assets/screenshots/commands/state-load.png)

---

## Fix a merge conflict

A conflict means you and someone else changed the same line. It looks scary, but it's four steps.

**1. GitGo tells you it happened**, and what to do:

![gitgo pull hitting a merge conflict and listing the steps to fix or cancel it](../assets/screenshots/conflict.png)

**2. Open the file.** Git has put both versions in it:

```text
<<<<<<< HEAD
Welcome!
=======
Hello there!
>>>>>>> c83e07e (my title)
```

**3. Make it say what you want**, delete the lines with `<<<<<<<`, `=======` and `>>>>>>>`, and save:

```text
Hello there, welcome!
```

**4. Tell GitGo you're done:**

```bash
gitgo resolve
```

![gitgo resolve saying the conflicts are resolved](../assets/screenshots/commands/resolve.png)

Rather not deal with it right now? `gitgo resolve --abort` cancels and puts everything back.

---

## Undo a mistake

**1. See what you did last:**

```bash
gitgo history
```

**2. Take it back:**

```bash
gitgo undo
```

![gitgo history followed by gitgo undo asking for confirmation before it undoes a push](../assets/screenshots/history.png)

GitGo tells you what it's about to do and waits for your answer. Type `y` to go ahead, or `n` to leave everything alone.

---

## Read the history

Every time you commit, you make a save point. This shows them, newest on top:

```bash
gitgo log
```

![gitgo log listing three commits, two marked as not pushed yet](../assets/screenshots/commands/log.png)

If you work with branches, add `--graph` to see where they split and joined:

```bash
gitgo log --graph
```

![gitgo log --graph showing a merged feature branch with unpushed commits marked](../assets/screenshots/log-graph.png)

---

## Find problems

Something's not working and you don't know why? Let GitGo look.

```bash
gitgo doctor
```

![gitgo doctor reporting a leftover lock file and a committed .env file](../assets/screenshots/doctor.png)

Look for the lines marked `fail` or `warn`. Under each one is what to type to fix it. It doesn't change anything by itself.

---

## Preview first

Nervous about running a command? Add `--dry-run` to the end. GitGo shows you what it would do, and **does nothing**.

```bash
gitgo push "fix: pass user to login" --dry-run
```

![gitgo push --dry-run listing two files and the three Git commands it would run](../assets/screenshots/dry-run.png)

It works with `push`, `pull`, `sync`, and `jump`. Happy with what you see? Run the same command again without `--dry-run`.

And if you're curious what GitGo is doing while it *really* runs, add `--show-git`:

![gitgo push --show-git printing each Git command as it runs](../assets/screenshots/commands/show-git.png)

---

That's the tour. For every option, see the [commands page](commands.md). If something breaks, see [troubleshooting](troubleshooting.md).
