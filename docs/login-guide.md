# How to log in to GitGo

Logging in lets GitGo send your work to your GitHub account.

- It takes about **1 minute**.
- You do it **once** on each computer.
- You **don't** type your GitHub password into GitGo. Ever.

The whole thing is: **get a code, give the code to GitHub, click a green button.**

### Jump to what you need

- [I want to log in](#log-in-6-steps)
- [I want to check if I'm already logged in](#am-i-already-logged-in)
- [GitGo asked me a question and I don't know what to answer](#gitgo-asked-me-a-question)
- [Something went wrong](#something-went-wrong)
- [I want to log out](#how-to-log-out)

---

## Before you start

You need two things:

1. **A GitHub account.** Don't have one? Make one for free at [github.com/signup](https://github.com/signup), then come back.
2. **GitGo on your computer.** Don't have it? [Install it first](../README.md#install), then come back.

You will also need a **terminal**. That's the window where you type commands. Here's how to open it:

| Your computer | How to open the terminal |
|---|---|
| **Windows** | Press the `Windows` key, type `terminal`, press `Enter` |
| **Mac** | Press `Command` + `Space`, type `terminal`, press `Enter` |
| **Linux** | Press `Ctrl` + `Alt` + `T` |
| **Android** | Open the **Termux** app |

---

## Log in: 6 steps

Do them in order. Don't skip any.

> The pictures show a pretend user called `octocat`. You will see your own name instead.

### Step 1: Type the command

Click inside the terminal. Type this, exactly:

```bash
gitgo user login
```

Then press `Enter`.

<img src="../assets/guides/login/browser-1-type-command.png" alt="Terminal with the command gitgo user login typed in">

---

### Step 2: Find your code

GitGo shows you a short code. It has letters and numbers with a dash in the middle.

<img src="../assets/guides/login/browser-2-your-code.png" alt="Terminal showing a login code, with the code circled in red">

GitGo already copied the code for you, so you can paste it later.

> [!IMPORTANT]
> - **Use the code on your screen**, not the one in this picture. You get a new code every time.
> - **Don't press `Ctrl` + `C` to copy it.** In a terminal, that means "stop". The code is already copied.

---

### Step 3: Press Enter

Press the `Enter` key once.

Your web browser (Chrome, Edge, Safari...) opens a GitHub page by itself.

**No page opened?** Open your browser yourself and go to **[github.com/login/device](https://github.com/login/device)**.

---

### Step 4: Give the code to GitHub

You are in your browser now. Do these one at a time:

1. **If GitHub asks you to sign in**, sign in like you normally do.
2. **If GitHub asks which account to use**, pick yours and click **Continue**.
3. **You'll see empty boxes for the code.** Click the first box and paste:
   - Windows or Linux: `Ctrl` + `V`
   - Mac: `Command` + `V`
   - Pasting doesn't work? Just type the code.
4. Click the green **Continue** button.
5. GitHub asks if you want to let GitGo in. Click the green **Authorize** button.
6. GitHub tells you that you're all set. You're finished with the browser.

> **Is it safe to click Authorize?** Yes. You're letting GitGo do three things: see your GitHub username, see your email, and add a "key" to your account so GitHub recognizes this computer. You can take this back any time at [github.com/settings/applications](https://github.com/settings/applications).

---

### Step 5: Go back to the terminal

Click on the terminal window again. **You don't need to type anything.**

It will say it's waiting for you. Give it a few seconds. It notices by itself that you clicked Authorize.

<img src="../assets/guides/login/browser-3-waiting.png" alt="Terminal saying it is waiting for you to approve on GitHub">

---

### Step 6: Look for "Logged in."

When you see this green box, **you're done**.

<img src="../assets/guides/login/browser-4-done.png" alt="Terminal showing a green box that says Logged in">

That's it. You never have to do this again on this computer.

GitGo also filled in your name and email for you (if this computer didn't have them yet), so your work shows up as yours.

---

## Am I already logged in?

Run the same command again. It's safe to run as many times as you like:

```bash
gitgo user login
```

If you see this, you're already logged in and there's nothing to do:

<img src="../assets/guides/login/already-logged-in.png" alt="Terminal saying Already logged in via GitGo">

To see **which name and email** your work will be saved under, run:

```bash
gitgo user
```

<img src="../assets/guides/login/check-who-you-are.png" alt="Terminal showing the Git username and email">

---

## GitGo asked me a question

Sometimes GitGo asks you something that ends in `(y/n)`. That means: type `y` for yes or `n` for no, then press `Enter`.

Find your question below.

### "Set up GitGo's key for Verified commits?"

<img src="../assets/guides/login/question-existing-key.png" alt="Terminal asking whether to set up GitGo's key for Verified commits">

This computer can already talk to GitHub, because someone set that up before.

- **Type `y`** if you want a green **Verified** label next to your work on GitHub. You'll then get a code, so continue from [Step 2](#step-2-find-your-code). Your old setup is not touched.
- **Type `n`** if you don't care about that. Everything keeps working like before.

**Not sure? Type `y`.**

### "Your 'origin' uses HTTPS. Switch it to SSH?"

The project folder you're in is set to connect to GitHub the old way, which doesn't use your new login.

**Type `y`.** GitGo fixes it for you.

### "SSH key ... already exists. Overwrite it?"

You tried to log in on this computer before, and GitGo still has the key from that time.

- **If logging in isn't working and you want to start fresh, type `y`.** This only replaces GitGo's own key.
- **If you're not sure why you're seeing this, type `n`** and check that your internet is working first. Then try again.

---

## Something went wrong

Find the thing that looks like your screen.

### It says "The code expired" or "Login was canceled on GitHub"

<img src="../assets/guides/login/browser-code-expired.png" alt="Terminal saying the code expired and asking for an email">

The code only works for about 15 minutes, or you clicked Cancel on GitHub. Nothing is broken.

GitGo will start asking for your email, to log you in the long way. **You don't have to do that.** Get a new code instead:

1. Press `Ctrl` + `C` to stop.
2. Type `gitgo user login` and press `Enter`.
3. Follow the [6 steps](#log-in-6-steps) again.

### It didn't give me a code at all. It asked for my email

GitGo couldn't use the quick way. This usually means your internet is off.

1. Check that your internet works (try opening any website).
2. Press `Ctrl` + `C`, then run `gitgo user login` again.
3. Still asking for your email? Use [the long way](#the-long-way-only-if-you-dont-get-a-code). It works too.

### It says "Login failed"

<img src="../assets/guides/login/login-failed.png" alt="Terminal saying Login failed, GitHub did not accept the SSH key">

GitHub doesn't recognize this computer yet. Read the line that starts with **Reason:** and find it here:

| It says | Do this |
|---|---|
| `Permission denied` | The key wasn't added to GitHub, or only part of it was pasted. Go back to [Long way, step 3](#long-way-step-3-add-the-key-to-github-the-first-time) and add it again. |
| `Connection timed out` or `Connection refused` | Your wifi is probably blocking it. This is common at school or work. Try your phone's hotspot, or follow [this fix](troubleshooting.md#port-22-blocked-by-your-network). |
| `DNS lookup failed` or `No response` | Your internet is off or very weak. Connect, then try again. |
| `Could not start SSH` | A small program called OpenSSH is missing from your computer. Search the web for "install OpenSSH" plus the name of your system, install it, then try again. |

### My problem isn't here

Look in the [Troubleshooting page](troubleshooting.md), or [ask us](https://github.com/Huerte/GitGo/issues). Copy everything your terminal says into your message. It helps a lot.

---

## The long way (only if you don't get a code)

> [!NOTE]
> **Did the 6 steps above work? Then stop reading. You don't need this part.**

Here, you add the key to GitHub yourself. A "key" is just one long line of text that tells GitHub "this computer belongs to me". You'll paste it into GitHub **twice**.

### Long way, step 1: Type your email

GitGo asks for your email. Type the email you use for GitHub, then press `Enter`.

<img src="../assets/guides/login/manual-1-email.png" alt="Terminal asking for your GitHub email">

### Long way, step 2: Press Enter to open GitHub

GitGo makes your key and copies it for you. Press `Enter`, and GitHub opens in your browser.

<img src="../assets/guides/login/manual-2-key-copied.png" alt="Terminal saying the key was copied to your clipboard">

**It didn't say "copied"?** Then copy it yourself: highlight the whole line that starts with `ssh-ed25519` and ends with your email. Copy it with your mouse (right-click, then Copy). Don't use `Ctrl` + `C`.

### Long way, step 3: Add the key to GitHub (the first time)

GitHub shows a form. Fill it in like this:

1. **Title:** type any name for this computer, like `My Laptop`
2. **Key type:** choose **Authentication Key**
3. **Key:** click in the big box and paste (`Ctrl` + `V`, or `Command` + `V` on a Mac)
4. Click the green **Add SSH key** button

<img src="../assets/guides/login/step-4-auth-key-form.png" alt="GitHub form filled in with Key type set to Authentication Key">

This first one lets you send and download your work.

### Long way, step 4: Add the key to GitHub (the second time)

Click the green **New SSH key** button. You get the same form again. Fill it in the same way, with **one difference**:

1. **Title:** `My Laptop` again is fine
2. **Key type:** choose **Signing Key** ← this is the difference
3. **Key:** paste the same key again
4. Click the green **Add SSH key** button

<img src="../assets/guides/login/step-5-signing-key-form.png" alt="GitHub form filled in with Key type set to Signing Key">

This second one gives your work the green **Verified** label.

### Long way, step 5: Check that you have two

Your GitHub page should now show your key **two times**: once under *Authentication keys* and once under *Signing keys*. That's correct. It's not a mistake.

<img src="../assets/guides/login/step-5-both-keys-visible.png" alt="GitHub page listing the same key under Authentication keys and under Signing keys">

Only see one? Do the missing one again.

### Long way, step 6: Go back to the terminal and press Enter

GitGo has been waiting for you. Press `Enter`.

<img src="../assets/guides/login/manual-3-press-enter.png" alt="Terminal asking you to press Enter to verify the connection">

### Long way, step 7: Look for "Logged in."

Green box? **You're done.**

<img src="../assets/guides/login/manual-4-done.png" alt="Terminal showing a green box that says Logged in">

No green box? Go to [It says "Login failed"](#it-says-login-failed).

---

## How to log out

Do this if you're giving the computer to someone else, or it isn't yours.

**1.** Type this and press `Enter`:

```bash
gitgo user logout
```

**2.** GitGo asks `Remove this SSH key?` Type `y` and press `Enter`.

**3.** GitGo asks if it should also clear your name and email.
- Giving the computer away? Type `y`.
- Keeping the computer? Type `n`.

<img src="../assets/guides/login/logout.png" alt="Terminal showing the logout questions and the message User successfully logged out">

**4.** One last thing: the key is still listed on your GitHub account. Go to [github.com/settings/keys](https://github.com/settings/keys) and click **Delete** next to it (there are two, delete both).

---

*Back to [README](../README.md) | [Troubleshooting](troubleshooting.md)*

---

<details>
<summary>Technical details (for developers and maintainers)</summary>

<br>

**What `gitgo user login` does**

- Uses GitHub's OAuth device flow. The scopes are `admin:public_key`, `write:ssh_signing_key`, `read:user`, and `user:email`. The access token is used during login and is not saved.
- Creates its own key at `~/.ssh/gitgo_ed25519` and never replaces `~/.ssh/id_ed25519`. A key made by an older GitGo under the old name is copied to the new name, and the original is left in place.
- Points `github.com` at that key through a marked block in `~/.ssh/config`.
- Falls back to the manual steps if the device flow can't start or finish, or if there is no interactive terminal.
- If global `commit.gpgsign` is on but no usable signing key is configured, GitGo sets `commit.gpgsign=false` for the current repository so commits don't fail.
- `gitgo user logout` renames the key to a timestamped backup and removes the block from `~/.ssh/config`.

**Using your own OAuth App**

1. GitHub > Settings > Developer settings > OAuth Apps > New OAuth App.
2. Name it `GitGo`. The homepage URL can be the repository. The callback URL is required by the form but unused by the device flow, so any valid URL works.
3. After creating it, tick **Enable Device Flow** and save.
4. Copy the **Client ID** (it is public, not a secret; do not generate or commit a client secret) into `DEFAULT_CLIENT_ID` in `src/pygitgo/auth/device_flow.py`.

To try it before releasing, set `GITGO_GITHUB_CLIENT_ID` in your environment instead.

</details>
