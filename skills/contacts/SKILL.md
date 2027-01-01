---
description: Use when the user's request involves Google Contacts - looking up a person by name or email, creating contacts, searching the address book, or enriching email addresses with contact metadata. Triggers on contact, person, address book, who is X.
last-validated: 2026-08-28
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
