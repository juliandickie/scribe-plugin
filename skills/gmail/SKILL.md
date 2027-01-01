---
description: Use when the user's request involves Gmail - reading emails, searching threads, sending or drafting messages, managing labels, batch label modifications, or any inbox operation. Triggers on words like email, inbox, message, thread, label, draft, send, reply, forward, archive.
last-validated: 2027-01-01
---

# Scribe - Gmail

Enables Claude to read, search, draft, send, and organise Gmail messages and threads through the workspace-mcp server.

## When to use

Use this skill when the user's request involves -

- Reading or searching emails by sender, subject, date, label, or content

- Drafting, sending, or scheduling email replies and new messages

- Managing labels, applying or removing labels in bulk

- Filtering or organising the inbox

- Reading attachments from a message

## MCP tool reference

The following tools are exposed by workspace-mcp for Gmail. Pass `user_google_email` on every call (see workspace/SKILL.md for account selection rules).

### search_gmail_messages

Search Gmail with Gmail query syntax (`from:`, `subject:`, `is:unread`, etc.).

Parameters:

- `query` - Gmail search query string

- `user_google_email` - account to search

- `page_size` (optional, default 10) and `page_token` - how many results to return, and the token for the next page

- `include_headers` (optional) - adds Subject, From, and Date to each result row, so triage does not need a second content call. From workspace-mcp 2.9.0 it also adds Gmail's preview text as a `Snippet` line per result. Default output is unchanged when omitted.

- `group_by_thread` (optional, workspace-mcp 2.11.0) - one result per conversation instead of one per message, with the thread ID, preview and link. `page_size` and `page_token` then count conversations. Add `include_headers: true` for each conversation's message count, subject, last sender, last date, last message ID and labels. Drafts, spam and trash are skipped, unless the conversation holds nothing else, but their labels still show. Use it for triage and for "who replied last", where one busy thread would otherwise fill the page.

Returns: list of message metadata (id, thread_id, subject, snippet, from, date).

### get_gmail_message_content

Fetch one message by ID.

**A long email is cut at 20,000 characters.** The text then stops at `[Content truncated...]` and the end of the email is missing. Links or attachments may still be listed after that marker. From workspace-mcp 2.11.0 this applies to plain-text emails too, not only HTML ones. When you see that marker, read the rest before you summarise, quote, reply or save the email: call this tool again with `page_offset: 20000` and the same `body_format` and `include_links`, and follow `next_offset` until `complete` is true. One page is not enough for an email over 40,000 characters. Paging does not cover a `body_format: raw` read, or an email attached to this one (the marker is then inside its `ATTACHED MESSAGE` block). For both, pass `full: true` with `body_format: raw` and read the saved file.

Parameters:

- `message_id`

- `user_google_email`

- `full` (optional) - return the complete message with no truncation limit. In the stdio deployment Scribe uses, a large body is saved to the attachments directory and the file path returned. Works with all `body_format` values including `raw` (byte-exact `.eml`).

- `page_offset` and `page_size` (optional, workspace-mcp 2.3.0) - read a long body in pages of up to 20,000 characters. Start at 0 for the whole body, or at 20000 to carry on exactly where a cut read stopped, and follow `next_offset` until `complete`. Each page is JSON with the text in `body`, plus `total_chars` and `body_sha256`. Pass that hash back as `expected_sha256` to reject the page if the body changed since the previous read

- `include_links` (optional) - with `body_format: text`, append a LINKS section listing the http(s) URLs the text rendering drops; also on the thread and batch reads

- `include_headers` (optional) - set false to omit the Subject, From, To and Date summary

Returns: message body (text or HTML, cut at 20,000 characters unless you page or pass `full`), headers, attachment metadata.

### get_gmail_messages_content_batch

Batch fetch multiple messages.

Parameters:

- `message_ids[]` - array of IDs

- `user_google_email`

Returns: parallel results array with success/failure per ID. Each body is cut at 20,000 characters, as on `get_gmail_message_content`.

### get_gmail_thread_content

Fetch all messages in a thread.

Parameters:

- `thread_id`

- `user_google_email`

- `format` (optional, workspace-mcp 2.11.2) - `"metadata"` lists each message's ID, subject, sender, recipients, dates, labels and preview without the bodies. Use it to see who wrote last, or to pick which messages to read. The default is `"full"`

Returns: ordered list of messages in the thread. Each body is cut at 20,000 characters. When a message shows `[Content truncated...]`, read the rest with `get_gmail_message_content`, from `page_offset: 20000` until `complete` is true. A full thread read does not show the ID you need for that (its `Message-ID` header is a different thing). Get it from `get_gmail_thread_content` with `format: "metadata"`, on the `Message ID` line. From workspace-mcp 2.6.0 a draft's header is marked `[DRAFT, NOT SENT]` and a trashed message's `[IN TRASH]` (also in the batch read), so a deleted draft no longer reads like a sent reply.

### get_gmail_threads_content_batch

Batch fetch multiple threads by IDs. Each message body is cut at 20,000 characters, as on `get_gmail_thread_content`.

