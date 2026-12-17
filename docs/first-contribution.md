# Your first contribution to GitGo

This guide takes you from "I've never done this" to "I sent a change to a real project". Every step is here, in order, with pictures.

- It takes about **30 minutes** the first time.
- **You can't break GitGo.** You'll be working on your own copy, and nothing goes into the real project until a maintainer approves it.
- Stuck? [Open an issue and ask](https://github.com/Huerte/GitGo/issues). That's completely fine.

## The whole thing in one picture

```text
  1. Fork      Make your own copy of GitGo on GitHub
       ↓
  2. Clone     Download your copy to your computer
       ↓
  3. Set up    Get it running, and log in
       ↓
  4. Pick      Choose something to work on
       ↓
  5. Branch    Make a safe space for your change
       ↓
  6. Change    Edit the files
       ↓
  7. Push      Send your change to your copy on GitHub
       ↓
  8. Ask       Open a pull request: "Can you add this?"
       ↓
  9. Wait      A maintainer reads it and replies
```

---

## Before you start

Get these three things. All are free.

1. **A GitHub account.** Make one at [github.com/signup](https://github.com/signup).
2. **Git.** Download it at [git-scm.com](https://git-scm.com/downloads) and install it.
3. **Python 3.8 or newer.** Download it at [python.org/downloads](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** on the first screen of the installer.

You'll also need a **terminal**, the window where you type commands:

| Your computer | How to open the terminal |
|---|---|
| **Windows** | Press the `Windows` key, type `terminal`, press `Enter` |
| **Mac** | Press `Command` + `Space`, type `terminal`, press `Enter` |
| **Linux** | Press `Ctrl` + `Alt` + `T` |

---

## Step 1: Fork the project

A **fork** is your own copy of the project, on your GitHub account.

**1.** Go to [github.com/Huerte/GitGo](https://github.com/Huerte/GitGo). This is the real project.

<img src="../assets/guides/first-contribution/step-1-1.png" alt="GitGo repository page on GitHub" height="380">

**2.** Click the **Fork** button, near the top right.

<img src="../assets/guides/first-contribution/step-1-2.png" alt="Fork button location on GitHub" height="380">

**3.** Don't change anything on the next page. Just click **Create fork**.

<img src="../assets/guides/first-contribution/step-1-3.png" alt="Create fork confirmation screen" height="380">

**How do I know it worked?** After a few seconds, the top of the page says `YOUR_USERNAME/GitGo` instead of `Huerte/GitGo`. That's your copy. Keep this page open.

---

## Step 2: Clone it to your computer

**Cloning** means downloading your copy, so you can edit it.

**1.** On your copy's page, click the green **Code** button.

<img src="../assets/guides/first-contribution/step-2-1.png" alt="Code button on fork page" height="300">

**2.** Copy the **HTTPS** link it shows you. It should have **your** username in it.

<img src="../assets/guides/first-contribution/step-2-2.png" alt="Copy the HTTPS clone URL from the dropdown" height="380">

**3.** In your terminal, type `git clone`, a space, then paste the link. Press `Enter`.

```bash
git clone https://github.com/YOUR_USERNAME/GitGo.git
```

When it's finished, it looks like this:

<img src="../assets/guides/first-contribution/step-2-3.png" alt="Terminal showing git clone finishing" height="250">

**4.** Go into the folder you just downloaded:

```bash
cd GitGo
```

The end of the line in your terminal changes to `GitGo`. That means you're inside:

<img src="../assets/guides/first-contribution/step-2-4.png" alt="Terminal after cd into GitGo" height="250">

**5.** Tell Git where the real project lives, so you can get its updates later. Copy this line as it is:

```bash
git remote add upstream https://github.com/Huerte/GitGo.git
```

If nothing appears after you press `Enter`, it worked.

> [!IMPORTANT]
> **Every command from here on is typed inside the `GitGo` folder.** If you close the terminal and come back later, type `cd GitGo` first.

---

## Step 3: Set it up

**1.** Install the project. Copy this line, including the dot and the quotes:

```bash
pip install -e ".[dev]"
```

It prints a lot of text and takes a minute. That's normal. (On a Mac or Linux, if it says `pip: command not found`, type `pip3` instead of `pip`.)

**2.** Check that it worked:

```bash
gitgo -r
```

You should see the name and a version number. Yours may be a different number:

<img src="../assets/guides/first-contribution/step-3-1.png" alt="gitgo -r printing GitGo and a version number" width="700">

### Log in to GitHub

Without this, you won't be able to send your change in Step 7.

**1.** Still inside the `GitGo` folder, run:

```bash
gitgo user login
```

**2.** GitGo shows you a code. Press `Enter`, and GitHub opens in your browser.

<img src="../assets/guides/login/browser-2-your-code.png" alt="Terminal showing a login code, with the code circled in red" width="700">

**3.** On the GitHub page, paste the code, click **Continue**, then click **Authorize**.

**4.** Go back to your terminal. If it asks `Your 'origin' uses HTTPS. Switch it to SSH?`, type `y` and press `Enter`.

**5.** When you see **Logged in.**, you're done.

<img src="../assets/guides/login/browser-4-done.png" alt="Terminal showing a green box that says Logged in" width="700">

Got stuck? The [Login Guide](login-guide.md) explains each step slowly.

---

## Step 4: Pick something to work on

For your first time, **pick something small**. A spelling mistake counts.

There are two places to look:

- **The [Good First Issues](../CONTRIBUTING.md#good-first-issues) list.** Each one says how hard it is and which file to start in. Start here.
- **The [open issues](https://github.com/Huerte/GitGo/issues) on GitHub.** Look for the label `good first issue`.

Found one? **Tell people you're taking it**, so two of you don't do the same work:

1. Click the issue's title to open it.
2. Scroll to the bottom, to the comment box.
3. Write `I would like to work on this!` and post it.

<img src="../assets/guides/first-contribution/step-4-1.png" alt="Claiming a GitHub issue with a comment" height="380">

---

## Step 5: Make a branch

A **branch** is a safe space for your change. If you mess it up, the rest is untouched.

Type this, but change the last part to a short name for your change, with dashes instead of spaces:

```bash
git checkout -b feat/your-feature-name
```

<img src="../assets/guides/first-contribution/step-5-1.png" alt="Terminal saying Switched to a new branch" height="250">

Which word goes before the `/`?

| You are... | Start with | Example |
|---|---|---|
| Adding something new | `feat/` | `feat/log-command` |
| Fixing something broken | `fix/` | `fix/crash-on-pull` |
| Changing the docs | `docs/` | `docs/readme-typo` |
| Tidying up | `chore/` | `chore/remove-old-file` |

---

## Step 6: Make your change

**1.** Open the `GitGo` folder in any editor. [VS Code](https://code.visualstudio.com) is a good one if you don't have a favorite.

**2.** Find the file, make your change, and **save it**.

**3.** Check that Git noticed:

```bash
git status
```

You should see your file's name in red. Red means "changed, but not saved into Git yet". That's what you want right now.

<img src="../assets/guides/first-contribution/step-6-1.png" alt="git status showing a changed file in red" height="250">

Don't see your file? You probably didn't save it in your editor.

**4.** If you changed any code (not just docs), run the tests to make sure nothing broke:

```bash
pytest
```

---

## Step 7: Send it to GitHub

You can do this **the GitGo way (one line)** or **the Git way (three lines)**. They do the same thing. Pick one.

### The GitGo way

Type `gitgo push`, your branch name, and a short note in quotes about what you did:

```bash
gitgo push docs/fix-typo "docs: fix a typo in the README"
```

Green box? It's on GitHub. **Go to Step 8.**

<img src="../assets/guides/first-contribution/step-7-2.png" alt="gitgo push saving a change and sending it to a branch called docs/fix-typo" width="700">

### The Git way

**First**, choose the files to include. The dot means "all of them":

```bash
git add .
```

**Second**, save them with a note about what you did:

```bash
git commit -m "docs: fix a typo in the README"
```

**Third**, send them to GitHub. Use your branch name from Step 5:

```bash
git push -u origin docs/fix-typo
```

<img src="../assets/guides/first-contribution/step-7-1.png" alt="Terminal showing git add, git commit and git push completed" height="300">

> [!TIP]
> Notes start with the same kind of word as branches: `feat:`, `fix:`, `docs:`, or `chore:`. The full list is in [Commit Messages](../CONTRIBUTING.md#commit-messages).

---

## Step 8: Open a pull request

A **pull request** is you saying to the maintainer: "I made this. Can you add it?"

**1.** Go back to your copy's page on GitHub and refresh it. There's a yellow bar near the top.

<img src="../assets/guides/first-contribution/step-8-1.png" alt="Fork page on GitHub showing the yellow push banner" height="380">

**2.** Click **Compare & pull request** on that bar.

<img src="../assets/guides/first-contribution/step-8-2.png" alt="Compare and pull request button on the yellow banner" height="380">

**3.** Fill in the form. Some text is already in the box, waiting for you:

- **Title:** a short summary, like `docs: fix a typo in the README`
- **Changes:** what you did, as a short list, like `- Fixed spelling in README.md`
- **Issue number:** write `Closes #75`, but with the number of the issue you picked
- **Checkboxes:** to tick one, change `[ ]` into `[x]`

<img src="../assets/guides/first-contribution/step-8-3.png" alt="Pull request form with the template filled in" height="380">

**4.** Click the green **Create pull request** button.

<img src="../assets/guides/first-contribution/step-8-4.png" alt="Create pull request button at the bottom of the form" height="380">

**That's it. You just contributed to an open source project.**

---

## Step 9: What happens next

A maintainer will read your change. One of two things happens:

- **They approve it.** It becomes part of GitGo. You're done.
- **They ask you to change something.** This is very normal and doesn't mean you did badly. To answer:
  1. Edit the files on your computer and save them.
  2. Run `gitgo push "what you fixed"`.
  3. That's all. Your pull request updates by itself. **Don't open a new one.**

---

Want to know more about how the project is organized? Read the [Contributing Guide](../CONTRIBUTING.md). Got an error? Look in [Troubleshooting](troubleshooting.md).
