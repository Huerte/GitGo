# Troubleshooting

Something not working? That's okay. Find your problem below, click it, and follow the steps.

**You only need to read the one section that matches your problem.**

---

## Try this first

GitGo can look for the problem itself. Go into your project folder and type:

```bash
gitgo doctor
```

It checks your setup, and under every problem it finds, it tells you what to type to fix it. It changes nothing, so it's safe.

For example, here it found that Git doesn't know this person's name yet. See the line marked `fail`, and the fix right under it:

<img src="../assets/guides/troubleshooting/doctor-no-name.png" alt="gitgo doctor reporting that Git does not know who you are, with the command to fix it" width="750">

If that solved it, you can close this page. If not, keep going.

---

## Find your problem

| What's happening | Click here |
|---|---|
| I typed `gitgo` and it says "command not found" or "not recognized" | [`gitgo` command not found](#gitgo-command-not-found) |
| I typed `git` and it says "command not found" or "not recognized" | [`git` command not found](#git-command-not-found) |
| `winget install gitgo` says "multiple packages found" | [winget install fails with multiple matches](#winget-install-fails-with-multiple-matches) |
| `pip install pygitgo` says something about Python | [pip install fails due to Python version](#pip-install-fails-due-to-python-version) |
| I can't log in | [Login guide: Something went wrong](login-guide.md#something-went-wrong) |
| It says "Permission denied (publickey)" | [Permission denied (publickey)](#permission-denied-publickey) |
| It says "Author identity unknown" or "Please tell me who you are" | [Author identity unknown](#author-identity-unknown) |
| It asks me for a password, or says "Invalid username or password" | [Old credentials blocking pushes](#old-credentials-blocking-pushes) |
| It says "Could not open a connection to your authentication agent" | [SSH agent not running](#ssh-agent-not-running) |
| It just sits there for ages, then says "timed out" | [Port 22 blocked by your network](#port-22-blocked-by-your-network) |
| It says "conflict" | [Commands: how to fix a conflict](commands.md#gitgo-resolve) |
| I did something by mistake and want it back | [Commands: how to undo](commands.md#gitgo-undo) |
| None of these | [Nothing worked](#nothing-worked) |

---

## How to open a terminal

Most fixes on this page say "type this". You type it in a terminal:

| Your computer | How to open it |
|---|---|
| **Windows** | Press the `Windows` key, type `terminal`, press `Enter` |
| **Mac** | Press `Command` + `Space`, type `terminal`, press `Enter` |
| **Linux** | Press `Ctrl` + `Alt` + `T` |
| **Android** | Open the **Termux** app. Where this page has no Termux steps, use the Linux ones |

---

## `gitgo` command not found

**What you see:**

```text
gitgo: command not found
```

or, on Windows:

```text
'gitgo' is not recognized as an internal or external command
```

**Why:** Either GitGo isn't installed, or it is and your terminal doesn't know which folder to find it in.

**Fix it.** Try these in order, and stop as soon as one works.

### 1. Open a new terminal

Close the terminal completely, open it again, and type:

```bash
gitgo -r
```

A terminal that was already open when you installed GitGo won't know about it. This fixes it surprisingly often. If you see a version number, you're done:

<img src="../assets/guides/first-contribution/step-3-1.png" alt="gitgo -r printing GitGo and a version number" width="700">

### 2. Install it again, the easy way

| Your computer | Type this |
|---|---|
| **Windows** | `winget install Huerte.GitGo` |
| **Mac, Linux, Termux** | `curl -sSL https://raw.githubusercontent.com/Huerte/GitGo/main/install.sh \| bash` |

**Read what the installer says at the end.** If it gives you a line to copy because a folder "is not in your PATH", copy that line and run it. Then open a new terminal and try `gitgo -r` again.

Every other way to install is on the [download page](https://huerte.github.io/GitGo/#download).

### 3. If you installed it with `pipx`

Type this, then open a new terminal:

```bash
pipx ensurepath
```

### 4. If you downloaded `gitgo.exe`

*Windows only.* The download from the website is the program itself, not an installer, so Windows doesn't know where it is yet.

1. Make a folder for it, such as `C:\Tools\GitGo`, and move `gitgo.exe` into it.
2. Press the `Windows` key, type **environment variables**, and click **Edit environment variables for your account**.
3. Click **Path**, then **Edit**.
4. Click **New**, paste `C:\Tools\GitGo`, and click **OK** on every window.
5. Open a new terminal and type `gitgo -r`.

If Windows says it protected your PC, click **More info**, then **Run anyway**. It says this about most new programs that aren't signed.

Rather not do this by hand? `winget install Huerte.GitGo` does all of it for you.

### 5. If you installed it with `pip`

You need to add the folder by hand. (PATH is the list of folders your terminal looks in when you type a command.)

<details>
<summary><b>Windows</b></summary>

<br>

1. Type `pip show pygitgo` and find the line that starts with `Location:`. It looks like this:

   ```text
   Location: C:\Users\YourName\AppData\Local\Programs\Python\Python312\Lib\site-packages
   ```

2. Copy that path, and change the end from `Lib\site-packages` to `Scripts`:

   ```text
   C:\Users\YourName\AppData\Local\Programs\Python\Python312\Scripts
   ```

3. Press the `Windows` key, type **environment variables**, and click **Edit the system environment variables**.
4. Click the **Environment Variables** button.
5. In the top box, click **Path**, then click **Edit**.
6. Click **New**, paste your `Scripts` path, and click **OK** on every window.
7. Open a new terminal and type `gitgo -r`.

</details>

<details>
<summary><b>Mac</b></summary>

<br>

1. Copy and run these two lines, one at a time:

   ```bash
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
   ```

   ```bash
   source ~/.zshrc
   ```

   (Very old Macs use `.bashrc` instead of `.zshrc`. Type `echo $SHELL` to check: if it ends in `bash`, change both lines.)

2. Type `gitgo -r`.

</details>

<details>
<summary><b>Linux</b></summary>

<br>

1. Copy and run these two lines, one at a time:

   ```bash
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
   ```

   ```bash
   source ~/.bashrc
   ```

2. Type `gitgo -r`.

</details>

<details>
<summary><b>Termux (Android)</b></summary>

<br>

1. Copy and run these two lines, one at a time:

   ```bash
   echo 'export PATH="$PREFIX/bin:$PATH"' >> ~/.bashrc
   ```

   ```bash
   source ~/.bashrc
   ```

2. Type `gitgo -r`.

</details>

**Still nothing?** Type `pip show pygitgo`. If it prints nothing at all, GitGo was never installed. Go back to number 2.

---

## `git` command not found

**What you see:**

```text
git: command not found
```

or, on Windows:

```text
'git' is not recognized as an internal or external command
```

**Why:** GitGo uses a program called Git to do its work, and Git isn't on your computer yet.

**Fix it.** Find your computer:

| Your computer | Do this |
|---|---|
| **Windows** | Download the installer from [git-scm.com](https://git-scm.com/downloads) and run it. Keep clicking **Next**. If it asks about PATH, pick **Git from the command line and also from 3rd-party software** |
| **Mac** | Type `xcode-select --install`, then click **Install** in the window that pops up. (If you use Homebrew: `brew install git`) |
| **Ubuntu or Debian** | `sudo apt-get update && sudo apt-get install git -y` |
| **Fedora** | `sudo dnf install git -y` |
| **Arch** | `sudo pacman -S git` |
| **Termux** | `pkg update && pkg install git` |

> When a Linux command starts with `sudo`, it asks for your computer's password. **Nothing appears while you type it.** That's normal. Type it and press `Enter`.

**How do I know it worked?** Open a new terminal and type:

```bash
git --version
```

You should see something like `git version 2.53.0`. GitGo needs **2.22 or higher**.

---

## winget install fails with multiple matches

*Windows only.*

**What you see:**

```text
Multiple packages found matching input criteria. Please refine the input.
```

**Why:** More than one app matches the word `gitgo`, and winget doesn't want to guess.

**Fix it.** Use GitGo's full name:

```powershell
winget install Huerte.GitGo
```

**How do I know it worked?** Open a new terminal and type:

```powershell
gitgo -r
```

You should see a version number.

---

## pip install fails due to Python version

**What you see:**

```text
ERROR: Package 'pygitgo' requires a different Python: 3.7.x not in '>=3.8'
```

or:

```text
pip: command not found
```

**Why:** GitGo needs Python 3.8 or newer. Yours is older, or you don't have Python.

> **On Windows, you can skip Python completely.** Run `winget install Huerte.GitGo` instead. It doesn't need Python.

**Fix it.**

1. Get Python:

   | Your computer | Do this |
   |---|---|
   | **Windows** | Download it from [python.org/downloads](https://www.python.org/downloads/). On the first screen of the installer, **tick "Add python.exe to PATH"** before you click Install. It's easy to miss |
   | **Mac** | Download it from [python.org/downloads](https://www.python.org/downloads/). (If you use Homebrew: `brew install python`) |
   | **Ubuntu or Debian** | `sudo apt-get update && sudo apt-get install python3 python3-pip -y` |
   | **Fedora** | `sudo dnf install python3 python3-pip -y` |
   | **Termux** | `pkg install python` |

2. Close your terminal and open a new one.

3. Check the number. It should be 3.8 or higher:

   ```bash
   python3 --version
   ```

   (On Windows, type `python --version`.)

4. Install GitGo:

   ```bash
   pip install pygitgo
   ```

   If that doesn't work, type `pip3` instead of `pip`.

**How do I know it worked?** `gitgo -r` shows a version number.

---

## Permission denied (publickey)

**What you see:**

```text
git@github.com: Permission denied (publickey).
fatal: Could not read from remote repository.
```

**Why:** GitHub doesn't recognize your computer. Usually it's because you haven't logged in here yet.

**Fix it.**

**1.** Type this:

```bash
gitgo user login
```

**2.** GitGo shows you a code:

<img src="../assets/guides/login/browser-2-your-code.png" alt="Terminal showing a login code, with the code circled in red" width="750">

**3.** Press `Enter`. Paste the code on the GitHub page that opens, and click **Authorize**.

**4.** If GitGo asks `SSH key ... already exists. Overwrite it?`, type `y`. That's an old key of GitGo's that stopped working, and you're replacing it.

**5.** When you see this, you're done. Try your push or pull again.

<img src="../assets/guides/login/browser-4-done.png" alt="Terminal showing a green box that says Logged in" width="750">

**Still denied?**

1. Open [github.com/settings/keys](https://github.com/settings/keys). You should see a key under *Authentication keys*. If old GitGo keys are piled up there, delete them and log in again.
2. Check the connection by typing this:

   ```bash
   ssh -T git@github.com
   ```

   If it says `Hi` and your username, the connection is fine. If it mentions an **agent**, go to [SSH agent not running](#ssh-agent-not-running). If it says **timed out**, go to [Port 22 blocked](#port-22-blocked-by-your-network).

---

## Author identity unknown

**What you see:**

```text
Author identity unknown

*** Please tell me who you are.
```

**Why:** Every commit has a name and an email written on it, so people know who made it. Git doesn't know yours yet.

**Fix it.** Pick one of these.

### The easy way

Log in. GitGo fills in your name and email from your GitHub account:

```bash
gitgo user login
```

Then check that it worked:

```bash
gitgo user
```

You should see your name and email:

<img src="../assets/guides/login/check-who-you-are.png" alt="gitgo user showing the Git username and email" width="750">

### The manual way

Use this if you don't use GitHub, or you want a different name. Run these two lines, one at a time, with your own name and email inside the quotes:

```bash
git config --global user.name "Your Name"
```

```bash
git config --global user.email "you@example.com"
```

Nothing appears when they work. Now try again what you were doing.

<details>
<summary>I did this and it still shows the wrong name</summary>

<br>

This one project might have its own name and email set, which beats the one for your whole computer. Go into the project folder and run the same two lines **without** `--global`:

```bash
git config user.name "Your Name"
```

```bash
git config user.email "you@example.com"
```

</details>

---

## Old credentials blocking pushes

**What you see:** It asks for a password when you push, or it says:

```text
remote: Invalid username or password.
fatal: Authentication failed for 'https://github.com/...'
```

**Why:** GitHub stopped accepting passwords for this back in 2021. Your computer is still trying an old saved one.

**Don't type your password in.** It won't work, however many times you try. The fix has two parts: delete the old password, then log in with GitGo.

### Part 1: Delete the old saved password

<details>
<summary><b>Windows</b></summary>

<br>

**1.** Press the `Windows` key, type **Credential Manager**, and open it.

**2.** Click **Windows Credentials**:

<img src="../assets/guides/troubleshooting/credential-manager-ui.png" alt="Credential Manager with the Windows Credentials button marked in red" width="750">

**3.** Look for anything called `git:https://github.com` or `github.com`. Click it to open it up.

**4.** Click **Remove**, and say yes when it asks:

<img src="../assets/guides/troubleshooting/credential-manager-git-remove.png" alt="A GitHub entry in Credential Manager with the Remove link marked" width="750">

**5.** Do the same for every entry with `github.com` in its name.

</details>

<details>
<summary><b>Mac</b></summary>

<br>

1. Press `Command` + `Space`, type **Keychain Access**, and open it.
2. In the search box, type `github.com`.
3. Click each entry it finds and press `Delete`.

</details>

<details>
<summary><b>Linux</b></summary>

<br>

1. Find out where the password is saved:

   ```bash
   git config --global credential.helper
   ```

2. **If it says `store`:** open the file with `nano ~/.git-credentials`, delete every line that has `github.com` in it, then press `Ctrl` + `O`, `Enter`, `Ctrl` + `X`.

3. **If it says `libsecret`:** type `git credential reject` and press `Enter`. Then type these two lines, and press `Enter` on an empty line at the end:

   ```text
   protocol=https
   host=github.com
   ```

4. **If it says nothing:** there's no saved password. Go on to Part 2.

</details>

<details>
<summary><b>Termux (Android)</b></summary>

<br>

Termux doesn't save passwords unless you set that up. Go on to Part 2.

</details>

### Part 2: Log in with GitGo

**1.** Go into your project folder. This matters: GitGo can only fix the project you're standing in.

**2.** Type:

```bash
gitgo user login
```

**3.** Follow the code steps. (New to this? Here's the [Login Guide](login-guide.md).)

**4.** When GitGo asks `Your 'origin' uses HTTPS. Switch it to SSH?`, type `y`. **This is the part that stops the password questions.**

**How do I know it worked?** Run `gitgo push` again. It doesn't ask for a password.

---

## SSH agent not running

**What you see:**

```text
Could not open a connection to your authentication agent.
```

or:

```text
Error connecting to agent: No such file or directory
```

**Why:** The "SSH agent" is a small helper program that holds your key while your computer is on. It isn't running. You just need to start it.

**Fix it.** Find your computer:

<details>
<summary><b>Windows</b></summary>

<br>

1. Right-click the Start button and choose **Terminal (Admin)** or **Windows PowerShell (Admin)**. Click **Yes** if Windows asks.
2. Run this. It makes the helper start by itself from now on:

   ```powershell
   Set-Service ssh-agent -StartupType Automatic
   ```

3. Run this. It starts the helper now:

   ```powershell
   Start-Service ssh-agent
   ```

4. Close that window and try again what you were doing.

</details>

<details>
<summary><b>Mac</b></summary>

<br>

1. Start the helper:

   ```bash
   eval "$(ssh-agent -s)"
   ```

2. Give it your key:

   ```bash
   ssh-add --apple-use-keychain ~/.ssh/gitgo_ed25519
   ```

   On a Mac from before 2021, use `-K` in place of `--apple-use-keychain`.

</details>

<details>
<summary><b>Linux</b></summary>

<br>

1. Start the helper:

   ```bash
   eval $(ssh-agent -s)
   ```

2. Give it your key:

   ```bash
   ssh-add ~/.ssh/gitgo_ed25519
   ```

If you have to do this after every restart, add these lines to the end of the file `~/.bashrc`:

```bash
if [ -z "$SSH_AUTH_SOCK" ]; then
  eval $(ssh-agent -s)
  ssh-add ~/.ssh/gitgo_ed25519
fi
```

</details>

<details>
<summary><b>Termux (Android)</b></summary>

<br>

1. Start the helper:

   ```bash
   eval $(ssh-agent -s)
   ```

2. Give it your key:

   ```bash
   ssh-add ~/.ssh/gitgo_ed25519
   ```

Termux forgets this every time you close it. To make it automatic, run this once:

```bash
echo 'if [ -z "$SSH_AUTH_SOCK" ]; then eval $(ssh-agent -s) && ssh-add ~/.ssh/gitgo_ed25519 2>/dev/null; fi' >> ~/.bashrc
```

</details>

**How do I know it worked?** Type this:

```bash
ssh -T git@github.com
```

You should see:

```text
Hi username! You've successfully authenticated, but GitHub does not provide shell access.
```

The "does not provide shell access" part sounds like an error. **It isn't. That message means it worked.**

**It says `No such file` about your key?** Then there's no key yet. Run `gitgo user login` and it will make one.

---

## Port 22 blocked by your network

**What you see:** It hangs for a while, then:

```text
ssh: connect to host github.com port 22: Connection timed out
fatal: Could not read from remote repository.
```

**Why:** A "port" is like a door that internet traffic goes through. Git usually uses door number 22, and some wifi (school, office, hotel) keeps that door shut. GitHub has a second door, number 443, which is almost always open. We'll use that one.

**The quickest fix:** connect to your phone's hotspot and try again. If it works there, it was the wifi.

**The permanent fix:**

**1.** Check that the second door works for you. Type:

```bash
ssh -T -p 443 git@ssh.github.com
```

The first time, it may ask `Are you sure you want to continue connecting?`. Compare the fingerprint it shows with the ones on [GitHub's official list](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints). If it matches, type `yes`.

- **It says `Hi` and your username:** great, go on to 2.
- **It times out again:** this wifi blocks both. You'll need another network.

**2.** Open your SSH settings file. It's called `config`, with nothing after the name.

| Your computer | Type this to open it |
|---|---|
| **Windows** | `notepad $HOME\.ssh\config` |
| **Mac, Linux, Termux** | `nano ~/.ssh/config` |

**3.** There may already be text in it, including some lines marked `gitgo`. **Leave all of that alone.** Go to the very bottom and add:

```text
Host github.com
  Hostname ssh.github.com
  Port 443
  User git
```

**4.** Save it.

- **Notepad:** press `Ctrl` + `S`
- **nano:** press `Ctrl` + `O`, then `Enter`, then `Ctrl` + `X`

**5.** Test it:

```bash
ssh -T git@github.com
```

If it says `Hi` and your username, you're done. Push and pull as normal.

**Didn't work, on Windows?** Notepad sometimes saves the file as `config.txt`. In File Explorer, click **View**, turn on **File name extensions**, and if you see `config.txt`, rename it to `config`.

GitHub has its own page about this too: [Using SSH over the HTTPS port](https://docs.github.com/en/authentication/troubleshooting-ssh/using-ssh-over-the-https-port).

---

## Nothing worked

Ask us. You're not bothering anyone.

1. Go to [github.com/Huerte/GitGo/issues](https://github.com/Huerte/GitGo/issues) and click **New issue**.
2. Choose **Bug report** and fill in what it asks.
3. **Paste everything your terminal said**, not just the last line. The real cause is often a few lines up.
4. Add what `gitgo doctor` says, if it runs.

> [!CAUTION]
> Before you paste, look for passwords or tokens and delete them. An issue is public. Anyone can read it.
>
> If you think you found a **security problem**, don't open an issue. Read [SECURITY.md](../SECURITY.md) instead.

---

*Back to [README](../README.md) | [Login Guide](login-guide.md) | [Commands](commands.md) | [First Contribution](first-contribution.md)*