To find threads, use `search_gmail_messages` with `group_by_thread: true`, then call `get_gmail_thread_content` or this tool for the IDs you care about.

### get_gmail_attachment_content

Download attachment content.

Parameters:

- `message_id`

- `attachment_id`

- `user_google_email`

Returns: attachment bytes or saved-to-disk reference.

### send_gmail_message

Send a new message, reply, or forward. For a plain new message pass `to`, `subject`, `body`, `user_google_email`. The schema no longer hard-requires `to`/`subject`/`body` because replies and forwards can derive them - still treat them as required for a plain send.

Key optional params (the live tool schema carries the full list and defaults; these are the ones that change behaviour) -

- `body_format` - `plain` (default) or `html`. **Use `html` for any email a person reads.** `plain` sends `text/plain`, whose line breaks are fixed at about 70 characters when it is sent, so it cannot reflow on a phone, and a signature added on send (WiseStamp) arrives broken with it. Wrap each paragraph in `<p>`, never entity-escape the tags, and read the draft back raw to check `Content-Type: text/html` (dev-docs/2026-08-11-gmail-draft-plaintext-hard-wraps.md). workspace-mcp 2.4.1 gives plain-text drafts and sends with attachments the same HTML alternative as attachment-free plain messages, so the ~76 character hard wrap on send is fixed upstream, but `html` stays the rule - WiseStamp and the reader's client still need real paragraphs. From workspace-mcp 2.1.2 an entity-escaped HTML body (`&lt;p&gt;...`) is rejected before sending. From workspace-mcp 2.12.0 the HTML copy of a `plain` body turns bare web addresses into links, and runs of `- ` or `1. ` lines into lists. Other Markdown such as `**bold**` arrives as typed. The tool's own description now says to prefer `plain`. Keep to `html` anyway. Nobody has tested a 2.12.0 `plain` email with a signature added on send.

- `cc`, `bcc` - additional recipients.

- `from_email` plus `from_name` - send from a configured Gmail Send As alias (set up under Settings > Accounts > Send mail as). `from_name` sets the display name, producing a `Name <email>` From header. From workspace-mcp 2.1.2 an address that is not one of the account's Send As identities fails with the accepted addresses listed; earlier versions sent from the default address without saying so.

- `subject` - from workspace-mcp 2.2.0 a reply with `thread_id` and no `subject` inherits the parent's subject, adding `Re:` only if it is absent.

- No retry on an ambiguous send - from workspace-mcp 2.1.1 a send or forward that times out, drops or gets a 5xx is not retried; the error says the message may already be delivered. Check the Sent folder before sending again, or the recipient gets two copies.

- `include_signature` - defaults true and appends the Gmail signature. Set false when the body already carries its own sign-off, otherwise the message gets a double signature. From workspace-mcp 2.9.0 a send with `include_signature: false` looks up the Send As display name of the address it sends from; earlier versions sent From the bare address. Without `from_email` that address is the login (`user_google_email`), not Gmail's default Send As alias, so a login with no display name of its own still goes out bare. Seen live on 2026-12-07 - adding `from_email` set to the default alias turned the bare login address into `Name <alias>`. Pass `from_email` whenever an automated send must come from the alias with its name.

- `priority` - `"high"`, `"normal"` (default) or `"low"` (workspace-mcp 2.6.0). High and low set the Importance, X-Priority and Priority headers that Outlook, Apple Mail and Thunderbird flag; Gmail ignores them. Normal adds no header. Also on drafts and forwards.

- `attachments` - see the Attachments subsection below.

- `thread_id`, `in_reply_to`, `references`, `quote_original` - reply threading. `quote_original` requires `thread_id`. Given only `thread_id`, the reply targets the latest non-draft, non-trash message in the thread. From workspace-mcp 2.8.0 a reply with `quote_original: true` still goes out when the quote cannot be built, and the result says why the quote was left out. `quote_original` stays off by default.

- `reply_all` - derive recipients from the thread (your own address and Send As alias excluded). With `reply_all`, `to` becomes optional. From workspace-mcp 2.11.2 the send or draft stops with an error when the tool cannot read every recipient of the original, instead of leaving someone off. Then nothing was sent or saved. Work out the list yourself and pass it without `reply_all`: the sender (Reply-To when there is one, otherwise From) goes in `to`, everyone else on the original's To and Cc goes in `cc`, and the user's own addresses are left out. If one is unclear, ask the user who should get the reply.

- `forward_message_id` plus `include_forwarded_attachments` - forward an existing message, attachments included.

### draft_gmail_message

Create a draft. Same surface as `send_gmail_message`. `to` is optional for a draft (you can save a recipient-less draft); for a plain send, still supply it. This is the default for any reply you are not explicitly told to send. Drafted replies attach to their thread and appear inline in the original conversation.

From workspace-mcp 2.10.0 `action` covers the rest of a draft's life -

