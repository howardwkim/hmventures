# Adapter: buffer

A full publishing backend, covering every platform Buffer supports: Bluesky,
Facebook, Google Business Profile, Instagram, LinkedIn, Mastodon, Pinterest,
Threads, TikTok, X and YouTube.

This is the only file in the skill that references Buffer; `SKILL.md` stays
backend-neutral. `woopsocial-adapter.md` is the other backend — see "Which
adapter" in `SKILL.md` for how a target picks one.

Everything here runs through **Buffer's official MCP server**
(`https://mcp.buffer.com/mcp`, registered locally under the name `buffer`, so its
tools appear as `mcp__buffer__*`). One-time setup lives in `SETUP-buffer.md`,
which ships in this folder. If the `mcp__buffer__*` tools are missing, or the
upload script says credentials are not set, stop and do that setup first.

## Model

`Buffer account → Organization → Channels`. A channel is one connected social
account. Channel ids come from `list_channels`. Unlike woopsocial, there is no
project grouping — any set of channels can go in one post.

**Media is never uploaded to Buffer.** Buffer fetches media from a public URL at
the moment the post *publishes* — which for a queued or scheduled post is days
after it was created. A link that expires or asks for a login (a presigned URL, a
Google Drive or Dropbox share link, anything on localhost) works at creation time
and then fails silently on publish day, leaving a post with no media. Verb 3
exists to solve exactly this; don't route around it.

## Verb 1 — resolve_targets()

`mcp__buffer__list_channels` → connected channels with id, service, and name.

If two channels share one service (two Instagram accounts, say), never guess —
ask which. `mcp__buffer__get_channel` has the detail if a name is ambiguous.

## Verb 2 — required_fields(platform, postType)

Buffer normalizes most of this: a caption plus media is enough for most
platforms. Rather than assume per-platform requirements, **read the input schema
of `mcp__buffer__create_post`** and fill what it asks for. For a platform-specific
field the tool doesn't surface, `mcp__buffer__introspect_schema` shows the
underlying GraphQL type.

Known specifics worth carrying:

- **TikTok** — caption limit 2200 characters for video, 90 for a photo post.
  TikTok clips silently past those, so refuse rather than truncate.
- **YouTube** — needs a title and a privacy setting.
- **Pinterest** — needs a board.
- **AI-generated content disclosure** (where a platform offers it) is an
  **attestation, not a preference**. Never batch it into a defaults confirmation
  and never default it either way — set it only after the user has seen the final
  content and said yes to that specifically. Otherwise omit the field.

## Verb 3 — upload_media(filePath)

```bash
uv run <plugin>/skills/social-post/scripts/r2-publish.py <file>
```

Prints a stable public URL on stdout; pass it in `create_post`'s assets. Two
properties that matter:

- The URL is public and doesn't expire on its own, but **the file is deleted
  after 30 days**. Refuse to schedule a post more than 30 days out — Buffer would
  fetch a dead URL on publish day and the post would go out without its media.
- If the user supplies media already hosted at a durable public HTTPS URL, you
  may pass that directly and skip the upload. Nothing checks its lifetime, and a
  share link or presigned URL is never acceptable.

## Verb 4 — publish({text, mediaHandles, targets, mode, scheduledFor?})

`mcp__buffer__create_post` with the channel ids, caption text, and any media URLs
in assets. Mode mapping — confirm the exact argument names against the tool's
schema rather than guessing:

| skill mode | Buffer behaviour |
|---|---|
| publish-now | share immediately |
| schedule-for-later | custom scheduled time, UTC ISO-8601 |
| draft | saved as a draft |
| *(none given)* | add to queue — the channel's next free posting slot |

**There is no sandbox and no dry-run on this backend.** Compensate: before
calling `create_post`, echo the exact caption, media URL, channels and timing back
to the user and get a yes.

`mcp__buffer__execute_mutation` is the escape hatch when the typed tool can't
express something. Introspect the schema first, and treat it carefully — the
token behind it has full account access.

A refusal comes back as an error carrying Buffer's own message. Never report
success on an error.

## Verb 5 — confirm(postId, mode)

`mcp__buffer__get_post` with the returned post id.

- **publish-now** — "share now" means *handed to Buffer's publishing worker*, not
  already live. Poll `get_post` until the status leaves the pending state (~60–90s
  budget), then report per channel.
- **schedule-for-later** — the returned due time is the confirmation. Echo it, and
  say plainly that you cannot watch it go live.
- **draft** — confirm the draft exists, stop.

## Not available on this backend

Reading or replying to comments — Buffer's API can't do it; that's manual in the
Buffer or TikTok/Instagram app. Setting a post's **first comment** at creation
time does work.

Post analytics exist behind the GraphQL API, but Buffer labels post metrics
experimental. If asked for numbers, surface that caveat with them.

## Plan limits that surface as errors

Buffer bills **per channel**. Free covers 3 channels and holds 10 scheduled posts
per channel at a time (slots free as posts go out), with 3,000 API requests per 30
days. Essentials (~$5/channel/month) lifts the scheduling cap. A `create_post`
that fails citing limits is almost always this — say so rather than retrying.
