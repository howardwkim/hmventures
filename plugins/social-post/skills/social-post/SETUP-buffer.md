# One-time setup: Buffer for TikTok

Do this once and `buffer-adapter.md` works from then on. Written to be handed to
your Claude Code agent — the steps marked **[you]** need a human; everything else
the agent does.

## What's changing and why

TikTok posting moves off WoopSocial onto Buffer. WoopSocial (like Zernio) fails
on TikTok by falling back to the TikTok Creator Inbox, where the video loses its
caption. Buffer publishes TikTok directly. **Everything else — LinkedIn,
Facebook, Instagram, X, etc. — stays on WoopSocial exactly as before.** The
social-post skill routes automatically; you don't have to think about it.

Two new pieces make it work:

1. **Buffer's official MCP server** — how the agent talks to Buffer.
2. **A media bucket (Cloudflare R2, on Howard's account)** — Buffer doesn't
   accept file uploads; it fetches media from a public URL when the post goes
   out. The bucket provides that URL. Files auto-delete after 30 days.

## Prerequisites

- **[you]** A Buffer account (buffer.com) with the TikTok channel connected.
  Free plan works to start: 3 channels, 10 queued posts per channel at a time.
  If the queue needs to run deeper, Essentials is ~$5/channel/month.
- **[you]** Three values from Howard (sent privately — they are credentials):
  - `MIHO_R2_ACCESS_KEY_ID`
  - `MIHO_R2_SECRET_ACCESS_KEY`
  - `MIHO_R2_ENDPOINT` (looks like `https://<id>.r2.cloudflarestorage.com`)

  Same `.env` setup you already did for the ai-visibility-audit skill's Apify and
  OpenAI keys — nothing new to learn.
- `uv` (the Python runner). If missing, install it (Windows PowerShell):
  ```powershell
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

## Step 1 — connect the Buffer MCP

```
claude mcp add --transport http buffer https://mcp.buffer.com/mcp
```

Then, inside a Claude Code session, run `/mcp` and complete the sign-in for
`buffer` in the browser **[you]** (log in with the Buffer account). The server
must be registered under the name `buffer` so its tools appear as
`mcp__buffer__*` — the adapter refers to them by those names.

Verify: `mcp__buffer__list_channels` returns the TikTok channel.

## Step 2 — save the R2 keys

In this skill's folder, copy **`.env.example`** to **`.env`** and paste the three
values after the `=` signs:

```
MIHO_R2_ACCESS_KEY_ID=...
MIHO_R2_SECRET_ACCESS_KEY=...
MIHO_R2_ENDPOINT=https://....r2.cloudflarestorage.com
```

`.env` is gitignored, so it stays local. Never paste these into chat or commit them.

## Step 3 — smoke-test the media upload

From the plugin's `skills/social-post/` directory:

```
uv run scripts/r2-publish.py <any small image or video>
```

It prints a `https://pub-....r2.dev/...` URL on stdout. Open that URL in a
browser — the file should load directly. If it does, media hosting works
end-to-end.

## Step 4 — first real post

Use the social-post skill as usual ("post this to TikTok..."). The skill reads
`buffer-adapter.md` and routes TikTok through Buffer. There is no sandbox on
this backend, so the agent will show you the exact caption + media + timing for
a yes before creating anything.

## Troubleshooting

| Symptom | Cause |
|---|---|
| `not set: MIHO_R2_...` from r2-publish.py | Step 2 not done — `.env` missing, in the wrong folder, or a value left blank |
| `mcp__buffer__*` tools missing | Step 1 not done, or the server was registered under a different name |
| Buffer error mentioning limits | Free-plan queue cap (10 per channel) or 3,000 requests/30 days — free up slots or upgrade |
| Post created but media missing when it publishes | The media URL expired or wasn't public. Only use r2-publish.py URLs (≤30 days out) or durable public hosting — never Drive/Dropbox links |
| Credentials rejected on upload | The key values or endpoint were mistyped — re-check with Howard; he can also revoke/reissue the token |
