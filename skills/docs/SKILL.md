---
description: Use when the user's request involves Google Docs - reading or updating document content, working with specific tabs, filling a tab from a markdown file, batch updates, find-and-replace, headers/footers, or document structure. Triggers on Google Doc, document, doc tab, tab structure, tab URL, sync markdown to a doc, find and replace, doc URL.
last-validated: 2027-01-01
allowed-tools:
  - Bash(${CLAUDE_PLUGIN_ROOT}/scripts/doc-tab-populate *)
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
