---
description: Use when the user's request involves Google Calendar - reading events, creating meetings, checking availability, managing focus time or out-of-office, listing calendars, or any scheduling operation. Triggers on calendar, event, meeting, schedule, availability, free/busy, OOO, focus time.
last-validated: 2027-01-01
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
