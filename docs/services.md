# Scribe Services Reference

Detailed reference for the 10 service skills in Scribe v1.0. Each section enumerates the MCP tools available for that service, their parameter shapes, common patterns, and gotchas.

For shorter prose loaded into Claude at runtime, see the individual `skills/<service>/SKILL.md` files.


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

Send a new message, reply, or forward.

Parameters:

- `to`, `subject`, `body` - pass all three for a plain send (the schema no longer hard-requires them because replies and forwards can derive them)

- `cc`, `bcc` (optional)

- `thread_id`, `in_reply_to`, `references`, `quote_original` - reply threading; given only `thread_id`, the reply targets the latest non-draft, non-trash message in the thread. From workspace-mcp 2.8.0 a reply with `quote_original: true` still goes out when the quote cannot be built, and the result says why

- `priority` - `"high"`, `"normal"` (default) or `"low"` (workspace-mcp 2.6.0); high and low set the Importance and X-Priority headers that Outlook, Apple Mail and Thunderbird flag, and Gmail ignores them. Also on drafts and forwards

- `include_signature` - from workspace-mcp 2.9.0 a send with `include_signature: false` looks up the Send As display name of the address it sends from (earlier versions sent From the bare address). Without `from_email` that address is the login, not the default alias, so pass `from_email` to send as the alias with its name

- `reply_all` - derive recipients from the thread (your own address and Send As alias excluded); with it, `to` becomes optional. From workspace-mcp 2.11.2 the send or draft stops with an error when the tool cannot read every recipient of the original, instead of leaving someone off. Then nothing was sent or saved. Work out the list yourself and pass it without `reply_all`: the sender (Reply-To when there is one, otherwise From) goes in `to`, everyone else on the original's To and Cc goes in `cc`, and the user's own addresses are left out. If one is unclear, ask the user who should get the reply

- `forward_message_id` plus `include_forwarded_attachments` - forward an existing message, attachments included

- `user_google_email`

The gmail service skill documents the full optional surface (body_format, Send As aliases, signatures, attachments).

### draft_gmail_message

Create a draft. Same parameter shape as send, except `to` is optional for a draft.

From workspace-mcp 2.10.0 `action` covers the rest of a draft's life -

- `action: "list"` - drafts with their Draft IDs. Filter with a Gmail `query`, page with `page_size` and `page_token`.
- `action: "update"` with `draft_id` - revises the draft in place and keeps every field you do not pass. `clear_fields` empties fields, for example `["cc"]`. Pass `body` only to replace the whole body.
- `action: "delete"` with `draft_id` - permanent, it skips Trash. Ask the user first.

To send a reviewed draft exactly as it stands, call `send_gmail_message` with `draft_id` and no content or address arguments. Like any send, only when the user says to.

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

2. `draft_gmail_message` with `to`/`subject`/`body` derived from context. Always draft, never send unprompted unless the user explicitly says "send."

### Bulk archive read promotions

1. `search_gmail_messages` with `query="label:promotions is:read"`, collect IDs.

2. `batch_modify_gmail_message_labels` with `remove_label_ids=["INBOX"]`.

## Gotchas

- Gmail query syntax is its own DSL. Use `is:unread`, `from:`, `to:`, `subject:`, `newer_than:7d`, `has:attachment`. Don't try SQL-style or natural language; it won't work.

- Label IDs and label names are different. `INBOX` is a system label; user labels have format `Label_XXXX`. `list_gmail_labels` shows both.

- Sending requires `gmail:send` scope. If you see permission errors on send/draft, the user authenticated with a narrower scope set - they need to re-run `start_google_auth` with `gmail` service.

- Batch operations return per-item success/failure. Always check the response for partial failures before reporting success.

- Long emails are cut at 20,000 characters on every read tool (message, thread and both batch reads). Look for `[Content truncated...]` before you treat an email as read, and page through the rest with `page_offset` until `complete` is true.

- Email body can be plain text or HTML. Detect by content; the tool accepts either via `body` param.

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

---


# Scribe - Calendar

Enables Claude to read, create, update, and reason about Google Calendar events across one or more authenticated accounts.

## When to use

Use this skill when the user's request involves -

- Reading today's, upcoming, or past calendar events

- Creating new events or meetings

- Checking free/busy across attendees

- Managing focus time blocks or out-of-office responder

- Listing or describing calendars the user has access to

## MCP tool reference

The following tools are exposed by workspace-mcp for Calendar. Pass `user_google_email` on every call.

### get_events

List events from a calendar.

Parameters:

- `calendar_id` - use `"primary"` for the user's main calendar

- `time_min`, `time_max` - RFC 3339 datetimes with timezone

- `max_results` (optional)

- `single_events` (optional) - view recurring events as individual occurrences instead of a collapsed series. Handles exceptions, cancellations, and series that started in the past.

- `event_types` (optional, workspace-mcp 2.11.0) - return only these types: `"default"`, `"birthday"`, `"focusTime"`, `"fromGmail"`, `"outOfOffice"`, `"workingLocation"`. Pass `["default"]` for ordinary meetings without birthdays, working locations and events Gmail added. Pass `["outOfOffice"]` for time away only

- `order_by` (optional, workspace-mcp 2.11.0) - `"startTime"` (the default while `single_events` is true, and refused when it is false) or `"updated"`, which lists the least recently changed event first

- `user_google_email`

Returns: list of event metadata (id, summary, start, end, attendees, location, description). Start and end boundaries are annotated with the offset-local weekday, and all-day ends are marked exclusive.

### manage_event

Create, update, delete, move or RSVP to an event.

Parameters:

- `action` - `"create"`, `"update"`, `"delete"`, `"move"` (workspace-mcp 2.6.0), or `"rsvp"`

- `event_id` - required for update, delete, move, and rsvp

- `destination_calendar_id` - required for `move`. The event moves to this calendar, which becomes its organizer. Only default events can be moved, and the account needs access to both calendars.

- `only_if_no_attendees` - `delete` only (workspace-mcp 2.9.0). Refuses the delete when the event has guests besides the calendar it is deleted from, or is a recurring series, checked against the current event on the server. Pass it whenever a delete should never touch a meeting with other people in it.

- Event fields: `summary`, `start_time`, `end_time`, `attendees`, `description`, `location`, `timezone`, etc. `start_timezone` and `end_timezone` allow different IANA zones per boundary (flights, cross-timezone calls).

- Conferencing: `conference_provider` plus `conference_uri` (and optional `conference_passcode`, `conference_id`) attach a Zoom, Webex, or Teams meeting; a raw `conference_data` block gives full control. Native Google Meet remains the default behaviour.

- `response` - for `rsvp` action only: `"accepted"`, `"declined"`, `"tentative"`, `"needsAction"`

- `send_updates` - `"all"`, `"externalOnly"`, or `"none"` to control notification emails. Defaults to `"all"`, and to `"none"` for `move`

- `this_and_following` - on `update` of one instance of a recurring event, applies the change to that instance and every later one (the original series ends before it and a new series starts there); earlier instances are kept. Default false. Added in workspace-mcp 2.5.0

- `calendar_id` (defaults to `"primary"`)

- `user_google_email`

Note: `manage_event` does NOT support a `"read"` action. To read a specific event by ID, use `get_events` with `event_id=<id>` instead.

### query_freebusy

Check availability across calendars.

Parameters:

- `time_min`, `time_max`

- `calendar_ids[]`

- `user_google_email`

Returns: busy intervals per calendar (NOT free intervals - compute free = window minus busy).

### list_calendars

Enumerate calendars the user can read.

Parameters:

- `user_google_email`

### manage_calendar

Create a secondary calendar or manage who a calendar is shared with. Replaced `create_calendar` in workspace-mcp 2.4.0 - `manage_calendar` with `action: "create"` takes the same `summary` and `description` and returns the same output.

Parameters:

- `action` - `"create"` (uses `summary`, `description`, `timezone`), `"list_sharing"` (uses `calendar_id`, `page_token`), `"share"` (uses `calendar_id`, `role`, `scope_type`, `scope_value`, `send_notifications`), `"update_sharing"` (uses `calendar_id`, `rule_id`, `role`, `send_notifications`) or `"unshare"` (uses `calendar_id`, `rule_id`)

