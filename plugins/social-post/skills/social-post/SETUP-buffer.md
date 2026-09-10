# Setting up Buffer

One-time setup. Once it's done, the social-post skill can publish through Buffer
to any account you've connected there.

---

## Part 1 — What this is and why it works this way

**Read this once; the steps are in Part 2.**

**What you're getting.** Buffer becomes a publishing backend for the social-post
skill. Buffer supports Bluesky, Facebook, Google Business Profile, Instagram,
LinkedIn, Mastodon, Pinterest, Threads, TikTok, X and YouTube — so anything you
connect in Buffer, the skill can post to.

**Buffer costs money per channel.** The Free plan covers 3 channels and holds 10
scheduled posts per channel at a time (a slot frees up each time a post goes out).
Essentials is about $5 per channel per month and removes the scheduling cap. So
the bill scales with how many accounts you connect, not how much you post.

**Why there's a second piece for media.** Buffer will not accept a video or image
uploaded directly. Instead it takes a web address for the file and goes and
fetches it *at the moment the post publishes* — which, for something sitting in
your queue, can be days after you created it. That means the file has to be
sitting somewhere public and stable the whole time. A Google Drive or Dropbox
share link does not work for this (they ask the visitor to sign in), and neither
does a file on your own computer.

So Howard set up storage on his Cloudflare account for this. You get keys to it,
a small script puts your video there and hands Buffer the address, and the file
is deleted automatically after 30 days. **That 30-day window is the reason you
can't schedule a post more than a month out** — Buffer would go looking for the
file on publish day and find nothing.

**What Howard is and isn't doing.** He's wiring up the Buffer integration — the
skill, the media storage, these instructions. Connecting your accounts in Buffer,
deciding what moves over and when, and any cleanup on the old service is yours.

---

## Part 2 — The steps

Steps marked **[you]** need a human. The rest, Claude Code can do.

### Step 1 — Create your Buffer account and connect your channels **[you]**

1. Sign up at [buffer.com](https://buffer.com).
2. Connect the social accounts you want to post to.
3. Decide your plan: Free is fine for trying it (3 channels, 10 queued posts per
   channel). Beyond that, Essentials at ~$5/channel/month.

Nothing below works until at least one channel is connected here.

### Step 2 — Connect Buffer to Claude Code

In a terminal:

```
claude mcp add --transport http buffer https://mcp.buffer.com/mcp
```

Then start Claude Code, run `/mcp`, and finish the sign-in for **buffer** in the
browser that opens **[you]** — log in with the Buffer account from Step 1.

The name `buffer` in that command matters; the skill looks for it by that name.

To check it worked, ask Claude Code to list your Buffer channels. The accounts you
connected in Step 1 should come back.

### Step 3 — Save the media storage keys

Howard sends you three values privately. In **this folder** (the `social-post`
skill folder), make a copy of the file `.env.example` and name the copy `.env`.
Open it and paste each value after its `=` sign:

```
MIHO_R2_ACCESS_KEY_ID=...
MIHO_R2_SECRET_ACCESS_KEY=...
MIHO_R2_ENDPOINT=https://....r2.cloudflarestorage.com
```

Save it. These are passwords — don't paste them into a chat window, email them
around, or put them in a shared folder. The `.env` file stays on your computer and
won't get uploaded anywhere by the skill.

(This is the same thing you did for the AI visibility audit skill with the Apify
and OpenAI keys.)

### Step 4 — Test the media upload

From this folder, in a terminal:

```
uv run scripts/r2-publish.py <path to any small image or video>
```

It prints a web address ending in `.r2.dev`. Open that address in a browser — the
file should load. That means media hosting works end to end.

If `uv` isn't installed, install it first (Windows PowerShell):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Step 5 — Post something

Use the skill normally: "post this to [platform]…". Because there's no test mode
on Buffer, Claude will show you the exact caption, media and timing and wait for a
yes before creating anything. Start with a draft or a scheduled post rather than
publishing live.

---

## If something breaks

| What you see | What it means |
|---|---|
| Claude can't find your Buffer channels | Step 2 didn't finish, or the connection was added under a different name than `buffer` |
| `not set: MIHO_R2_...` | Step 3 — the `.env` file is missing, is in the wrong folder, is still named `.env.example`, or a value was left blank |
| An error about limits or plan | Buffer's Free plan caps: 3 channels, 10 queued posts per channel, 3,000 requests per 30 days. Let a queued post go out, or upgrade |
| A post published but the video/image is missing | The media address expired. Only use addresses from `r2-publish.py`, and don't schedule more than 30 days ahead |
| The keys are rejected on upload | A value was mistyped — recheck with Howard, who can also issue new ones |