- `action: "list"` - drafts with their Draft IDs. Filter with a Gmail `query`, page with `page_size` and `page_token`.
- `action: "update"` with `draft_id` - revises the draft in place and keeps every field you do not pass. `clear_fields` empties fields, for example `["cc"]`. Pass `body` only to replace the whole body.
- `action: "delete"` with `draft_id` - permanent, it skips Trash. Ask the user first.

To send a reviewed draft exactly as it stands, call `send_gmail_message` with `draft_id` and no content or address arguments. Like any send, only when the user says to.

### Attachments (send and draft)

`attachments` is a list; each item is one of three shapes. Pick by where the file already is -

- Already in Drive or on an email - pass `{"url": "<mcp-url>"}` using the URL returned by `get_drive_file_download_url` or `get_gmail_attachment_content`. No local staging needed.

- A genuinely-local file (for example on the Desktop) - pass `{"path": "<file>"}`. The `path` mode is the only one bound by the `ALLOWED_FILE_DIRS` sandbox, so the file must already live in `~/.workspace-mcp/attachments` or a configured allowed dir. See "File and attachment handling" in `workspace/SKILL.md` for the map and `push/SKILL.md` for the staging decision tree.

- Bytes already in memory - pass `{"content": "<base64>", "filename": "<name>"}` (standard base64, not urlsafe).

- An inline image to embed in an HTML body - add a `content_id` key to the attachment and reference it from the `body` (with `body_format: html`) as `cid:<content_id>` inside an `<img>` tag. Needs workspace-mcp 1.21.1 or newer.

Optional `mime_type` per item is auto-detected if omitted.

### modify_gmail_message_labels

Apply or remove labels on a single message.

Parameters:

- `message_id`

- `add_label_ids[]`

- `remove_label_ids[]`

- `user_google_email`

### batch_modify_gmail_message_labels

Bulk label changes across many messages in one call. Optional `verify` re-reads the messages afterwards and reports what Gmail actually changed rather than echoing the request (Gmail silently no-ops some label changes).

### list_gmail_labels

List available labels (system + user). Optional `prefix`, `compact`, and `include_system` filter the label tree - on label-heavy accounts a prefix filter cuts the response from tens of KB to under one.

### manage_gmail_label

Create, update, or delete labels.

### list_gmail_filters

List current Gmail filters.

### manage_gmail_filter

Create or delete filters.

## Common patterns

### Find recent unread from a sender

1. `search_gmail_messages` with `query="from:sender@x.com is:unread newer_than:7d"`.

2. For each result, `get_gmail_thread_content` to read the full thread.

### Draft a reply

1. `get_gmail_message_content` to read the original message.

2. `draft_gmail_message` with `to`/`subject`/`body` derived from context, `body_format: html` and `<p>` paragraphs. Always draft, never send unprompted unless the user explicitly says "send."

### Bulk archive read promotions

1. `search_gmail_messages` with `query="label:promotions is:read"`, collect IDs.

2. `batch_modify_gmail_message_labels` with `remove_label_ids=["INBOX"]`.

## Gotchas

- Gmail query syntax is its own DSL. Use `is:unread`, `from:`, `to:`, `subject:`, `newer_than:7d`, `has:attachment`. Don't try SQL-style or natural language; it won't work.

- Label IDs and label names are different. `INBOX` is a system label; user labels have format `Label_XXXX`. `list_gmail_labels` shows both.

- Sending requires `gmail:send` scope. If you see permission errors on send/draft, the user authenticated with a narrower scope set - they need to re-run `start_google_auth` with `gmail` service.

- Batch operations return per-item success/failure. Always check the response for partial failures before reporting success.

- Long emails are cut at 20,000 characters on every read tool (message, thread and both batch reads). Look for `[Content truncated...]` before you treat an email as read, and page through the rest with `page_offset` until `complete` is true.

- Email body is plain text unless you pass `body_format: html` - the tool does not detect HTML from the content. A plain-text body is hard-wrapped at about 70 characters on send, and the stored draft still looks clean, so only the raw MIME shows it. Fixed upstream in workspace-mcp 2.4.1 for plain bodies with attachments; keep `html` anyway. Default to `html` for correspondence.

- Attachments have three modes (url / path / content). Only `path` hits the `ALLOWED_FILE_DIRS` sandbox. For a file already in Drive or on an email, pass its `url` from `get_drive_file_download_url` / `get_gmail_attachment_content` and skip staging entirely.

## Account selection

Pass `user_google_email` on every call. The full account selection logic lives in `skills/workspace/SKILL.md` under "Multi-account routing." Quick reference:

- Explicit user mention - use it

- Multi-account intent ("both inboxes," "all accounts") - auto-loop

- Client context - check profile.md or Contacts

- Single authenticated account - use it

- Ambiguous + multiple accounts - prompt once

## Cross-service handoff

When a request spans services, this skill's role ends after the Gmail operation. The orchestration layer in workspace/SKILL.md handles chaining to other services (e.g. saving an email to a Doc, attaching a thread context to a Sheet row).

## Source

This skill wraps `workspace-mcp` tools for Gmail. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.