- `role` - `"freeBusyReader"`, `"reader"`, `"writerWithoutPrivateAccess"`, `"writer"`, `"owner"` or `"none"`

- `scope_type` - `"user"` (default), `"group"`, `"domain"` or `"default"` (public); `scope_value` is the email address or domain name

- `send_notifications` - email the grantee on share and update_sharing, default true

- `user_google_email`

### manage_focus_time

Read or manage focus time blocks.

Parameters:

- `action`

- `start_time`, `end_time`

- `user_google_email`

### manage_out_of_office

Read or set OOO auto-reply.

## Common patterns

### Today's agenda

1. `get_events` with `calendar_id="primary"`, `time_min=<today 00:00>`, `time_max=<today 23:59>` in the user's timezone.

### Schedule a meeting respecting availability

1. `query_freebusy` with attendees' calendars to find a free slot.

2. `manage_event` `action="create"` with attendees, summary, time selected from the free slots.

### Multi-account day view

1. Enumerate authenticated accounts by scanning `~/.workspace-mcp/credentials/*.json` filenames (see workspace/SKILL.md "Enumerating authenticated accounts").

2. Per account, `get_events` for the day.

3. Merge results sorted by start time.

## Gotchas

- All event times use RFC 3339 with timezone (e.g. `2026-05-15T09:00:00+10:00` for Brisbane). The server does NOT auto-handle naive datetimes - always pass timezone.

- `calendar_id="primary"` is the user's main calendar. Other calendars need their full ID; get them via `list_calendars`.

- Recurring events return one entry per occurrence within the time range, not one master entry.

- `query_freebusy` returns busy intervals, not free intervals. Compute free = window minus busy.

- Attendees added in `manage_event` get an automatic invite email by default. To control this, pass `send_updates` - `"all"` (default), `"externalOnly"` (only external attendees notified), or `"none"` (no emails sent). Useful when batch-creating internal-only events or syncing existing schedules.

## Account selection

Pass `user_google_email` on every call. The full account selection logic lives in `skills/workspace/SKILL.md` under "Multi-account routing." Quick reference:

- Explicit user mention - use it

- Multi-account intent ("both inboxes," "all accounts") - auto-loop

- Client context - check profile.md or Contacts

- Single authenticated account - use it

- Ambiguous + multiple accounts - prompt once

## Cross-service handoff

When a request spans services (e.g. building a meeting prep doc), this skill's role ends after the calendar operation. The orchestration layer in workspace/SKILL.md handles chaining to Gmail, Docs, etc.

## Source

This skill wraps `workspace-mcp` tools for Calendar. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Docs

Enables Claude to read, write, and structure Google Docs - including the tabbed document model and high-fidelity markdown-to-Docs writing.

## When to use

Use this skill when the user's request involves -

- Reading the content of a specific Google Doc (full or single tab)

- Pushing markdown content into a Doc or a specific tab

- Performing find-and-replace operations across a Doc

- Inspecting tab structure or managing tabs (create, rename, delete, populate)

- Updating headers, footers, or paragraph styles

## MCP tool reference

The following tools are exposed by workspace-mcp for Docs. Pass `user_google_email` on every call.

### get_doc_content

Read full doc text, or one section of it.

Parameters: `document_id`, `user_google_email`, optional `heading` and `heading_level` (workspace-mcp 2.4.0) - pass the text of a body heading (case-insensitive, it must match exactly one; `heading_level` 1 to 6 narrows the match) to get that heading and everything under it up to the next heading of equal or shallower level. Native Google Docs only; `tab_id` is required when the doc has several tabs.

### get_doc_as_markdown

Read doc as markdown, or one section of it.

Parameters: `document_id`, `user_google_email`, optional `heading` and `heading_level` as on `get_doc_content`.

From workspace-mcp 2.8.0, with `suggestions_view_mode` `"SUGGESTIONS_INLINE"` (the default for an account with edit access) pending suggestions come back marked `{++inserted++}` and `{--deleted--}` under a one-line legend, and suggested formatting is shown as if accepted. Strip the marks before reusing the text, or read with `"PREVIEW_SUGGESTIONS_ACCEPTED"` or `"PREVIEW_WITHOUT_SUGGESTIONS"` for clean text.

### inspect_doc_structure

Enumerate tabs, headings, structure.

Parameters: `document_id`, `user_google_email`, optional `tab_id`, `detailed`, `find_text`. Returns: tab list with IDs and titles, heading hierarchy.

`find_text` (workspace-mcp 2.11.0) adds `text_matches`, the start and end index of each place a phrase occurs in the tab's body and table cells. The search is case-sensitive and stays within one paragraph. The count is exact, and up to 50 matches are listed. Use it to get a range to format, restyle or delete, instead of working out offsets by hand. The indexes stay right after an emoji (checked live 2027-01-01). An edit moves every index after it, so search again after each edit, or work from the last match back to the first.

Without `tab_id` it reports the FIRST tab's statistics (including up to 100 `empty_paragraph_ranges`) alongside the `tabs` list. When you only need tab ids and titles, call it with no `tab_id` and `detailed=false` and read only `tabs`; from the shell, the helper's `--list-tabs` prints just the ids, titles and tab URLs (see "Populate a tab from a file" below).

### manage_doc_tab

Create, rename, delete, or populate_from_markdown a tab.

Parameters:

- `action` - `"create"`, `"rename"`, `"delete"`, `"populate_from_markdown"`

- `document_id`

- `tab_id` - required for actions other than create

- `title` - for create/rename

- `markdown_text` - for populate_from_markdown

- `index` - tab position for create

- `replace_existing` (boolean) - for populate_from_markdown; true wipes the tab before writing. From workspace-mcp 2.7.1, when `markdown_text` has text but renders to nothing (for example only a raw HTML block), the tool refuses and leaves the tab unchanged instead of wiping it

- `user_google_email`

`markdown_text` is inline only, so the whole tab passes through the session's context. For content that already sits in a file, use the helper below instead.

The `create` result carries the new `tab_id` but its `link` is the plain Doc URL. A tab's shareable URL is the Doc URL plus `?tab=<tab id>`, for example `https://docs.google.com/document/d/<doc id>/edit?tab=t.abc123`. Build it yourself whenever a tab link goes into a task, an email or a report.

### create_doc

Create a new doc.

Parameters: `title`, optional `content` (plain text), optional `folder_id` (the Drive folder to create it in), `user_google_email`. Without `folder_id` the Doc lands in My Drive root.

The new Doc has a single tab titled "Tab 1" (`t.0`). If the Doc will hold named tabs, rename it with `manage_doc_tab rename` rather than leaving "Tab 1" in place.

### import_to_google_doc

Convert and import a local file into a new Google Doc.

Parameters:

- `file_name` (required) - name of the new Doc (any extension is ignored)

- `file_path` - sandbox-bound (see push/SKILL.md); or `file_url` (http/https), or inline `content`

- `source_format` - `"md"`, `"txt"`, `"html"`, `"docx"`, `"odt"`, `"rtf"` (auto-detected from the file name when omitted)

- `folder_id` (optional, defaults to `root`)

- `user_google_email`

Like `create_doc`, the imported Doc arrives with a single tab titled "Tab 1". Rename it when the Doc is meant to carry named tabs.

### batch_update_doc

Apply multiple operations in one atomic call.

Parameters: `document_id`, `operations[]`, `user_google_email`, `write_mode`.

`write_mode` (workspace-mcp 2.7.0) is `"EDIT"` (default, changes land directly) or `"SUGGEST"`, which records every operation as a suggested edit that collaborators accept or reject. Use `SUGGEST` when changing someone else's Doc. The Docs API rejects some operations in suggest mode (named ranges, tab changes), and a suggestion batch that Docs fails to save is reported as an error. `modify_doc_text` and `find_and_replace_doc` take the same `write_mode`.

`create_dropdown_definition` (workspace-mcp 2.8.0) creates a reusable set of native dropdown options (`title`, `options` with `display_value` and optional `text_color` and `background_color`) and returns the definition and option IDs. `insert_dropdown` places a dropdown chip from a `dropdown_definition_id`, with an optional `selected_option_id` (the first option otherwise); placement works like `insert_date`. Use them for status columns such as To do, In review, Done.

