# Adapter: buffer (TikTok only)

The backend for **TikTok**. Every other platform stays on `woopsocial-adapter.md`.
This is the only file in the skill that references Buffer; `SKILL.md` stays
backend-neutral.

Why TikTok is separate: posting TikTok through the general-purpose schedulers
(WoopSocial, Zernio) has failed the same way on both — a fallback to the TikTok
Creator Inbox where the video loses its caption. Buffer publishes TikTok directly.

Everything here runs through **Buffer's official MCP server** (`mcp.buffer.com/mcp`,
registered locally under the name `buffer`, so tools appear as `mcp__buffer__*`).
One-time setup — connecting the MCP and saving the R2 keys to this skill's `.env` —
lives in `SETUP-buffer.md`. If the MCP tools are missing, or the upload script
complains that credentials are not set, stop and run that setup first.

## Model

`Buffer account → Organization → Channels`. A channel is one connected social
account (here: the TikTok account). Channel ids come from `list_channels`.

**Media is never uploaded to Buffer.** Buffer fetches media from a public URL at
the moment the post *publishes* — which for a queued or scheduled post is days
after creation. An expiring or login-walled link (presigned URL, Google Drive
share link, localhost) works at creation and then fails silently on publish day.
Verb 3 exists to solve exactly this.

## Verb 1 — resolve_targets()

`mcp__buffer__list_channels` → connected channels with id, service, and name.
Pick the TikTok channel. If more than one TikTok channel exists, ask — never guess.

## Verb 2 — required_fields(platform, postType)

TikTok through Buffer needs **media plus a caption**, nothing else. Optional
extras (video title, thumbnail frame offset, AI-generated disclosure) exist —
read `mcp__buffer__create_post`'s input schema for what the tool accepts rather
than assuming, and use `mcp__buffer__introspect_schema` if a TikTok-specific
field isn't surfaced by the tool.

Caption limits (TikTok clips silently past these — refuse rather than truncate):
- video caption: 2200 characters
- photo-post caption: 90 characters

**The AI-generated disclosure flag is an attestation, not a preference.** Never
batch it into a defaults confirmation and never default it on or off — set it
only after the user has seen the final content and said yes to that specifically.
If unset, omit the field entirely.

## Verb 3 — upload_media(filePath)

```bash
uv run <plugin>/skills/social-post/scripts/r2-publish.py <file>
```

Prints a stable public URL on stdout. That URL is the media handle — pass it in
`create_post`'s assets. Properties that matter:

- The URL is public and never expires on its own, but the object **auto-deletes
  after 30 days**. Refuse to schedule a post more than 30 days out — Buffer
  would fetch a dead URL on publish day and fail silently.
- If the user hands you media already hosted at a durable public HTTPS URL, you
  may pass it directly and skip the upload — but nothing checks that URL's
  lifetime; a Drive/Dropbox share link or presigned URL is never acceptable.

## Verb 4 — publish({text, mediaHandles, targets, mode, scheduledFor?})

`mcp__buffer__create_post` with the channel id, caption text, and the media URL
in assets. Mode mapping (confirm exact argument names against the tool's schema
— do not guess):

| skill mode | Buffer behaviour |
|---|---|
| publish-now | share immediately ("shareNow") |
| schedule-for-later | custom scheduled time ("customScheduled") — UTC ISO-8601 |
| draft | saved as a draft |
| *(none given)* | add to queue — next free slot in the channel's posting schedule |

There is **no sandbox channel and no dry-run** on this backend. Before calling
`create_post`, echo the exact caption, media URL, channel, and mode to the user
for a yes. If the MCP tool can't express something, `mcp__buffer__execute_mutation`
is the escape hatch — introspect the schema first, and treat it as the sharp
knife it is (it has full account access).

A refusal from Buffer comes back as an error with Buffer's own message — never
report success on an error.

## Verb 5 — confirm(postId, mode)

`mcp__buffer__get_post` with the returned post id.

- **publish-now** — "shared now" means *queued for immediate send by Buffer's
  worker*, not already live. Poll `get_post` until the status leaves the pending
  state (~60–90s budget), then report.
- **schedule-for-later** — the returned due time is the confirmation. Echo it.
  You cannot watch it go live; say so.
- **draft** — confirm the draft exists, stop.

## Not available on this backend

Reading or replying to TikTok comments — Buffer's API can't; that's a manual
action in the Buffer or TikTok app. The one comment-adjacent thing available at
creation time is setting a post's first comment. Analytics exist behind the
GraphQL API but Buffer labels post metrics experimental; surface numbers with
that caveat if asked.

## Plan limits that bite

- Buffer **Free**: 3 channels, **10 scheduled posts per channel at a time**
  (slots free up as posts go out), 3,000 API requests per 30 days. Fine for
  light use; a fuller queue needs Essentials (~$5/channel/month, unlimited
  scheduling). If a `create_post` fails with a limit error, this is why.
