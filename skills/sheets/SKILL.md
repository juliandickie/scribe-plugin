---
description: Use when the user's request involves Google Sheets - reading cell values, writing data, appending rows, working with ranges in A1 notation, formulas, formatting, or creating new spreadsheets. Triggers on spreadsheet, sheet, rows, columns, cells, range, formula, csv data.
last-validated: 2026-10-01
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