`insert_date` (workspace-mcp 2.4.2) inserts a date smart chip, with an optional date or time format and timezone; placement works like `insert_person`. Each `find_replace` now reports `Replaced N occurrence(s)`, including 0 when nothing matched.

### find_and_replace_doc

Replace text occurrences.

Parameters: `document_id`, `find_text`, `replace_text`, `tab_id` (optional), `match_case` (optional), `write_mode` (optional, `"EDIT"` or `"SUGGEST"`, see `batch_update_doc`), `user_google_email`.

### modify_doc_text

Direct text modifications at specific positions. Takes `write_mode` (`"EDIT"` or `"SUGGEST"`, workspace-mcp 2.7.0) like `batch_update_doc`.

### insert_doc_elements

Insert structural elements (headings, lists, etc.).

### insert_doc_image

Insert an image into the doc.

### create_table_with_data

Create a table populated from a 2D array. Optional `header_rows` pins the leading N rows so they repeat after every page break. Reports PARTIAL SUCCESS (with the effective index) when the table is created but a follow-up styling step does not fully apply - check the response, not just the absence of an error.

### update_paragraph_style

Apply paragraph styling. Supports per-edge border control via `border_edges`, `border_color`, `border_width`, `border_dash`, and `border_padding`.

### update_doc_headers_footers

Manage headers and footers.

### manage_document_comment

Create, reply to, resolve, update or delete comments on a doc. From workspace-mcp 2.8.0, `create` takes `anchor_text` (literal text inside one paragraph that occurs exactly once in the tab, table cells included) and attaches the comment to that text in the margin, as the Docs editor does. Without it the comment is document-level. `tab_id` picks the tab to search (the first tab by default).

### list_document_comments

List comments on a doc. From workspace-mcp 2.9.0 the result says when it stopped at `max_comments` ("the first N comments"), so a capped list no longer reads as complete. Raise `max_comments` when it says so.

### export_doc_to_pdf

Export to PDF.

### debug_table_structure

Diagnostics for a table's cell structure. Pass `tab_id` for a table outside the first tab (2.1.2 on; before that it silently read the first tab). `debug_docs_runtime_info` was removed in 2.2.0.

## Populate a tab from a file - the helper

Scribe ships `scripts/doc-tab-populate`, which fills an EXISTING tab from a markdown file on disk. It runs the server's own converter on the file and sends exactly the requests `populate_from_markdown` sends (verified structurally identical on 1.26.1; on 2.2.0 a replace still matches, and an append goes through the server's own `build_markdown_insert_requests`), so the text never passes through the session's context and nothing is retyped. It also reads the tab back and checks it.

Use it when -

- the markdown already sits in a file larger than about 8 KB, or

- you are syncing more than one Doc or tab in the session, or

- the content must land verbatim (a render, a generated report, anything a person wrote).

Keep inline `populate_from_markdown` for small content you are composing in the conversation.

Run it with Bash. The wrapper picks the workspace-mcp version the plugin pins, via uvx, so it needs no setup beyond an authenticated account. The docs and push skills pre-approve it in their `allowed-tools`, so it runs without a permission prompt while either skill is active - write the path exactly as below, unquoted, so the command matches that rule -

```bash
${CLAUDE_PLUGIN_ROOT}/scripts/doc-tab-populate --account <email> --doc <doc id> --list-tabs
${CLAUDE_PLUGIN_ROOT}/scripts/doc-tab-populate --account <email> --doc <doc id> --tab <tab id> --file <path.md>
${CLAUDE_PLUGIN_ROOT}/scripts/doc-tab-populate --account <email> --doc <doc id> --tab <tab id> --file <path.md> --write --check
```

If that path does not resolve, find the installed copy with `ls -d ~/.claude/plugins/cache/*/scribe/*/scripts/doc-tab-populate` and use the one for the installed Scribe version. On Windows call `uvx --from workspace-mcp==<pinned version> python <plugin>/scripts/doc-tab-populate.py` with the same arguments.

- No mode flag is a dry run (reads the Doc, confirms the tab, prints the request count). `--write` replaces the tab (`replace_existing=true`), `--append` adds after the existing content (`replace_existing=false`), `--list-tabs` prints tab ids, titles and URLs.

- Every write is followed by the read-back check, and `--check` runs it alone. It confirms every text block of the file is in the tab, in order (after an `--append`, only in the appended part), and prints the tab URL. It checks TEXT, not layout - it also prints `WARN` lines for flattened tables, flattened nested lists and, under a converter older than 2.1.2, emoji, and `--strict` turns those into exit 3.

- Exit codes - 0 all text landed, 1 text missing (listed), 2 error and nothing written, 3 a `WARN` under `--strict`, 4 a write was sent but its outcome is unknown or the read-back failed. On 4, run `--check` before anything else and never re-run an `--append` blindly.

- Built-in refusals - a file with no text (it would blank the tab; `--allow-empty` overrides), a `--write` whose text renders to nothing (raw HTML or indented code only, which `manage_doc_tab` also refuses from 2.7.1), a file with emoji or other characters outside the Basic Multilingual Plane, but only under a converter older than 2.1.2 (see Gotchas; `--allow-astral` overrides), and a write under a workspace-mcp other than the pinned one. The write carries the Doc's revision id, so a Doc edited between the read and the write fails loudly instead of being cleared at stale offsets. An `--append` follows the server's own paragraph-break and bullet rule (see Gotchas).

- The file can live anywhere readable (a repo, a render folder); unlike `import_to_google_doc`, the helper does not require `~/.workspace-mcp/attachments`. Pass `--sandbox` to apply that restriction anyway. Secret locations (the credentials folder, `.env`, `.ssh` and similar) are always refused.

### Replace a tab's content from a file, keeping the old version

1. `manage_doc_tab create` with a title and `index` - note the new `tab_id`.

2. Helper with `--write --check` into the new tab. Fix anything the check reports before going on.

3. If a `WARN - tables flattened` line appears, run the table repair pass (Gotchas) on the new tab.

4. `manage_doc_tab rename` the original tab (for example to "Archive - original") if the user is replacing it, and hand back the new tab's URL.

To overwrite a tab in place instead, skip step 1 and point `--tab` at the existing tab id.

## Common patterns

### Update a specific tab from markdown

1. `inspect_doc_structure` to find tab_id by title.

2. Content in a file and larger than about 8 KB, or more than one Doc in the sync - the helper with `--write --check` (above). Otherwise `manage_doc_tab` with `action="populate_from_markdown"`, `replace_existing=true`.

3. Verify - the helper's `--check` against the source file is the standard read-back, whichever path wrote the tab. Report the push complete only on a clean check.

### Create a new tab and populate it

1. `manage_doc_tab` with `action="create"`, `index`, `title` - response contains the new `tab_id`.

2. `manage_doc_tab` again with `action="populate_from_markdown"`, the new `tab_id`, and the markdown content - or, when the content is in a file, the helper with `--write --check`.

### Bulk find/replace

- Use `find_and_replace_doc` once per term, OR `batch_update_doc` with multiple find/replace requests for atomic application.

## Gotchas

- Docs use a tab structure now. A doc without explicit tabs has a single default tab; tab_id is still needed for `manage_doc_tab` calls.

- `inspect_doc_structure` is the source of truth for tab IDs - don't guess.

- `import_to_google_doc` uses the sandbox at `~/.workspace-mcp/attachments`. Files outside fail. See push/SKILL.md for the auto-copy decision tree.

- `populate_from_markdown` with `replace_existing=true` wipes the tab before writing. With false it appends.

- `batch_update_doc` is atomic - if any operation fails, none are applied. Use for invariant-critical updates.

