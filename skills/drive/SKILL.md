---
description: Use when the user's request involves Google Drive - folders, files, file uploads, file sharing, permissions, public access checks, or any Drive content operation. Triggers on Drive, folder, file, upload, share, permissions, Drive URL, file ID.
last-validated: 2027-01-01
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

Get a reference to a Drive file's contents for a follow-up action.

Parameters: `file_id`, `user_google_email`, `return_base64` (optional, workspace-mcp 2.9.0).

`return_base64: true` also returns the file inline as base64, up to the server's inline size limit. It is for clients that cannot reach the server's path or URL. Scribe runs over stdio on the same machine, so read the saved path instead and keep large files out of the context.

Two follow-ups it enables -

- Attach the file - feed the returned reference into a gmail attachment or a `create_drive_file` `fileUrl`. The send and draft tools name this tool explicitly. No staging.

- Read it locally - in the stdio deployment Scribe uses, the call saves the file into the managed attachments directory and returns that path, so it can be read from disk. An HTTP-transport deployment returns a download URL instead.

See "File and attachment handling" in `workspace/SKILL.md` for how this fits the cross-tool file-reference model.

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
