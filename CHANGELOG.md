# Changelog

Releases before 1.3.3 are described on the [GitHub releases page](https://github.com/juliandickie/scribe-plugin/releases).

## 1.3.8 - 2027-01-02

Scribe runs `workspace-mcp` 2.12.0. Nested lists keep their levels in Google Docs, long emails are read to their end, and the Doc tab helper refuses files from sign-in folders on Windows.

### Fixed

- Windows - the Doc tab helper could read a file from a folder that holds sign-ins, such as `~/.workspace-mcp/credentials`, and put it in a Doc. The check looked for `/`, and Windows paths use `\`.
- The same helper read such a file when its folder was written another way, for example `/System/Volumes/Data/Users/...` on a Mac.

### Added

- Every pull request runs the tests on Windows, macOS and Linux.

### Upstream - workspace-mcp 2.10.2 to 2.12.0

- No tool is added, renamed or removed. The count stays at 118 across the plugin's 12 tool groups. `send_message` (Chat) no longer requires `space_id`, and every other change is an added optional parameter on 11 tools. The Google permissions are the same, so nobody signs in again.
- Gmail - **plain-text bodies are now cut at 20,000 characters on every read, as HTML ones already were** (2.11.0). The rest is read with `page_offset`. A reply-all send or draft stops when it cannot read every recipient, instead of leaving someone off (2.11.2). The HTML copy of a plain body turns web addresses into links and list lines into lists (2.12.0).
- Gmail - `group_by_thread` on `search_gmail_messages` (2.11.0) and `format: "metadata"` on `get_gmail_thread_content` (2.11.1) show conversations without their bodies.
- Gmail - a reply-all keeps people's display names, not only their addresses (2.11.1). In the HTML copy of a plain body, the signature carries Gmail's own marker, and a signature that is only an image is no longer dropped (2.11.0).
- Docs - `populate_from_markdown` keeps nested list levels (2.11.1). `inspect_doc_structure` `find_text` returns the range of each match (2.11.0). `get_doc_as_markdown` reads real checkbox states (2.11.1), and a slow export no longer holds up the comments (2.11.2). Section, header and footer changes in `batch_update_doc` honour `tab_id` (2.11.1).
- Docs - emoji no longer shift the range when text is replaced or formatted or a table header is made bold, and `insert_doc_elements` can insert lists again (2.11.0). `get_doc_as_markdown` keeps resolved comments marked as resolved, and keeps long comments and their replies together (2.11.1). `get_doc_content` no longer loses a link's address when blank text follows it (2.12.0).
- Calendar - `event_types` and `order_by` on `get_events` (2.11.0).
- Drive - `search_drive_files` accepts `>=`, `<=` and `'me' in owners` (2.11.0), and `sharedWithMe` and `starred != true` (2.11.1), as query clauses. `create_doc` and `create_spreadsheet` warn when a new file stayed in My Drive root because the Drive permission is missing (2.11.0).
- Sheets - `append` on `modify_sheet_values` adds rows with no named table (2.11.0).
- Contacts - `raw` on `get_contact`, `person` on `manage_contact`, and names in `get_contact_group` (2.11.0).
- Chat - `message_id` on `get_messages` (2.11.0), and `create_space_name`, `member_emails` and `pin` on `send_message` (2.11.1). `search_messages` reports the spaces it could not read, instead of "no messages found" (2.12.0).
- Security - `pypdf`, which reads PDFs, must be 7.2.0 or later (2.11.1). Before that version, a crafted PDF could use up the memory (CVE-2026-150310, CVE-2026-150311 and CVE-2026-150312, all medium). `uvx` installs the newest version allowed, which was 7.4.2 on 2027-01-02, so this only rules out older copies.
- Credential files are written in one step, so an interrupted save cannot leave half a file (2.11.0).
- Not adopted - the new settings `WORKSPACE_MCP_ALLOWED_RECIPIENTS`, `WORKSPACE_MCP_ALLOW_PUBLIC_SHARING` (2.12.0), `WORKSPACE_MCP_CALENDAR_MAX_SEND_UPDATES` and `WORKSPACE_MCP_GMAIL_TIMEZONE` (2.11.0), and byte-range downloads (`return_base64` with `offset` and `length`, 2.11.1). Scribe saves those files to disk. Unset, the settings change nothing.
- No effect on Scribe - service-account drafts ask for the Gmail read permission (2.12.0), Chat errors follow the server's setting that hides details (2.11.2), and the Docker image, `docutils`, the dependency lock file, the GitHub workflows, and the Gemini and Antigravity listings were updated.

### Changed

- The gmail, docs, push, workspace, calendar, drive, sheets, contacts and chat skills and `docs/services.md` teach the changes above. `thread-to-doc` reads the end of a cut email before it writes the Doc, and `follow-up-tracker` checks for replies without downloading the bodies.
- The docs skill no longer says that nested lists flatten. It now warns about the part that remains - numbered items inside a bulleted list arrive as bullets, and a list inside a blockquote arrives with none.
- The Doc tab helper's nested-list warning names the two causes that remain (a tab from an older converter, or a list inside a blockquote), and says that a rewrite also replaces edits made in the Doc since.
- The service skills named parameters that the tools do not have, for example `add_labels` for `add_label_ids` and `rows` for `values`. Those on 11 tools are corrected against the live tool list.
- The test simulator models list nesting. It ignored nesting before, so the two nested-list tests passed whatever the converter did.

### Tested

- `make test` passes under 2.12.0.
- Live on 2.12.0 with an existing sign-in. One plain-text email of 23,728 characters came back cut at 20,000, and its second page completed it. The thread and batch reads cut it too, and 2.10.2 returned it whole.
- Live on 2.12.0, in one scratch Doc - three levels of bullets and two of numbers kept their levels through `manage_doc_tab` and the helper, as a replace and as an append.
- Live, read only - `group_by_thread`, thread `metadata`, `event_types`, `order_by`, `find_text` and the Drive queries.
- Not tested live - any send or draft, the reply-all stop (checked offline on malformed headers), `append` in Sheets, the Contacts additions, and Chat.

## 1.3.7 - 2027-01-01

Scribe can find its Google sign-in on Windows.

### Fixed

- Windows - Scribe could not find its OAuth client or credentials, because `plugin.json` used `${HOME}` and Windows does not set `HOME` (issue 5). The three paths now start with `~`, which the server expands itself on every platform. macOS and Linux paths do not change.
- The setup guide no longer asks Windows users to set the three paths by hand.
- `make test` checks the paths with the pinned server's own functions, and passes on a Windows machine at GitHub with `HOME` unset. Nobody has signed in to Google through it on Windows yet.

Caution - 1.3.6 and older left a folder literally named `${HOME}` in the project folder on Windows. Do not type that name without quotes in a terminal, because the terminal reads it as your real home folder. Check that the folder holds no files, then delete it in File Explorer. If Explorer refuses, run this in Git Bash from the project folder, with the single quotes. It removes only empty folders.

```bash
rmdir -p '${HOME}/.workspace-mcp/credentials'
```

## 1.3.6 - 2026-12-15

Ships the `workspace-mcp` 2.10.2 pin to installed copies. Gmail drafts can now be listed, revised, deleted and sent, and Markdown that used to vanish inside Google Docs lists and quotes now arrives.

### Upstream - workspace-mcp 2.9.0 to 2.10.2

- No tool is renamed or removed. The tool count stays at 118 across the plugin's 12 tool groups, and every change is an added optional parameter or a new action. The release notes list no security fixes.
- Gmail - `draft_gmail_message` gains `action` `list`, `update` and `delete`, with `draft_id`, `clear_fields`, `query`, `page_size` and `page_token`. `send_gmail_message` with `draft_id` sends a reviewed draft as it stands (2.10.0).
- Docs - the Markdown converter keeps later paragraphs and code blocks inside a list item, and headings and code blocks inside a blockquote (2.10.2). Every earlier version dropped them with a success response. `get_doc_as_markdown` restarts nested numbered lists under each parent (2.10.0).
- Drive - exports keep dots in a title, so `Plan v1.2` exports as `Plan v1.2.pdf`. `get_drive_shareable_link` reads Shared Drive permissions (2.10.0), and `get_drive_file_permissions` reports permissions it cannot see as unknown (2.10.2).
- Sheets - ranges parse when a quoted tab title holds an escaped quote (2.10.1). `append_table_rows` leaves null cells empty (2.10.2).
- Calendar - times without an offset, without seconds or with fractional seconds convert correctly, and `query_freebusy` reports group expansion (2.10.2).
- Chat - `list_spaces` takes a `page_token` (2.10.0).
- Forms - responses show the respondent's email and score (2.10.1), and `get_form` keeps the "Other" choice (2.10.2).

### OAuth

- No re-consent. The Forms read tools and the Chat read tools now ask for narrower scopes, and every stored account already holds them.

### Plugin changes

- The gmail and chat skills and `docs/services.md` teach the new parameters. The docs and push skills no longer tell Claude to avoid second paragraphs in list items.

### Verified on 2026-12-15

- Offline stdio handshake of 2.9.0 and 2.10.2 with the plugin's env and 12-module tool list - 118 tools on both, three tools with new optional parameters.
- Every converter gotcha in the docs skill run through both converters. Still true on 2.10.2 - nested lists flatten, and top-level indented code and raw HTML blocks are dropped.
- `make test` passes 56 of 56 under 2.10.2.
- Live on 2.10.2 with an existing token - `manage_doc_tab` replace then append, and `doc-tab-populate --write --check` (16 of 16 blocks), into a scratch Doc. The second paragraph and the code block inside list items, and the quoted heading, all arrived.
- Live - `draft_gmail_message` `action: "list"`. Not tested live - draft update, delete and send by `draft_id`, and the Chat tools (the Google Chat API is not enabled in the maintainer's Cloud project).

## 1.3.5 - 2026-12-07

Ships the `workspace-mcp` 2.9.0 pin to installed copies (PR #10). It carries the security fixes from 2.6.0 to 2.8.0 and the 2.9.0 Send As display name fix.

### Upstream - workspace-mcp 2.5.0 to 2.9.0

- No tool is renamed or removed. The tool count stays at 118 across the plugin's 12 tool groups, and every change is an added optional parameter or a new action.
- Security - 2.6.0 refuses contact, Chat and Slides IDs that could reach another API method, matches the local file blocklist by file identity and adds the server's own credentials folder to it, and redacts OAuth codes from the HTTP access log. 2.7.0 blocks `.docker/config.json`. 2.8.0 re-checks every local file read against `ALLOWED_FILE_DIRS` after opening it, so a symlink swapped in between the check and the read can no longer reach files outside the sandbox.
- Gmail - `priority` on sends, drafts and forwards (2.6.0). Thread reads mark drafts `[DRAFT, NOT SENT]` and trashed messages `[IN TRASH]` (2.6.0). A reply with `quote_original` still goes out when the quote cannot be built (2.8.0). `search_gmail_messages` with `include_headers` adds a `Snippet` line (2.9.0). A send with `include_signature: false` looks up the Send As display name of the address it sends from (2.9.0).
- Calendar - `manage_event` gains a `move` action with `destination_calendar_id` (2.6.0), and `only_if_no_attendees` on delete, which refuses when the event has guests or is a recurring series (2.9.0).
- Docs - `write_mode: "SUGGEST"` on `modify_doc_text`, `find_and_replace_doc` and `batch_update_doc` records edits as suggestions (2.7.0). `manage_doc_tab` refuses a replace whose text renders to nothing instead of wiping the tab (2.7.1). Native dropdown chips in `batch_update_doc` and comments anchored to text through `manage_document_comment` `anchor_text` (2.8.0). `get_doc_as_markdown` marks pending suggestions `{++ ++}` and `{-- --}` (2.8.0). Comment lists say when they stopped at `max_comments` (2.9.0).
- Sheets - `read_sheet_values` `include_validation` (2.6.0), `modify_sheet_values` `file_path` for a local CSV or TSV (2.7.0) and non-string cell values (2.9.0), and `list_spreadsheets` leaves out trashed files (2.9.0).
- Contacts - `search_contacts` `source: "other"` (2.7.0) and `manage_contact` `set_photo` and `delete_photo` (2.8.0).
- Drive - `get_drive_file_download_url` `return_base64` (2.9.0).
- Not adopted - the new `WORKSPACE_MCP_SERVER_INSTRUCTIONS` (2.7.0) and `WORKSPACE_MCP_ALWAYS_LOAD_TOOLS` (2.7.1) settings, and the HTTP-only listener changes in 2.6.0, 2.8.0 and 2.9.0. Scribe runs over stdio.

### OAuth

- 2.7.0 adds `contacts.other.readonly` to the Contacts scopes. Only `search_contacts` with `source: "other"` needs it, so every other tool keeps working without re-consent. None of the stored accounts had the scope on 2026-12-07. Run `start_google_auth` for an account before its first `"other"` search.

### Plugin changes

- The gmail, calendar, sheets, docs, contacts and drive skills and `docs/services.md` teach the new parameters, and the converter gotchas in the docs and push skills are re-checked offline on 2.9.0.
- `doc-tab-populate` refuses a `--write` whose text renders to nothing (raw HTML or indented code only), as `manage_doc_tab` does from 2.7.1, instead of wiping the tab.

### Verified on 2026-12-07

- Offline stdio handshake of 2.5.0 and 2.9.0 with the plugin's env and 12-module tool list - 118 tools on both, none added or removed, 13 tools with new optional parameters.
- `make test` passes 56 of 56 under 2.9.0.
- Live on 2.9.0 with an existing token, no re-consent. Test A, sent the way the maintainer's weekly stack review sends (HTML, `include_signature: false`, no `from_email`), went out From the bare login address, because that identity has no display name of its own. So the 2.9.0 fix does not change that call. Test B, the same call plus `from_email` set to the account's default alias, went out From `Name <alias>`.
- Test C closes the check left open after the 2.5.0 bump. A plain-text draft with an attachment was saved as `multipart/mixed` holding a `multipart/alternative` (text/plain and text/html, one unwrapped paragraph) plus the attachment. The draft is still in the Drafts folder.
- After the release, the same day - a live push through `manage_doc_tab` (replace, then append) and a live `doc-tab-populate --write --check` and `--append --check` into a scratch Doc all passed. The table came out as one native table, the emoji heading kept its style alone, the append started its own paragraph, and the nested list came out flat as expected. Both refused a file holding only raw HTML and left the tab unchanged. This closes the item open since the 2.2.0 bump.

## 1.3.4 - 2026-11-17

Ships the `workspace-mcp` 2.5.0 pin to installed copies. The pin merged to main in PR #9 on 2026-11-17 at plugin version 1.3.3.

### Upstream - workspace-mcp 2.2.0 to 2.5.0

- Breaking - 2.4.0 removes `create_calendar`; call `manage_calendar` with `action: "create"` (same parameters, same output). 2.5.0 removes Slides `get_page` and the `include_speaker_notes`, `include_geometry` and `include_styles` flags; `get_presentation` now reads by `action` (`deck`, `page`, `markup`, `layouts`). 2.5.0 needs Python 3.11 or later.
- 2.3.0 caps `get_drive_file_content` at 40,000 characters per call, with `offset` and `full_content` to read on, and returns `read_sheet_values` as tab-separated rows numbered by sheet row.
- 2.4.1 gives plain-text Gmail drafts and sends with attachments an HTML alternative, so the hard wrap on send is fixed upstream, and Gmail web links open the right account in a multi-account browser.
- Added - `manage_calendar` sharing actions, `heading` reads on the Docs content tools, `shortcut_target_id` on `create_drive_file`, `destination_spreadsheet_id` on `create_sheet`, `source_range` and `paste_type` on `modify_sheet_values`, `insert_date` smart chips in `batch_update_doc`, Chat member listing and paging, Gmail body paging and link listing, `this_and_following` on `manage_event`.
- OAuth scopes are unchanged from 2.2.0, so no re-consent.
- The calendar, slides, drive, docs, sheets, chat and gmail skills and `docs/services.md` are updated for the renamed tools and new parameters.

## 1.3.3 - 2026-10-27

This release ships the `workspace-mcp` 2.2.0 pin to installed copies. The pin merged to main in PR #6 at plugin version 1.3.2, and Claude Code only updates an installed plugin when its version changes, so 1.3.2 installs kept running 1.26.1. Nothing else changes in the plugin.

### Upstream - workspace-mcp 1.26.1 to 2.2.0

- 2.0.0 moves the server to FastMCP 4 and MCP Python SDK v2. Upstream says no tool migration is needed.
- 2.1.0 lets `draft_gmail_message` save a forward as a draft (`forward_message_id`), and restores the 60 second Google API timeout that 2.0 had halved.
- 2.1.1 never retries an ambiguous Gmail send. A timeout or dropped connection now returns an error that says to check Sent, instead of risking a second copy.
- 2.1.2 builds Gmail sends, drafts, replies and forwards the way Gmail web does (MIME layout, quoted reply trail, forwarded-message block). It rejects a `from_email` that is not a Send As identity, and an entity-escaped HTML body. It also renders Markdown tables as real Docs tables in `populate_from_markdown` (our upstream PR #929).
- 2.2.0 adds reply-all for Gmail sends and drafts. Replies sent without a subject now inherit the thread's subject, and the `Re:` prefix no longer piles up behind `[list]` or ticket tags.
- No version up to and including 2.2.1 has a tool to edit, delete or send an existing Gmail draft. Both draft paths in `gmail/gmail_tools.py` call `drafts().create` only (checked in the 2.2.0 and 2.2.1 source). To change a draft, create a new one and delete the old one in Gmail.

### Tool changes that touch Scribe's skills

- Removed in 2.2.0 - `get_page_thumbnail` (Slides, replaced by `render_page_to_image`, which returns the slide as image content) and `debug_docs_runtime_info` (Docs). PR #6 already updated the slides and docs skills and `docs/services.md`.
- Removed in 1.29 - 11 per-operation Apps Script tools, replaced by action-based tools (`get_script_project` with `action`, `manage_script_project`, `manage_script_content`, `manage_script_version`, `manage_script_trigger`, `get_script_version`, `list_script_deployments`, `get_script_activity`). No Scribe skill named the old tools.
- `insert_smart_chips` was added in 1.29 and removed in 1.30, where `modify_sheet_values` took over with `chips`. It was never in a Scribe pin, and no skill names it.
- Added - `manage_named_range` (Sheets, 1.28) and `render_page_to_image` (Slides, 2.2.0).
- The tool count goes from 123 to 119 across the plugin's 12 tool groups.

### OAuth

- Chat now asks for `chat.memberships.readonly` (1.27.1). An account authorised on 1.26.1 must run `start_google_auth` again before the Chat tools work. Other services keep working without re-consent.

### Verified on 2026-10-27

- `workspace-mcp@2.2.0` started over stdio with the plugin's own env and `--tools` list.
- `tools/list` returned 119 tools, including every Gmail, Drive and Docs tool the skills name.
- One read-only call, `search_gmail_messages` with `page_size` 1 on an authorised account, returned a result. No write calls were made.
- Not yet run - a live push into a scratch Doc and a live `doc-tab-populate --write --check`, which need a person at the OAuth consent screen.