- Tables - `populate_from_markdown` renders GFM tables as native Doc tables from workspace-mcp 2.1.2 (upstream PR #929), the same as `import_to_google_doc`. On the pinned 2.12.0 each table arrives as a real table (checked live through `manage_doc_tab` and the helper on 2027-01-01). A list straight after a table sits against the table's bottom border with no gap (seen live 2026-12-07). Every version through 2.1.0 flattened each table to a single paragraph of raw pipe text while still returning success. Because that failure was silent, keep checking after a populate of table-bearing markdown - the helper's check counts native tables against the source and prints `WARN - tables flattened` on a mismatch, and without the helper run detailed `inspect_doc_structure` on the tab and check two things - the table count matches the source markdown, and no paragraph text starts with `| `. If a table flattened, run the repair pass - working bottom-up so indexes stay valid, for each pipe-text table replace the range `[start_index, end_index - 1]` with a single space via `modify_doc_text`, then `create_table_with_data` at `start_index + 1` with the 2D array parsed from the source markdown (always pass `tab_id`), then re-inspect to confirm table count matches and zero pipe paragraphs remain. Procedure proven 7-for-7 on 2026-07-13. Full history in `docs/issues/populate-from-markdown-table-rendering.md`.

- Nested lists - fixed in workspace-mcp 2.11.1, which keeps every level (up to nine) on `populate_from_markdown`. Checked live on 2.12.0 (2027-01-01) with three levels of bullets and two of numbers, as a replace and as an append, through `manage_doc_tab` and the helper. Earlier versions put every item at the top level with a success response, so a tab filled before then may still be flat, and the helper's check prints `WARN - nested lists flattened` for it. A rewrite fixes it but replaces everything in the tab, later edits by people included, and the check does not report those edits. So ask the user first, or fill a new tab and keep the old one ("Replace a tab's content from a file" above). A list inside a blockquote still arrives with no bullets or numbers at all on 2.12.0. Only a nested one gives the `WARN`, so a flat one is lost with a clean check. Take the list out of the quote.

- Mixed nested lists lose their numbers - each list takes one style from its outermost level, so numbered items inside a bulleted list arrive as indented bullets, and bulleted items inside a numbered list take letters (the first half seen live on 2.12.0, 2027-01-01, with a success response and no `WARN`). When the numbers matter, make the outer list numbered too (the inner items then show a, b, c), or write the number into the item's text.

- Silent drops - two markdown constructs vanish on `populate_from_markdown` with a success response, confirmed live on 1.26.1 and still dropped on the pinned 2.12.0 (converter checked offline 2027-01-01). Top-level indented (four-space) code blocks, and raw HTML blocks such as `<div>...</div>`. Use fenced code blocks and avoid raw HTML. The helper's read-back check lists any such text as missing. Fixed in workspace-mcp 2.10.2 - later paragraphs and code blocks inside a list item, and headings and code blocks inside a blockquote, which every earlier version dropped.

- Emoji - fixed in workspace-mcp 2.1.2, which counts offsets in UTF-16 code units as Google Docs does (on the pinned 2.12.0 an emoji heading gets the right style range, checked live 2027-01-01). On 2.1.0 and earlier, any character outside the Basic Multilingual Plane (emoji, some symbols) made the offsets drift by one per character, so each later paragraph inherited the previous paragraph's style and inline bold, italic and links shifted - live on 1.26.1 (2026-10-01), one emoji in an H1 turned every later paragraph into an H1, with a success response. On an older pin, strip emoji first or use `import_to_google_doc` for a new Doc. The helper refuses such files (unless `--allow-astral`) only under a converter older than 2.1.2.

- Append after a non-empty last paragraph - fixed in workspace-mcp 2.1.2. `populate_from_markdown` with `replace_existing=false` now opens a new paragraph when the tab's last paragraph has text, and stops the first appended paragraph inheriting a bullet from a last list item. On 2.1.0 and earlier the first appended paragraph joined the last one ("...last lineFirst appended line", confirmed live on 1.26.1); on such a pin, first add a newline at the end of the tab (`modify_doc_text` with `end_of_segment=true` and `text="\n"`). The helper's `--append` follows the server's rule on 2.1.2 and later, and inserts the break itself on older converters.

- Markdown's single newline is a soft break, so consecutive lines collapse into one paragraph in the Doc even though they look line-per-line in the source. For a real bulleted or numbered list, use a consistent marker (`- ` or `1. `) with a blank line before and after the list; tight items then render as real Doc bullets. For separate plain paragraphs (no bullets), put a blank line between each line. Do not force content into a list just to stop the collapse - separate paragraphs only need the blank line. A single paragraph where several lines were expected means a soft-break collapse.

## Account selection

Pass `user_google_email` on every call. The full account selection logic lives in `skills/workspace/SKILL.md` under "Multi-account routing."

## Cross-service handoff

When a request spans services (e.g. saving an email thread to a doc), this skill's role ends after the docs operation. The orchestration layer handles chaining to Gmail, Drive, etc.

## Source

This skill wraps `workspace-mcp` tools for Google Docs. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Drive

Enables Claude to read, organise, share, and upload files in Google Drive - including folder structure management and permission controls.

## When to use

Use this skill when the user's request involves -

- Creating, copying, moving, or listing files and folders

- Uploading files from the local sandbox

- Sharing files with specific people or making them public

- Checking file permissions or public-access status

- Searching Drive by name, type, owner, or content

## MCP tool reference

The following tools are exposed by workspace-mcp for Drive. Pass `user_google_email` on every call.

### search_drive_files

Search by query.

Parameters:

- `query` - Drive query syntax like `name contains 'X' and mimeType = 'application/vnd.google-apps.folder'`. From workspace-mcp 2.11.2 `>=`, `<=`, `'me' in owners` (also `writers` and `readers`), `sharedWithMe` and `starred != true` work as query clauses. Earlier versions searched for a query made only of these as literal text, and found nothing or the wrong files

- `user_google_email`

- `include_trashed` (optional) - trashed files are excluded by default (matching the Drive web UI); pass true to include them. An explicit `trashed` clause in your own query still wins.

- `corpora`, `drive_id`, `include_items_from_all_drives` (optional) - Shared Drive items are already included by default (`include_items_from_all_drives` defaults to true), so a plain query finds Docs in Shared Drives without `corpora`. Pass `drive_id` to search one Shared Drive only.

### list_drive_items

List contents of a folder.

Parameters: `folder_id`, `user_google_email`, optional pagination.

### list_docs_in_folder

Convenience tool to list Docs in a folder.

### get_drive_file_content

Read file content for supported types (native Docs, Sheets and Slides as text or CSV, Office files, PDFs, images). From workspace-mcp 2.3.0 a call returns at most 40,000 characters and ends with the `offset` to continue from; pass `offset` to read on, or `full_content: true` to get everything from the offset in one call. Fetched text is cached for 10 minutes, so follow-up pages skip the download.

Parameters: `user_google_email`, `user_google_email`, optional `offset`, `full_content`.

### get_drive_file_download_url

Get a download URL for a file. In the stdio deployment Scribe uses, the file is saved into the managed attachments directory and the path returned. `return_base64: true` (workspace-mcp 2.9.0) also returns the file inline as base64, for clients that cannot reach the path or URL; Scribe does not need it.

### create_drive_folder

Create a folder.

Parameters:

- `folder_name`

- `parent_folder_id` (optional, defaults to `root`; a folder inside a Shared Drive works)

- `user_google_email`

### create_drive_file

Create a Drive file from content. Accepts inline text content, a `fileUrl` reference, or inline binary via `base64_content` (with optional `base64_sha256` integrity check and `content_mime_type`) - no separate upload step needed for binary files.

`shortcut_target_id` (workspace-mcp 2.4.0) - the ID of an existing file or folder; creates a shortcut named `file_name` in `folder_id` that points to it, so the item shows up in a second folder without being copied. Not combinable with a content source, and `mime_type` may be omitted.

### copy_drive_file

Copy a file.

Parameters: `file_id`, `parent_folder_id` (optional), `new_name` (optional), `user_google_email`.

### update_drive_file

Update file metadata or content. Content updates take a `mode` of `replace` (default), `append`, or `prepend`, and keep non-Google targets (`.md`, `.txt`, `.pdf`) in their original format instead of forcing a Docs conversion. Metadata updates on a shortcut target the shortcut itself, not the underlying file.

### manage_drive_access

Share with users or groups.

Parameters:

- `file_id`

- `action` - `"grant"` to share with one person or group, `"grant_batch"` for several in `recipients`

- `share_with` - the email address, for `grant`

- `role` - `"reader"`, `"writer"`, `"commenter"`, or `"owner"`

- `send_notification` (optional boolean)

### set_drive_file_permissions

Set or modify permissions.

### get_drive_file_permissions / check_drive_file_public_access

Read permissions; check whether a file is publicly accessible.

### get_drive_shareable_link

Get a shareable URL for a file.

### import_to_google_doc

Convert and import a local file as a new Google Doc.

Parameters: `file_name` (required), `file_path` (sandbox-bound to `~/.workspace-mcp/attachments`), `source_format`, `folder_id` (optional), `user_google_email`. See `skills/push/SKILL.md` for the sandbox auto-copy decision tree.

## Common patterns

### Bootstrap a client folder

1. `create_drive_folder` for the parent.

2. 3-4 calls for subfolders (e.g. curriculum, planning, recordings).

### Find a folder by name

1. `search_drive_files` with `query="name = 'X' and mimeType = 'application/vnd.google-apps.folder'"`.

2. Take the first result.

### Share a doc for review

1. `manage_drive_access` with `email`, `role="commenter"`, `send_notification=true`.

### Audit a folder's external sharing

1. `list_drive_items` to enumerate the folder.

2. Per file, `get_drive_file_permissions`.

3. Surface any files shared externally (outside the user's primary domain).

## Gotchas

- Drive uses MIME types for file kinds. `application/vnd.google-apps.folder` is a folder; `application/vnd.google-apps.document` is a Google Doc; `application/vnd.google-apps.spreadsheet` is a Sheet; etc.

- Folder IDs and file IDs look identical from the URL. Both are random strings.

- Permission changes can take seconds to propagate; if a follow-up call fails, retry once.

- `search_drive_files` requires Drive query syntax (different from Gmail query). See https://developers.google.com/drive/api/guides/search-files.

- The Shared Drive distinction matters - files in Shared Drives have a `driveId` and different sharing semantics from My Drive files.

- An empty `search_drive_files` result is almost always the name terms, not the drive scope. `name contains` matches whole words from the start of a word, so every term must appear in the real file name - a query for 'CPD Quiz Master' finds nothing when the files are named '... - Quiz Master'. Loosen or drop terms before reaching for `corpora`. Checked 2026-10-01 on 1.26.1 - a grouped query like `(name contains 'A' or name contains 'B') and name contains 'C'` returned the same Shared Drive Docs with and without `corpora: allDrives`.

## Account selection

Pass `user_google_email` on every call. The full account selection logic lives in `skills/workspace/SKILL.md` under "Multi-account routing."

## Cross-service handoff

When a request spans services (e.g. saving email attachments to Drive), this skill's role ends after the drive operation. The orchestration layer handles chaining to Gmail, Docs, etc.

## Source

This skill wraps `workspace-mcp` tools for Google Drive. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Sheets

Enables Claude to read and write Google Sheets - ranges, individual cells, full sheets, formulas, structured data tables, and formatting.

## When to use

Use this skill when the user's request involves -

- Reading data from a specific Sheet or range

- Appending rows to a tracking sheet (using a structured table)

- Updating cells with computed values or formulas

- Creating new spreadsheets or sheets (tabs)

- Formatting cells, ranges, or applying conditional formatting

- Listing spreadsheets, sheets, or tables

## MCP tool reference

The following tools are exposed by workspace-mcp@2.12.0 for Sheets. Pass `user_google_email` on every call.

### list_spreadsheets

List spreadsheets visible to the user (paginates Drive for Sheet-type files). From workspace-mcp 2.9.0 trashed spreadsheets are left out.

### get_spreadsheet_info

Get metadata for a spreadsheet (title, sheets list with IDs, named ranges).

Parameters: `spreadsheet_id`, `user_google_email`.

### read_sheet_values

Read cell values for an A1-notated range.

Parameters: `spreadsheet_id`, `range_name` (e.g. `"Sheet1!A1:C10"`), `user_google_email`. From workspace-mcp 2.6.0, `include_validation: true` also lists the range's data validation rules (dropdowns, checkboxes, ranges, custom formulas), one range per column-wide rule. It is off by default because it costs a heavier grid-data request.

Returns: 2D array of cell values. Every row in the range is returned (no silent truncation), but open-ended or oversized ranges are clamped to 1000 rows before the request - bound the volume with an explicit `range_name` when reading large sheets.

From workspace-mcp 2.3.0 the output is tab-separated rows numbered with the sheet's own row numbers (not from 1), which cuts 14 to 21 percent of the tokens per read and keeps writes back on the right row. Anything that parsed the old shape needs the new one.

### modify_sheet_values

Write cell values for a range. Supports overwrite and append modes.

Parameters: `spreadsheet_id`, `range_name`, `values` (2D array), `user_google_email`. It overwrites `range_name` by default. `append: true` (workspace-mcp 2.11.0) adds the rows after the existing data it finds from `range_name` (for example `Sheet1!A:D`), and needs no named table. It works with `values` or `file_path` only. It inserts whole sheet rows, so cells below that data in other columns move down too. From workspace-mcp 2.4.1, `source_range` (an A1 range in the same spreadsheet, other tabs included) copies that range into the target the way the Sheets UI does, formulas shifting and formatting coming along, and the target may be just the top-left cell; `paste_type` picks what is pasted (`PASTE_NORMAL` default, `PASTE_VALUES`, `PASTE_FORMAT`, `PASTE_NO_BORDERS`, `PASTE_FORMULA`, `PASTE_DATA_VALIDATION`, `PASTE_CONDITIONAL_FORMATTING`). Use `source_range` instead of `values`, `chips` or `clear_values`. From workspace-mcp 2.7.0, `file_path` writes the rows of a local UTF-8 `.csv` or `.tsv` file, and `range_name` can then be just the top-left cell (`Sheet1!A2`). The file must sit inside `ALLOWED_FILE_DIRS` (`~/.workspace-mcp/attachments` in Scribe), the same sandbox as Drive imports. From 2.9.0 a `values` grid may hold numbers, booleans and nulls, not only strings.

### format_sheet_range

Apply formatting (font, color, borders, number formats) to a range.

### manage_conditional_formatting

Add, update, or remove conditional formatting rules.

### create_spreadsheet

Create a new spreadsheet (new file in Drive).

Parameters: `title`, optional `sheet_names` (list of tab names), optional `folder_id` (the Drive folder to create it in), `user_google_email`. Without `folder_id` it lands in My Drive root.

### create_sheet

Add a new sheet (tab) to an existing spreadsheet, or copy a tab into another spreadsheet.

Parameters: `spreadsheet_id`, `sheet_name`, `user_google_email`, optional `source_sheet_name` and `destination_spreadsheet_id` (workspace-mcp 2.4.0) - copies the tab, with its formatting and formulas, into that spreadsheet, then renames and positions it.

### manage_sheet_tab

Rename, delete, hide, unhide, or reorder an existing sheet tab. Added in workspace-mcp 1.26 (not in 1.25.2). Use `create_sheet` to add a tab and `resize_sheet_dimensions` for row and column changes; this tool acts on the tab itself.

Parameters:

- `spreadsheet_id`

- `sheet_name` - the title of the existing tab (not its numeric `gid`)

- `action` - `"rename"`, `"delete"`, `"hide"`, `"unhide"`, or `"reorder"`

- `new_name` - required for rename

- `new_index` - zero-based position, required for reorder

- `user_google_email`

`delete` removes the tab and its data, recoverable only through the spreadsheet's version history, so confirm with the user first. Tabs are addressed by title, so after a rename use the new title in later calls.

### manage_named_range

List, create, update, or delete named ranges in a spreadsheet. Added in workspace-mcp 1.29 (not in 1.26.1).

Parameters:

- `spreadsheet_id`

- `action` - `"list"`, `"create"`, `"update"`, or `"delete"`

- `name` - required for create; for update and delete it identifies the range (or pass `named_range_id`)

- `range_name` - A1 range for create (e.g. `"Sheet1!A1:D10"`)

- `new_name`, `new_range` - for update

- `user_google_email`

Formulas that use a deleted named range stop resolving, so confirm with the user before `delete`.

### list_sheet_tables

List structured tables defined within a spreadsheet (named tables, not raw data regions).

### append_table_rows

Append one or more rows to a structured table. This is the canonical pattern for tracking sheets where you want strict append semantics.

Parameters: `spreadsheet_id`, `table_id` (from `list_sheet_tables`), `values` (2D array), `user_google_email`.

### resize_sheet_dimensions

Resize rows or columns (e.g. set column widths).

### move_sheet_rows

Move rows within a sheet.

## Common patterns

### Log a support inquiry into a tracking table

1. `list_sheet_tables` (or `get_spreadsheet_info`) to confirm the target table exists.

2. `append_table_rows` with `[timestamp, sender, subject, link_to_thread, classification, status]`.

If the target sheet is not a structured table, use `modify_sheet_values` with `append: true` instead. If other columns hold data below the rows, write to the next empty row by its number, because `append` would push that data down.

### Read a config sheet

1. `read_sheet_values` with `range="Config!A1:B20"`.

2. Parse rows into key-value pairs in prose.

### Bulk update

- Prefer batched range writes via `modify_sheet_values` over per-cell calls. One write to a 10x10 range is much faster than 100 individual cell writes.

## Gotchas

- Sheets use A1 notation (`Sheet1!A1:B10`) - not R1C1. Always include the sheet name when working with a multi-sheet spreadsheet.

- Empty cells return as missing values, not empty strings. Be defensive when parsing rows - check for `None` or undefined.

- Sheet IDs (`gid` in URLs) are different from spreadsheet IDs. The spreadsheet ID is the long random string in the URL; the sheet ID is the small numeric `gid` parameter.

- `append_table_rows` requires a structured table. If the sheet is just raw data without a defined table, use `modify_sheet_values` with `append: true` (workspace-mcp 2.11.0), unless other columns hold data below it, because whole rows are inserted. The structured-table path is more robust for tracking sheets created specifically for logging.

- Date and time values are returned as serial numbers unless the column is formatted as date. Format via `format_sheet_range` or convert in prose.

## Account selection

Pass `user_google_email` on every call. See `skills/workspace/SKILL.md` "Multi-account routing" for the selection rules.

## Cross-service handoff

When a request spans services (e.g. logging an email to a sheet), this skill's role ends after the sheet operation. The orchestration layer in workspace/SKILL.md handles chaining to Gmail, Drive, etc.

## Source

This skill wraps `workspace-mcp` tools for Google Sheets. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Slides

Enables Claude to read, create, and update Google Slides presentations. All structural updates flow through `batch_update_presentation` with a list of requests (mirroring the Google Slides API's batchUpdate pattern).

## When to use

Use this skill when the user's request involves -

- Reading the content of an existing deck

- Creating new presentations from a structure or outline

- Adding or updating slides within a deck

- Modifying text on specific slides

- Getting thumbnails of specific slides

## MCP tool reference

The following tools are exposed by workspace-mcp@2.12.0 for Slides. Pass `user_google_email` on every call.

### create_presentation

Create a new presentation (new file in Drive).

Parameters: `title`, `user_google_email`. No folder parameter on the pinned 2.12.0 - it lands in My Drive root; move it with `update_drive_file`.

### get_presentation

Read a deck by `action`. Rebuilt in workspace-mcp 2.5.0 - the `include_speaker_notes`, `include_geometry` and `include_styles` flags and the separate `get_page` tool are gone; a bare call still works because `action` defaults to `"deck"`.

Parameters:

- `presentation_id`, `user_google_email`

- `action` - `"deck"` (default) lists the title, URL, revision and, per slide, its ID, title, layout, element counts and notes length, then the layouts with their placeholders, 100 slides per call (continue with `offset`); `"page"` returns every element on one slide in z-order with all text, table cells, image sources and speaker notes, no geometry or styling (start here for content); `"markup"` returns one slide, or chosen elements, as compact JSON with boxes in points, text runs and a shared styles table; `"layouts"` lists every layout grouped by master (continue with `after`)

- `page_id` - the slide object ID from `"deck"`; required for `"page"` and `"markup"`

- `offset` - for `"deck"`, the first slide index to list, from the note at the end of the previous call

- `after` - for `"layouts"`, a slide ID or `"start"`, listing only the layouts a slide inserted there can use

- `targets` - for `"markup"`, element IDs to return instead of the whole slide, plus `"notes"` for the speaker notes (the notes shape ID lets notes be replaced or appended through `batch_update_presentation`)

### batch_update_presentation

The workhorse mutation tool. Accepts a list of update requests. All slide creation, deletion, text edits, image inserts, layout changes go through this.

Parameters:

- `presentation_id`

- `requests[]` - list of update request objects. Each follows the Google Slides API batchUpdate shape (e.g. `{"createSlide": {...}}`, `{"insertText": {...}}`, `{"deleteObject": {...}}`).

- `user_google_email`

### render_page_to_image

Render a slide (or any page, including a notes page) to an image and return it as image content, so you can look at its layout and visuals directly. Replaced `get_page_thumbnail` in workspace-mcp 2.2.0, which returned a thumbnail URL instead of the image.

Parameters:

- `presentation_id`

- `page_object_id` - the slide's object ID (from `get_presentation`)

- `size` - `"SMALL"` (200px, layout only, text unreadable), `"MEDIUM"` (800px, the default, reads titles and body text), `"LARGE"` (1600px, for small text such as tables, chart labels and footnotes) or `"WIDTH2000_PX"` (rarely reads more than LARGE). Start at MEDIUM; LARGE costs about four times the image tokens.

- `user_google_email`

## Common patterns

### Generate a deck from an outline

1. `create_presentation` with the deck title - returns the new presentation ID and the default first slide ID.

2. `batch_update_presentation` with a request list that adds one slide per outline section. For each new slide, also include `insertText` requests to populate title and body placeholders. Batch them in one call where possible - it's atomic and faster.

### Read existing deck and summarise

1. `get_presentation` with the default `"deck"` action to list the slides, then `action: "page"` with each `page_id` whose text you need.

2. Walk the pages array; for each page surface its title and key text content as a structured summary.

### Add a slide at a specific position

1. `batch_update_presentation` with a `createSlide` request including `insertionIndex` and `slideLayoutReference`.

### Replace text on a specific slide

1. `batch_update_presentation` with a `replaceAllText` request scoped to the specific page object ID, or with `deleteText` + `insertText` requests targeting a specific element.

## Gotchas

- All structural changes flow through `batch_update_presentation`. There is NO separate `add_slide` or `update_slide_content` tool - those operations are individual request objects within a batchUpdate call.

- Layouts are template-driven. Use `slideLayoutReference` with predefined layout IDs (e.g. `TITLE_AND_BODY`, `TITLE`, `SECTION_HEADER`) when creating slides. Custom layouts have their own IDs visible in `get_presentation` output.

- `batch_update_presentation` is atomic - if any request in the list fails, none are applied. Group operations that should succeed-or-fail together.

- Slide IDs are different from indexes. The first slide is at index 0 but its object ID is a random string (or "p" prefix for default). Always use IDs from `get_presentation` rather than guessing.

- Placeholders (title, body, etc.) have their own object IDs distinct from the slide's ID. To insert text into a title placeholder, target the placeholder's object ID, not the slide ID.

## Account selection

Pass `user_google_email` on every call. See `skills/workspace/SKILL.md` for account selection rules.

## Cross-service handoff

When generating a deck from a Doc or other source, this skill handles the slide creation. The orchestration layer handles chaining to other services (e.g. reading the source Doc first).

## Source

This skill wraps `workspace-mcp` tools for Google Slides. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Contacts

Enables Claude to read, create, search, and manage Google Contacts via the People API - useful for resolving names to emails, enriching contact info, creating new contact entries, and grouping contacts.

## When to use

Use this skill when the user's request involves -

- Looking up a contact by name to find their email

- Looking up by email to find their name and other metadata

- Creating, updating, or deleting a contact entry

- Listing contacts in a specific contact group

- Bulk-managing many contacts at once

## MCP tool reference

The following tools are exposed by workspace-mcp@2.12.0 for Contacts. Pass `user_google_email` on every call. Mutations (create/update/delete) flow through `manage_contact` or `manage_contacts_batch` with action verbs.

### list_contacts

List the user's contacts.

Parameters: `user_google_email`, optional pagination, optional field mask.

### get_contact

Read a specific contact by resource name (returned from search/list as something like `people/c12345`).

Parameters: `contact_id` (`people/c12345` or just `c12345`), `user_google_email`, `raw` (optional, workspace-mcp 2.11.0). `raw: true` returns every field Google holds as JSON, such as phonetic names, events and external IDs, instead of the text summary.

### search_contacts

Search contacts by name, email, or other fields.

Parameters: `query`, `user_google_email`, `source` (optional).

`source` is `"saved"` (default) or `"other"` (workspace-mcp 2.7.0), which searches Gmail's "Other contacts", the people the account has emailed but never saved. `"other"` needs the `contacts.other.readonly` scope, which accounts authorised before 2.7.0 do not have. Run `start_google_auth` for the account again before the first `"other"` search. Saved-contact searches and every other Contacts tool keep working without it.

Returns: list of matching contacts with resource names.

### manage_contact

Create, update, or delete a single contact, or set or remove its photo - action-based interface.

Parameters:

- `action` - `"create"`, `"update"`, `"delete"`, `"set_photo"`, or `"delete_photo"` (photo actions from workspace-mcp 2.8.0)

- `contact_id` - required for every action except create

- `photo_base64` or `file_path` - the image for `set_photo`, up to 5 MiB. A `file_path` must sit inside `ALLOWED_FILE_DIRS` (`~/.workspace-mcp/attachments` in Scribe). Photo actions change only the photo, not the contact's other fields

- Contact fields, for create and update - `given_name`, `family_name`, `emails`, `phones`, `organizations`, `nicknames`, `urls`, `relations`, `user_defined`, `notes`, `address`, `birthday`. For a single value, `email`, `phone`, `organization` and `job_title` are shorter

- `person` (workspace-mcp 2.11.0) - writable fields in the shape `get_contact` returns with `raw: true`, for details the other parameters cannot hold, such as phonetic names, events and external IDs. Each field given replaces that whole field and `[]` clears it. So read the contact first, and send only the fields you change, each with its full list. In `names`, first take out `metadata`, `displayName`, `displayNameLastFirst` and `unstructuredName`, or Google may keep the old name. Read-only fields such as photos are refused, and so is a field also set through its own parameter

- `user_google_email`

### list_contact_groups

List contact groups (labels/categories).

### get_contact_group

Read a single contact group, including member contacts. From workspace-mcp 2.11.0 each member shows a name and email, not only an ID.

### manage_contact_group

Create, update, or delete a contact group.

Parameters: `action`, group fields, `user_google_email`.

### manage_contacts_batch

Apply create/update/delete to many contacts in a single batched call.

Parameters: `action`, `contacts` for create, `updates` with `field` for update (each entry with its `contact_id`, and one People API field such as `emailAddresses` per call), `contact_ids` for delete, `user_google_email`.

## Common patterns

### Resolve a name to an email

1. `search_contacts` with the name as query.

2. Inspect the results' `email_addresses` field. If multiple matches, prompt user to disambiguate.

### Enrich an email

1. `search_contacts` with the email as query (works because the API matches across fields).

2. From the matching contact, surface name, organisation, phone numbers if present.

### Create a new contact

1. `manage_contact` with `action="create"`, populated `names`, `email_addresses`, and any other fields the user provided.

2. The response includes the new contact's `resource_name`.

### Add a contact to a group

1. `manage_contact_group` (or specific membership operations exposed by upstream) - check `get_contact_group` for membership semantics in the current API surface.

## Gotchas

- The People API uses **resource names** like `people/c12345` for contact identifiers, not raw IDs. Always pass the full resource_name returned by list/search/get.

- The People API distinguishes between contacts (people you've explicitly added) and "other contacts" (people you've emailed but not added). `search_contacts` searches your saved contacts by default; `source: "other"` (workspace-mcp 2.7.0) searches the other contacts, once the account has re-run `start_google_auth` for the `contacts.other.readonly` scope.

- Workspace org contacts (directory) are separate from personal contacts. Within an org, the directory is searchable via the same People API but the result set may differ depending on org settings.

- All mutations route through `manage_contact` (or `manage_contacts_batch` for bulk). There is no separate `create_contact` or `delete_contact` tool.

## Account selection

Pass `user_google_email` on every call. Contacts are per-account - a contact saved under julian@idd is not visible to julian@pro. For cross-account lookups, loop over accounts using the credentials directory scan.

## Cross-service handoff

When resolving a contact for a downstream operation (drafting email, looking up calendar history), this skill ends after returning the contact metadata. The orchestration layer chains to Gmail, Calendar, etc.

## Source

This skill wraps `workspace-mcp` tools for Google Contacts (People API). Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Tasks

Enables Claude to read, create, and complete items in Google Tasks - the lightweight to-do system separate from external PM tools. All mutations flow through `manage_task` and `manage_task_list` with action verbs.

## When to use

Use this skill when the user's request involves -

- Reading what's on the user's Google Tasks lists

- Creating new tasks from email or doc content

- Marking tasks complete, updating, or deleting them

- Listing or managing task lists

## MCP tool reference

The following tools are exposed by workspace-mcp@2.12.0 for Tasks. Pass `user_google_email` on every call.

### list_task_lists

Enumerate the user's task lists. Returns each list's ID and title.

Parameters: `user_google_email`.

### get_task_list

Read metadata for a specific task list.

Parameters: `task_list_id`, `user_google_email`.

### manage_task_list

Create, update, or delete a task list.

Parameters:

- `action` - `"create"`, `"update"`, or `"delete"`

- `task_list_id` - required for update/delete

- `title` - required for create/update

- `user_google_email`

### list_tasks

Read tasks within a list, with filters.

Parameters:

- `task_list_id`

- `show_completed` (optional bool)

- `show_hidden` (optional bool)

- `due_min`, `due_max` (optional, RFC 3339)

- `updated_min` (optional)

- `user_google_email`

### get_task

Read a single task by ID.

Parameters: `task_list_id`, `task_id`, `user_google_email`.

### manage_task

Create, update, or delete a task - action-based interface.

Parameters:

- `action` - `"create"`, `"update"`, or `"delete"`

- `task_list_id`

- `task_id` - required for update/delete

- `title` - required for create

- `notes` (optional)

- `due` (optional, RFC 3339)

- `status` - `"needsAction"` or `"completed"` (use this to mark complete via update)

- `user_google_email`

## Common patterns

### Convert action items from a doc to tasks

1. Read the doc content (use the docs skill).

2. Parse action items from the text.

3. `list_task_lists` to find the target list. If none specified, use the user's default (first list).

4. `manage_task` with `action="create"` per item.

### Daily task surfacing

1. `list_task_lists` to find the default list.

2. `list_tasks` with `show_completed=false`, `due_max=<end of today>`.

3. Surface incomplete items due today or overdue.

### Mark a task complete

1. `manage_task` with `action="update"`, `task_id`, `status="completed"`.

## Gotchas

- Google Tasks is the simple to-do system inside Gmail/Calendar UI. Not to be confused with Google Workspace Admin API "tasks" (different surface used in admin contexts).

- All CRUD operations on tasks flow through `manage_task`. There is no separate `create_task`, `update_task`, or `delete_task` tool - the action verb selects the operation.

- Task lists are per-account.

- To mark a task complete, call `manage_task` with `action="update"` and `status="completed"`. There is no dedicated "complete" action.

- If the user uses ClickUp (or another PM system) as primary, defer task creation to that plugin per the cross-plugin composition pattern in workspace/SKILL.md. Don't double-write tasks across systems.

## Account selection

Pass `user_google_email` on every call. Tasks are per-account.

## Cross-service handoff

When converting from a Doc to tasks, this skill handles the task creation. The orchestration layer handles the doc reading.

## Source

This skill wraps `workspace-mcp` tools for Google Tasks. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Forms

Enables Claude to read responses from existing Google Forms, create new forms, and modify form structure. All form mutations flow through `batch_update_form`.

## When to use

Use this skill when the user's request involves -

- Reading responses to a specific form (single response or paginated list)

- Creating a new form

- Modifying form questions, sections, or settings

- Publishing or unpublishing a form

- Aggregating or summarising survey results

## MCP tool reference

The following tools are exposed by workspace-mcp@2.12.0 for Forms. Pass `user_google_email` on every call.

### create_form

Create a new form.

Parameters:

- `title`

- `description` (optional)

- `document_title` (optional)

- `user_google_email`

Returns: the new form's ID and edit URL. The created form starts empty; use `batch_update_form` to add questions.

### get_form

Read a form's metadata and full question structure.

Parameters: `form_id`, `user_google_email`.

### set_publish_settings

Publish or unpublish a form, control who can respond.

Parameters: `form_id`, `is_published`, `is_accepting_responses`, `user_google_email`. (The pre-1.25 `publish_as_template` and `require_authentication` fields were removed upstream; do not pass them.)

### get_form_response

Read a single response by response ID.

Parameters: `form_id`, `response_id`, `user_google_email`.

### list_form_responses

List responses for a form, with pagination.

Parameters: `form_id`, optional pagination cursor, `user_google_email`.

### batch_update_form

The workhorse mutation tool. Accepts a list of update requests (mirroring the Google Forms API's batchUpdate). All question additions, edits, deletions, and section changes flow through this.

Parameters:

- `form_id`

- `requests[]` - list of update request objects (e.g. `{"createItem": {...}}`, `{"updateItem": {...}}`, `{"deleteItem": {...}}`)

- `user_google_email`

## Common patterns

### Create a form from a spec

1. `create_form` with the title and optional description.

2. `batch_update_form` with `createItem` requests for each question, ordered.

3. (Optional) `set_publish_settings` to publish or share.

4. (Optional) Use the drive skill to share the form file for collection.

### Summarise survey responses

1. `list_form_responses` (paginate as needed) to fetch all responses.

2. Optionally `get_form` to map question IDs to question text.

3. Group answers by question, return distribution and free-text excerpts.

### Add a question to an existing form

1. `get_form` to inspect current structure and pick an insertion index.

2. `batch_update_form` with a `createItem` request including the index.

## Gotchas

- Form response data structure varies by question type. Multi-select returns arrays; grid questions return nested structures. Inspect the question type from `get_form` before parsing responses.

- All form mutations flow through `batch_update_form`. There is no separate `update_form` tool - you build a list of typed request objects.

- `batch_update_form` is atomic - if any request fails, none are applied. Group operations that should succeed-or-fail together.

- New forms default to private. Sharing requires Drive API calls (use the drive skill alongside) OR `set_publish_settings`.

- Edit URL and respond URL are different - the edit URL is returned by `create_form`; the respond URL comes from form metadata after publishing.

## Account selection

Pass `user_google_email` on every call. Forms are per-account in the owner sense, though responses can come from anyone with the respond URL.

## Cross-service handoff

When creating a form, sharing it is a Drive operation. When analysing responses, summarising into a doc or sheet is a separate service. The orchestration layer chains these.

## Source

This skill wraps `workspace-mcp` tools for Google Forms. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---


# Scribe - Chat

Enables Claude to send, read, and search messages in Google Chat spaces, plus manage reactions and attachments.

## When to use

Use this skill when the user's request involves -

- Sending a message to a Google Chat space

- Reading recent messages in a space

- Searching for messages by keyword across spaces

- Posting a workflow summary to a Chat channel

- Adding a reaction to a message

- Downloading a Chat attachment

## MCP tool reference

The following tools are exposed by workspace-mcp@2.12.0 for Google Chat. Pass `user_google_email` on every call.

### list_spaces

List Chat spaces the user is a member of.

Parameters: `user_google_email`, optional `page_size` and `page_token` (workspace-mcp 2.10.0, which returns a `Next page token` when there are more spaces), optional `space_id` (workspace-mcp 2.4.2) - pass a space (`spaces/X` or the bare ID) to list its members instead of spaces: people, apps and groups with their role and invite state.

### get_messages

Get messages from a space.

Parameters:

- `space_id` - `spaces/ABCDEF`, or the bare ID from workspace-mcp 2.4.2 (malformed IDs are rejected with a clear error)

- Optional time/cursor filters; `page_token` (workspace-mcp 2.4.0) continues from a previous response's next token with every other argument unchanged, so long spaces can be read past the first page

- `message_id` (optional, workspace-mcp 2.11.0) - the full name `spaces/X/messages/Y` of one message in `space_id`. Returns that message as JSON, cards and buttons included, and ignores the other filters

- `user_google_email`

### send_message

Send a message to a space.

Parameters:

- `message_text`

- `space_id` - required unless `create_space_name` is set

- `thread_key` (optional, to reply in a thread)

- `create_space_name` with optional `member_emails` (workspace-mcp 2.11.2) - create a new named space, add up to 49 people by email address (not groups), and post the message there. Use it without `space_id` or `thread_name`. This adds real people to a space, so confirm the name and the people with the user first

- `pin` (optional, workspace-mcp 2.11.2) - pin the message in its space

- `user_google_email`

### search_messages

Search messages by keyword across spaces the user has access to.

Parameters: `query`, optional space filter, `user_google_email`.

From workspace-mcp 2.12.0 a search across spaces says when it skipped some (`Skipped N spaces due to API errors`), and fails when it could read none. Before, both looked like "no messages found". When spaces were skipped, tell the user that the result is not complete.

### create_reaction

Add an emoji reaction to a specific message.

Parameters: `message_id`, `emoji_unicode`, `user_google_email`.

### download_chat_attachment

Download an attachment from a Chat message.

Parameters: attachment reference, `user_google_email`.

## Common patterns

### Post a workflow summary to a space

1. After a workflow completes, `send_message` to a designated space with a one-line summary and any artifact URLs.

### Read recent activity

1. `get_messages` for a space over a time window.

2. Surface as structured summary with sender, timestamp, content excerpt.

### Find a discussion by topic

1. `search_messages` with the topic as query.

2. For relevant hits, `get_messages` to read the surrounding context.

### Acknowledge a workflow result

1. After `send_message` posts a summary, `create_reaction` to add a thumbs-up so participants know action was taken.

## Gotchas

- Google Chat is the Workspace messaging product. Distinct from Slack and Microsoft Teams. If the user's team uses Slack primarily, use the Slack plugin instead per the cross-plugin composition pattern.

- Chat space IDs use the `spaces/ABCDEF` format. They are not regular email addresses or random short IDs.

- Tool names do NOT have a `chat_` prefix - just `list_spaces`, `get_messages`, `send_message`, etc. Don't try `send_chat_message` - it doesn't exist.

- Bot/app messages may be subject to additional permissions in some Workspace orgs. If `send_message` fails with a permission error, the user's org may restrict app-posted messages.

- `search_messages` searches across spaces the user has access to. If results are empty, confirm the space is one the authenticated account is a member of.

## Account selection

Pass `user_google_email` on every call. The account must be a member of the target space.

## Cross-service handoff

When posting a workflow result to Chat, this skill handles the message send. The orchestration layer composed the message content from other services.

## Source

This skill wraps `workspace-mcp` tools for Google Chat. Upstream issues go to https://github.com/taylorwilsdon/google_workspace_mcp.

---

## Cross-service patterns

These patterns chain multiple services. They mirror the orchestration logic in `skills/workspace/SKILL.md`.

### Email to Doc

Gmail (`get_gmail_thread_content`) → optional Gmail (`get_gmail_attachment_content`) → optional Drive (`create_drive_file`) → Docs (`create_doc` + `manage_doc_tab populate_from_markdown`).

### Calendar to prep Doc

Calendar (`get_events`) → Gmail (`search_gmail_messages` per attendee) → Docs (`create_doc`).

### Sheet logging

Sheets (`get_spreadsheet_info` or `list_sheet_tables` to confirm structure) → Sheets (`append_table_rows` for structured tables, or `modify_sheet_values` for raw ranges).

### Drive activity scan

Drive (`list_drive_items` + `get_drive_file_permissions`) → Docs (`list_document_comments`).

For full multi-service workflows, see `docs/workflows.md`.

## Authoring new service skills

Add a new service skill in v1.1+ by copying `docs/skill-templates/service-skill-template.md` to `skills/<service>/SKILL.md`, filling in the placeholders with the service-specific MCP tools, and adding the slug to the validation loop in `Makefile`.
