# Scribe Plugin

Context document for AI agents and contributors picking up this project in a new session. The README.md is for end users; this file is for whoever is editing the repo. Last refreshed 2027-01-01.

## What this project is

A Claude Code plugin that wraps [taylorwilsdon's `workspace-mcp`](https://github.com/taylorwilsdon/google_workspace_mcp) (Python, on PyPI). The plugin contributes -

- 31 skills (`skills/<name>/SKILL.md`) organised in a three-layer architecture (orchestration router + 10 auto-activated service skills + 14 user-invokable workflow skills + 6 existing infra skills) that teach Claude when and how to use the MCP tools.

- An MCP server declaration (`mcpServers` block in plugin.json) that uvx-pulls a pinned version of `workspace-mcp` from PyPI and pre-configures three env vars so the credential flow works out of the box.

- Documentation, install hooks, and a multi-org switching helper script.

The plugin's distinctive value is the integration polish, not the underlying MCP server's capability. The capability is upstream's. We made the install one command, the OAuth setup five minutes, and the cross-Workspace-org workflow tractable.

## Current state - as of 2027-01-02

- **Plugin version** - 1.3.8, released 2027-01-02, shipping the 2.12.0 pin (PR #16), the helper's sign-in folder fix and the Windows test run on every pull request (PR #15). 1.3.7 (2027-01-01) shipped the Windows path fix (issue 5) on the 2.10.2 pin. 1.3.6 (2026-12-15) shipped the 2.10.2 pin (PR #13), 1.3.5 (2026-12-07) shipped the 2.9.0 pin (PR #10), 1.3.4 (2026-11-17) shipped the 2.5.0 pin (PR #9), and 1.3.3 (2026-10-27) shipped the 2.2.0 pin. The outfit marketplace installs Scribe from the unpinned git URL, so whatever is on main is what new installers get, tag or no tag. But Claude Code only updates an installed copy when the `version` in `plugin.json` changes, so a pin bump needs a version bump to reach installed copies (found 2026-10-27, when PR #6 merged at 1.3.2 and installed copies kept running 1.26.1).
- **Pinned upstream version** - `workspace-mcp@2.12.0` from PyPI, bumped from 2.10.2 in PR #16 (2027-01-01) for nested lists in Docs, the reply-all stop and conversation search. Released in 1.3.8. 2.10.2 was bumped from 2.9.0 on 2026-12-15 for the Gmail draft actions and the converter fixes (earlier bumps 2.5.0 to 2.9.0 on 2026-12-07 for the 2.6.0 to 2.8.0 security fixes and the 2.9.0 Send As fix, 2.2.0 to 2.5.0 on 2026-11-16, 2.1.0 to 2.2.0 on 2026-10-26 and 1.26.1 to 2.1.0 on 2026-10-15). Needs Python 3.11 or later, which uvx resolves on its own. Stdio handshake of 2.10.2 and 2.12.0 with the plugin's env on 2027-01-01 (118 tools on both) - see "What's in the PyPI package right now"
- **Tab populate helper** - `scripts/doc-tab-populate` (since 1.3.1; pre-approved through `allowed-tools` in the docs and push skills since 1.3.2). Fills an existing Doc tab from a markdown file with the server's own converter, then reads the tab back and checks it. Taught in the docs, push and workspace skills. Retirement plan in `docs/superpowers/plans/2026-10-01-doc-tab-populate-retirement.md`
- **Distribution** - GitHub at `juliandickie/scribe-plugin`, public, MIT licensed, latest release v1.3.8 (2027-01-02)
- **Marketplace install** - `/plugin marketplace add juliandickie/scribe-plugin` then `/plugin install scribe`
- **Direct download** - `https://github.com/juliandickie/scribe-plugin/archive/refs/tags/v1.3.8.zip`
- **Skill count** - 31 (6 existing infra + 1 orchestration + 10 service + 14 workflow)
- **Tools enabled** - all 12 workspace-mcp tool groups
- **Open issues for next dev cycle** - tracked in `docs/issues/` (gitignored, local only). Most recent entry - [`populate-from-markdown-table-rendering.md`](docs/issues/populate-from-markdown-table-rendering.md) covering the GFM table rendering bug in `manage_doc_tab populate_from_markdown` plus 4 adjacent observations, captured from a multi-table Doc rebuild on the iDD LPIS social media plan. Its 2026-10-01 update adds nested-list flattening, three silent drops (indented code, raw HTML blocks, later paragraphs of a list item), emoji corrupting every later paragraph's style, and append gluing onto a non-empty last paragraph, all confirmed live on 1.26.1.

## Architecture - where this fits in the broader ecosystem

Two repositories. This plugin and the upstream MCP server it wraps.

```
┌──────────────────────────────────────────────────────────────────────┐
│ taylorwilsdon/google_workspace_mcp (UPSTREAM, PyPI as workspace-mcp)  │
│ Python MCP server. Owns Google API tool implementations.              │
│ Our PR #727 added the markdown-to-Docs writer; merged 2026-04-26.    │
│ Our umbrella issue #731 produced PR #742; merged 2026-05-01.         │
│ Pending - upstream issue #771 (configurable scopes, design phase).   │
└─────────────────────────────────────▲────────────────────────────────┘
                                      │ uvx pulls workspace-mcp@2.12.0
                                      │ from PyPI
                                      │
┌─────────────────────────────────────┴────────────────────────────────┐
│ juliandickie/scribe-plugin (THIS REPO)                                │
│ Claude Code plugin - 31 skills + manifest + hooks + docs.             │
│ Distributed via the official Claude Code plugin marketplace flow.     │
└──────────────────────────────────────────────────────────────────────┘
```

**The fork.** A third repository, `juliandickie/google_workspace_mcp`, is our fork of taylorwilsdon's repo. It exists purely as the PR vehicle for upstream contributions (GitHub allows one fork per repo per account, so it persists between contributions) - no consumer pulls from it and the install path is always PyPI. It staged PR #727 in the v1.0 era and PR #929 (markdown table rendering, 2026-07-16). To contribute, sync the fork to mirror the latest upstream, cut a feature branch off upstream main in the reference clone at `~/code/repos/taylorwilsdon/google_workspace_mcp`, push the branch to the fork, and open a single focused PR - see "How to contribute more" below.

A separate downstream consumer - `juliandickie/Documents/GitHub/ahpra-writing-research-cc` - uses workspace functionality via its own scripts. That repo has its own upstream pin and is unaffected by Scribe plugin changes; treat it as out-of-scope here.

## Repo structure

```
scribe-plugin/
├── .claude-plugin/
│   ├── plugin.json              # MCP server declaration + manifest
│   └── marketplace.json         # registry entry for /plugin marketplace add
├── skills/                      # 31 skills total (three layers)
│   # Layer 1 - Orchestration (auto-activated)
│   ├── workspace/SKILL.md       # Routing brain; multi-account, chaining patterns
│   # Layer 2 - Service skills (auto-activated, narrow descriptions)
│   ├── gmail/SKILL.md           # Gmail API operations
│   ├── calendar/SKILL.md        # Calendar API operations
│   ├── docs/SKILL.md            # Google Docs operations
│   ├── drive/SKILL.md           # Drive operations
│   ├── sheets/SKILL.md          # Sheets operations
│   ├── slides/SKILL.md          # Slides operations
│   ├── contacts/SKILL.md        # People API
│   ├── tasks/SKILL.md           # Google Tasks
│   ├── forms/SKILL.md           # Google Forms
│   ├── chat/SKILL.md            # Google Chat
│   # Layer 3 - Workflow skills (user-invoked via slash command)
│   ├── daily-briefing/SKILL.md
│   ├── inbox-triage/SKILL.md
│   ├── support-scan/SKILL.md
│   ├── meeting-prep/SKILL.md
│   ├── thread-to-doc/SKILL.md
│   ├── client-digest/SKILL.md
│   ├── weekly-wrap/SKILL.md
│   ├── follow-up-tracker/SKILL.md
│   ├── contact-onboard/SKILL.md
│   ├── doc-chase/SKILL.md
│   ├── attach-vault/SKILL.md
│   ├── event-recap/SKILL.md
│   ├── smart-reply/SKILL.md
│   ├── educator-setup/SKILL.md
│   # Infra skills (user-invoked)
│   ├── auth-init/SKILL.md       # First-run OAuth setup
│   ├── auth-add/SKILL.md        # Add another account
│   ├── auth-status/SKILL.md     # List authenticated accounts
│   ├── push/SKILL.md            # BOTH user-invoked AND auto-activated
│   ├── client-resolve/SKILL.md  # AHPRA-specific repo convention
│   └── start/SKILL.md           # Discoverability - /scribe:start
├── hooks/
│   └── post-install.sh          # Optional manual pre-install of workspace-mcp
├── scripts/
│   ├── switch.sh                # Multi-org OAuth client symlink switcher
│   ├── doc-tab-populate         # Wrapper - runs the helper under the pinned workspace-mcp via uvx
│   ├── doc-tab-populate.py      # Fill a Doc tab from a markdown file, then read it back
│   └── tests/                   # Offline unittest suite for the helper and the manifest paths (make test)
├── docs/
│   ├── multi-org-setup.md       # Cross-Workspace OAuth client setup
│   ├── workflows.md             # Full reference for the 14 workflow skills
│   ├── services.md              # Full reference for the 10 service skills
│   ├── skill-templates/         # Templates for authoring new service/workflow skills
│   ├── superpowers/             # Specs and plans for major changes
│   └── images/                  # Hero/architecture/before-after/icon assets
├── Makefile                     # help/validate/check-upstream/publish/icons targets
├── README.md                    # User-facing overview
├── CLAUDE.md                    # This file - dev context
├── LICENSE                      # MIT
└── .gitignore                   # .DS_Store
```

## Skills - the three-layer architecture

Scribe v1.0 uses a three-layer skill model.

**Layer 1 - Orchestration (auto-activated, broad description).**

- `workspace/SKILL.md` - the routing brain. Multi-account selection rules, cross-service chaining patterns, cross-plugin composition hints, setup precondition checks. Loads on every Workspace-context turn. Does NOT contain per-service tool details.

**Layer 2 - Service skills (10 auto-activated, narrow descriptions).**

- `docs/SKILL.md` - Google Docs (tabs, batch updates, find/replace, structure inspection)

- `drive/SKILL.md` - Drive (folders, files, sharing, permissions, public access)

- `gmail/SKILL.md` - Gmail (search, threads, drafts, send, labels, batch ops)

- `calendar/SKILL.md` - Calendar (events, free/busy, OOO, focus time, calendars)

- `sheets/SKILL.md` - Sheets (ranges, formulas, table creation, append rows)

- `slides/SKILL.md` - Slides (read, create, update slide content, layouts)

- `contacts/SKILL.md` - Contacts (read, create, search via People API)

- `tasks/SKILL.md` - Tasks (read, create, complete, task lists)

- `forms/SKILL.md` - Forms (read responses, create forms, analytics)

- `chat/SKILL.md` - Google Chat (send messages, read spaces)

Each service skill loads only when its specific service is in scope (description-as-trigger rule). Each contains MCP tool API details for that service.

**Layer 3 - Workflow skills (14 user-invokable, disable-model-invocation).**

User-invokable slash commands for named cross-service patterns:

- `/scribe:daily-briefing`, `/scribe:inbox-triage`, `/scribe:support-scan`

- `/scribe:meeting-prep`, `/scribe:thread-to-doc`, `/scribe:client-digest`

- `/scribe:weekly-wrap`, `/scribe:follow-up-tracker`, `/scribe:contact-onboard`

- `/scribe:doc-chase`, `/scribe:attach-vault`, `/scribe:event-recap`

- `/scribe:smart-reply`, `/scribe:educator-setup`

Each workflow skill is a complete recipe for a multi-service tool chain. See `docs/workflows.md` for detailed reference.

**Existing infra skills (6).** `auth-init`, `auth-add`, `auth-status`, `push`, `client-resolve`, `start` - `start` is the discoverability command added in 1.1.0; the rest are unchanged.

**Historical note** - the skill named `scribe` was renamed to `workspace` in v0.2.0 to avoid the awkward `/scribe:scribe` invocation name. The auto-activated skill is at `skills/workspace/SKILL.md` even though the plugin name and command prefix are still `scribe`.

## Development workflow

### Make targets (run from repo root)

```bash
make help               # Self-documenting target list
make validate           # JSON parse check + skill structure check
make publish VERSION=x.y.z   # Bump version in both manifests, commit, tag, push, gh release
make icons              # Regenerate icon variants from docs/images/icon-1024.png
make release-notes      # Show commits since last tag (helps draft notes)
make test               # Offline tests for the helper and the manifest paths under the pinned workspace-mcp
```

### Releasing a new version

The `make publish` target enforces a clean working tree, then runs the full publish dance -

1. Updates `version` in `.claude-plugin/plugin.json` via jq
2. Updates `plugins[0].version` in `.claude-plugin/marketplace.json` via jq
3. Validates both files still parse
4. Commits "Release vX.Y.Z"
5. Tags vX.Y.Z
6. Pushes main and tag to origin
7. Creates a GitHub release with auto-generated notes

If the working tree is dirty when you invoke it, the target stops. Commit the substantive changes first under their own commit, THEN run `make publish` so the version-bump commit is its own focused entry.

For releases with substantive changes, draft custom release notes via `gh release create` with `--notes` rather than `--generate-notes` (which the Makefile uses by default for patch releases). See the v0.2.1 and v0.3.0 releases for examples.

### Pinning to a new upstream version

When taylorwilsdon ships a new release of `workspace-mcp` -

1. Bump the pin in `.claude-plugin/plugin.json` `mcpServers.scribe.args[0]` from the current `workspace-mcp@<version>` to the new version
2. Bump the same in `hooks/post-install.sh` `WORKSPACE_MCP_VERSION`
3. Bump every other occurrence of the version string - it is scattered across more than the old "5 files." Find them all with `grep -rn 'workspace-mcp@' .` (the `--permissions` example in `skills/auth-init/SKILL.md`, the run commands in `docs/multi-org-setup.md`, the "tools exposed by workspace-mcp@<ver>" stamps in `docs/services.md` and the tasks/forms/sheets/chat/contacts/slides service skills, plus `README.md` and this file's state lines)
4. Test the update locally - install the plugin, run `/scribe:auth-status`, push a sample markdown file
5. Re-test the tab populate helper, which depends on `gdocs.docs_markdown_writer.markdown_to_docs_requests` and mirrors the private `_find_tab_end_index` and `manage_doc_tab`'s populate request list - run `make test` (it runs under the new pin), diff `manage_doc_tab`'s populate branch between the old and new tags, and run one live `--write --check` into a scratch Doc. Details in `docs/superpowers/plans/2026-10-01-doc-tab-populate-retirement.md`
6. Run `make publish VERSION=...`

Consider whether the upstream release contains breaking changes (API surface changes, scope changes, env var renames). If so, bump Scribe's MAJOR or MINOR version accordingly. Patch upstream releases (1.21.2 -> 1.21.3) typically map to patch Scribe releases (1.1.0 -> 1.1.1).

### Validation

`make validate` is a quick smoke test - JSON parse + skill file presence. For deeper validation use the `plugin-dev:plugin-validator` agent. The validator catches schema-level issues that the Makefile's grep-based check misses (e.g. unsupported manifest fields, frontmatter shape problems, missing required keys).

## Writing style rules - apply to all docs and skill files

These rules are inherited from the AHPRA project the plugin originally served. They make content survive Google Drive paste cycles cleanly and produce more readable plain-text output.

1. **No em dashes** (U+2014). Use ` - ` (space-hyphen-space) for separators, a comma for continuing thoughts, parentheses for asides, or split into two sentences.

2. **No colons in markdown headings**. Use ` - ` instead. `## Part 1 - Setup` not `## Part 1: Setup`. Colons cause filename compatibility issues when content syncs to local file systems.

3. **Blank lines for Google-Doc paragraph fidelity**. Markdown's single newline is a soft break, so lines collapse into one paragraph when converted into a Google Doc. When content is destined for a Google Doc, separate items with a blank line so each lands on its own paragraph, or use a real list marker (`- `) with a blank line before and after the list. This is not a blanket rule and not always about lists - it does not apply to SKILL.md files or local docs read as markdown, and the goal is not to force everything into structured lists. Use tight markdown in skill and local files.

4. **Minimum word counts only**. All length guidance is a floor, never a ceiling. Don't truncate to fit.

These rules apply to README.md, CLAUDE.md, all SKILL.md files, all docs/, all script comments, all commit messages. Run grep before committing to verify -

```bash
grep -rn $'—' README.md docs/ skills/ scripts/ hooks/ Makefile && echo "FAIL - em dashes found" || echo "PASS - no em dashes"
```

## Upstream relationship

### What's been contributed

- **PR #727** at taylorwilsdon/google_workspace_mcp - merged 2026-04-26. Added `update_tab_from_markdown` MCP tool plus markdown-writer module plus two bug fixes. Taylor refactored during merge to consolidate three tab tools into the single action-based `manage_doc_tab` (which is now the canonical surface).

- **Issue #731** - umbrella feedback report from real production use. Closed by PR #742.

- **PR #742** by taylor (closing #731) - merged 2026-05-01. Added auto-retry on transient HTTP 500s, reworded `import_to_google_doc` parameter docs, surfaced `driveId` in `list_drive_items` detailed output.

- **Issue #771** - configurable OAuth scope subset per install. Open as of 2026-10-01 with zero comments (unchanged since 2026-05-08), awaiting taylor's design steer between Options A/B/C. Will become a PR from us once direction is chosen.

- **`markdown_file_path` for `manage_doc_tab`** - drafted 2026-10-01 on a LOCAL branch `feat/manage-doc-tab-markdown-file-path` in the reference clone, off upstream main, with tests. Not pushed to the fork, not proposed upstream, no issue filed - awaiting Julian's go. No existing upstream issue or PR covers it (about 30 search variants checked). Draft PR text in `docs/issues/` (local only). When it ships, follow `docs/superpowers/plans/2026-10-01-doc-tab-populate-retirement.md`.

- **PR #929** - opened 2026-07-16. Native GFM table rendering in `markdown_to_docs_requests` (tables previously flattened to pipe text on the populate_from_markdown path). Root-cause session documented in `~/code/scribe-table-fix/`. All CodeRabbit feedback addressed (UTF-16 offset counting writer-wide in ce9fc23, surrogatepass in 38bef3a). Re-verified 2026-08-28 against upstream main at v1.25.2 - merges cleanly, full suite passes on the merge result (1880 passed, 2 skipped) - and pinged Taylor on the PR the same day. **MERGED 2026-10-20** (merge `f80677d`) and shipped in v2.1.2 (released 2026-10-21), so 2.2.0 and later render tables natively on the `populate_from_markdown` path. The table acceptance test through the real `manage_doc_tab` tool passed live on 2026-12-07 on 2.9.0 (one native table, no pipe text).

### What's in the PyPI package right now

`workspace-mcp` **v2.12.0 (on PyPI 2026-12-29, tagged upstream, with no GitHub release page on 2027-01-01) is the pin from PR #16, bumped from 2.10.2 and released in 1.3.8 on 2027-01-02.** Tool surface verified by stdio handshake of both versions with the plugin's env and 12-module tool list on 2027-01-01: **118 tools on both, none added, removed or renamed.** Added parameters - `group_by_thread` on `search_gmail_messages`, `format` on `get_gmail_thread_content`, `return_base64`, `offset` and `length` on `get_gmail_message_content`, `offset` and `length` on `get_gmail_attachment_content`, `event_types` and `order_by` on `get_events`, `find_text` on `inspect_doc_structure`, `append` on `modify_sheet_values`, `raw` on `get_contact`, `person` on `manage_contact`, `message_id` on `get_messages`, and `create_space_name`, `member_emails` and `pin` on `send_message`, where `space_id` is no longer required. OAuth - `auth/scopes.py` is unchanged, so no re-consent. Behaviour the skills now teach - plain-text email bodies are cut at 20,000 characters on every read (2.11.0), and a reply-all stops when it cannot read a recipient (2.11.2). Converter - nested lists keep their levels from 2.11.1 (leading tabs before `createParagraphBullets`), each list still takes one style from its outermost level, a list inside a blockquote still gets no bullets, and top-level indented code and raw HTML blocks are still dropped. `manage_doc_tab`'s populate branch is unchanged. Live on 2027-01-01 - a 23,728 character plain-text email read to its end in two pages, and nested lists through `manage_doc_tab` and the helper (replace and append) in a scratch Doc. Not tested live - any send or draft, Sheets `append`, the Contacts additions, and Chat. Upstream main held six more merged fixes after 2.12.0 on 2027-01-01, one of them for two addresses that could share a credential file, so look at the next release soon.

Previous pin, retained for history - `workspace-mcp` **v2.10.2 (released 2026-12-13) was the pin from PR #13, bumped from 2.9.0 and released in 1.3.6 on 2026-12-15.** Tool surface verified by stdio handshake of both versions with the plugin's env and 12-module tool list on 2026-12-15: **118 tools on both, none added, removed or renamed.** Added parameters - `action` (`create`, `update`, `delete`, `list`), `draft_id`, `clear_fields`, `query`, `page_size` and `page_token` on `draft_gmail_message`, `draft_id` on `send_gmail_message`, and `page_token` on `list_spaces`. OAuth - `auth/scopes.py` is unchanged; `get_form` and the response tools ask for the read scopes and the Chat read tools add `chat.spaces.readonly`, and every stored account already satisfies them, so no re-consent. Converter - `docs_markdown_writer.py` now keeps later paragraphs and code blocks inside a list item, and headings and code blocks inside a blockquote. Nested lists still flatten, and top-level indented code and raw HTML blocks are still dropped. `manage_doc_tab` is unchanged (`docs_tools.py` is not in the diff), and `make test` passes 56/56 under 2.10.2. Live on 2026-12-15, `manage_doc_tab` (replace, then append) and a helper `--write --check` into a scratch Doc passed, and `draft_gmail_message` `action: "list"` worked. Not tested live - draft update, delete and send by `draft_id`, and the Chat tools, because the Google Chat API is not enabled in the Cloud project.

Previous pin, retained for history - `workspace-mcp` **v2.9.0 (released 2026-12-06) was the pin on main from PR #10, bumped from 2.5.0 and released in 1.3.5 on 2026-12-07.** Tool surface verified by stdio handshake of both versions with the plugin's env and 12-module tool list on 2026-12-07: **118 tools on both, none added, removed or renamed.** Every change is an added optional parameter or action: `priority` on `send_gmail_message` and `draft_gmail_message`, `move` (`destination_calendar_id`) and `only_if_no_attendees` on `manage_event`, `include_validation` on `read_sheet_values`, `file_path` and non-string `values` on `modify_sheet_values`, `write_mode` on `modify_doc_text`, `find_and_replace_doc` and `batch_update_doc`, `create_dropdown_definition` and `insert_dropdown` operations in `batch_update_doc`, `anchor_text` and `tab_id` on `manage_document_comment`, `source` on `search_contacts`, `set_photo` and `delete_photo` (`photo_base64`, `file_path`) on `manage_contact`, `return_base64` on `get_drive_file_download_url`, and `page_token` on `get_script_activity`. Security fixes in the span - crafted IDs refused before reserved-expansion API paths and the local file blocklist matched by file identity (2.6.0), `.docker/config.json` blocked (2.7.0), and every local file read re-checked against `ALLOWED_FILE_DIRS` after opening (2.8.0). OAuth - 2.7.0 adds `contacts.other.readonly` to the Contacts scopes, but only `search_contacts` with `source: "other"` requires it (per-tool scope checks in `auth/service_decorator.py`), so no account needs re-consent for anything else. Send As - 2.9.0 looks up the display name of the address a send goes from when `include_signature` is false. Live on 2026-12-07, a send with no `from_email` still went out From the bare login address, and the same send with `from_email` set to the account's default alias went out From `Name <alias>`. The weekly stack review and security watch prompts pass `from_email` from 2026-12-07, so their emails show the name once 1.3.5 is installed. Converter - `docs_markdown_writer.py` now skips zero-length list and blockquote ranges, and `manage_doc_tab` refuses a replace that renders to nothing (2.7.1); the helper mirrors that refusal, and `make test` passes 56/56 under 2.9.0. A plain-text draft with an attachment was checked live on 2026-12-07 (multipart/alternative with an HTML part), closing the 2.5.0 open item. Live on 2026-12-07, after the release, a push through `manage_doc_tab` (replace, then append) and a helper `--write --check` and `--append --check` into a scratch Doc all passed, and both refused a raw-HTML-only file and left the tab unchanged.

Previous pin, retained for history - `workspace-mcp` **v2.5.0 (released 2026-11-14) was the pin on main from PR #9 merged on 2026-11-17, released in 1.3.4, bumped from 2.2.0.** Tool surface verified by stdio handshake of both versions with the plugin's env and 12-module tool list on 2026-11-16: **119 to 118 tools.** Removed - `create_calendar` (2.4.0, folded into `manage_calendar` with `action: "create"`) and `get_page` (2.5.0, folded into `get_presentation` with `action: "page"`). Added - `manage_calendar` (create, list_sharing, share, update_sharing and unshare over the Calendar ACL API). Schema changes - `get_presentation` gains `action`, `page_id`, `offset`, `after` and `targets` and loses `include_speaker_notes`, `include_geometry` and `include_styles`; every other change is an added optional parameter: `shortcut_target_id` on `create_drive_file`, `destination_spreadsheet_id` on `create_sheet`, `heading` and `heading_level` on `get_doc_content` and `get_doc_as_markdown`, `full_content` and `offset` on `get_drive_file_content`, `include_headers`, `include_links`, `page_offset`, `page_size` and `expected_sha256` on `get_gmail_message_content`, `include_links` on the thread and batch Gmail reads, `page_token` on `get_messages`, `space_id` on `list_spaces`, `this_and_following` on `manage_event`, and `paste_type` and `source_range` on `modify_sheet_values`. Behaviour changes in the span that the skills now teach - 2.3.0 caps `get_drive_file_content` at 40,000 characters per call (`WORKSPACE_MCP_MAX_CONTENT_CHARS`, `full_content`, `offset`) and returns `read_sheet_values` as tab-separated rows numbered by sheet row; 2.4.1 gives plain-text Gmail drafts and sends with attachments an HTML alternative (the hard-wrap case in dev-docs/2026-08-11) and addresses Gmail web links by account email; 2.4.2 adds `insert_date` smart chips to `batch_update_doc`; 2.5.0 requires Python 3.11 or later and stops FastMCP cutting tool descriptions at the first `Important:` style heading. OAuth - `auth/scopes.py` is byte-identical between v2.2.0 and v2.5.0, so no re-consent. Converter - `gdocs/docs_markdown_writer.py` changed by 28 lines and `docs_tools.py` by 57 between the tags, but no hunk names `populate_from_markdown`, `_find_tab_last_element` or `build_markdown_insert_requests`, and `make test` passes 55/55 under 2.5.0. Still to do before release - steps 4 and 5 of "Pinning to a new upstream version" (install the plugin, `/scribe:auth-status`, a live draft with an attachment to confirm the hard-wrap fix, a live push into a scratch Doc, and a live `--write --check`), which need Julian at the keyboard.

Previous pin, retained for history - `workspace-mcp` **v2.2.0 (released 2026-10-23, PyPI latest as of 2026-10-26) is the pin on main since PR #6 merged on 2026-10-27, bumped from 2.1.0 on 2026-10-26, and ships to installed copies in Scribe 1.3.3 (installed 1.3.2 copies still run 1.26.1).** Tool surface verified by live MCP handshake of both versions against the plugin's own 12-module tool list: **120 to 119 tools.** Removed - `get_page_thumbnail` (Slides, replaced by `render_page_to_image`, which returns the rendered slide as image content with a `size` of SMALL, MEDIUM, LARGE or WIDTH2000_PX) and `debug_docs_runtime_info` (Docs). Added - `render_page_to_image`. Both removed tools were named in the slides and docs skills and `docs/services.md`, now updated. Every other change is an added optional parameter or a looser requirement - `thread_ids` on `batch_modify_gmail_message_labels` (`message_ids` no longer required), `copy_comments` on `copy_drive_file`, `tab_id` on `debug_table_structure`, `direction` and `reply_all` on `draft_gmail_message`, `direction` on `send_gmail_message`, borders, dropdowns and merges on `format_sheet_range`, `include_colors` on `get_doc_as_markdown`, incremental sync on `list_contacts`, `tab_color` and `show_gridlines` on `manage_sheet_tab`, and `heading`/`heading_level` on `modify_doc_text` (`start_index` is no longer required when `heading` is set). `send_gmail_message` is now annotated `destructiveHint=true`. OAuth - `auth/scopes.py` is unchanged from 2.1.0, so nothing beyond the 2.1.0 re-consent (`chat.memberships.readonly`) is needed. Behaviour changes in the span that the skills now teach - 2.1.1 never retries an ambiguous Gmail send; 2.1.2 rejects a `from_email` that is not a Send As identity and an entity-escaped HTML body, and merges our PR #929. Converter - `docs_markdown_writer.py` changed for the first time since 1.26.1. Checked offline on 2026-10-26 by running both converters on each known gotcha - tables now emit native `insertTable`, offsets are counted in UTF-16 so emoji no longer shift styles, and `populate_from_markdown`'s append path now goes through `build_markdown_insert_requests` (a paragraph break when the last paragraph has text, and no inherited bullet); nested lists still flatten, and indented code, raw HTML blocks and later paragraphs of a list item are still dropped. Tab populate helper 1.2.0 - follows the server's append rule when the writer has `build_markdown_insert_requests`, and stands its emoji refusal down when the writer counts UTF-16, keeping the old behaviour on older pins. The offline simulator now counts UTF-16 code units, the server guard compares the helper's end index against 2.2.0's `_find_tab_last_element`, and `make test` passes 55/55 under 2.2.0 (and 55/55 with one skip under 2.1.0 and 1.26.1 in a scratch copy pinned to each). Still to do before release - steps 4 and 5 of "Pinning to a new upstream version" (install the plugin, `/scribe:auth-status`, a live push with a table, an emoji and an append into a scratch Doc, and a live `--write --check`), which need Julian at the OAuth consent screen.

Previous pin, retained for history - `workspace-mcp` **v2.1.0 (released 2026-10-09), pinned on this branch from 2026-10-15 to 2026-10-26, bumped from 1.26.1.** Tool surface verified by live MCP handshake of both versions against the plugin's own 12-module tool list: **123 to 120 tools.** Removed (all Apps Script, rebuilt in 1.29) - `create_script_project`, `create_version`, `delete_script_project`, `get_script_content`, `get_script_metrics`, `get_version`, `list_deployments`, `list_script_processes`, `list_script_projects`, `list_versions`, `update_script_content`. Added - `get_script_activity`, `get_script_version`, `list_script_deployments`, `manage_script_content`, `manage_script_project`, `manage_script_trigger`, `manage_script_version`, and `manage_named_range` (Sheets, documented in the sheets skill). `get_script_project` now requires `action`. Every other change is an added optional parameter (`folder_id` on `create_doc` and `create_spreadsheet`, `forward_message_id` on `draft_gmail_message`, `cell` on `manage_spreadsheet_comment`, `chips` on `modify_sheet_values`, paging on several list tools) or FastMCP 4 rewriting optional parameters' nullable schemas; no parameter was removed or narrowed, and `manage_gmail_label` `label_list_visibility` gained `labelShowIfUnread`. No plugin skill named a removed tool. OAuth - across the 12 tool groups the scope union grows by exactly one, `chat.memberships.readonly`, so an account authorised on 1.26.1 must re-run `start_google_auth` before Chat tools work; nothing is removed. Tab populate helper - `docs_markdown_writer.py` is byte-identical from 1.26.1 to 2.1.0, `manage_doc_tab` and `_find_tab_end_index` are unchanged, `make test` passes 54/54 under 2.1.0, and `validate_file_path` now raises `UserInputError` when local file access is disabled (`WORKSPACE_MCP_DISABLE_LOCAL_FILES` or stateless mode), which the helper now catches. PR #929 was still OPEN when 2.1.0 was pinned (checked 2026-10-15), so tables still flattened on 2.1.0.

Previous pin, retained for history - `workspace-mcp` **v1.26.1 (released 2026-09-13), pinned from 2026-09-14 to 2026-10-15, bumped from 1.25.2.** Tool surface verified by live MCP handshake of both versions against the plugin's own 12-module tool list: **122 to 123 tools, one added (`manage_sheet_tab`), none removed, and all 11 parameter changes purely additive** (`get_doc_content`/`get_doc_as_markdown` +`tab_id`, `inspect_doc_structure` +`preview_chars`, `run_script_function` +`deployment_id`, `manage_gmail_label` +`background_color`/`text_color`/`clear_color`, `get_events`/`list_calendars` +paging, `get_page`/`get_presentation` +`include_geometry`, `get_gmail_attachment_content` +`attachment_index`, `send_message` +`message_name`). No removed parameters and no schema replacements, so nothing that worked on 1.25.2 breaks - this is a MINOR Scribe bump, not a MAJOR. What the 1.26 span fixes that we were actually hitting: `inspect_doc_structure` was returning a 400 on **every** call when `includeTabsContent` was set (the Docs API rejects legacy top-level body fields in the field mask), and `run_script_function` was passing the project ID where the API wants an API Executable deployment ID. Both are tools this plugin exposes. Also: corrupt `.docx`/`.xlsx`/`.pptx` now reports as damaged instead of "[Binary or unsupported text encoding]", comment tools return real multi-line output instead of literal `\n`, and every unrecoverable startup error now logs at ERROR so MCP clients can see why the server exited. `manage_sheet_tab` is documented in `skills/sheets/SKILL.md` as of 1.3.1.

The 2026-10-01 tag-diff preview of 1.26.1 to 1.30.0 that used to sit here was confirmed and superseded by the 2026-10-15 live handshake above.

Previous pin state, retained for history: v1.25.2 (released 2026-08-28), bumped from 1.21.2 on 2026-08-28. The tool surface was verified against a live MCP handshake of both versions - zero tools added or removed (122 tools), 22 tools gained additive parameters, and one schema change - `set_publish_settings` (Forms) replaced `publish_as_template`/`require_authentication` with `is_published`/`is_accepting_responses`. Highlights of the 1.22-1.25 span - Gmail reply threading fixed end to end (drafts and sends attach to the original thread, target the latest real message, `reply_all`/`quote_original`/`forward_message_id` on `send_gmail_message`), `read_sheet_values` no longer silently truncates at 50 rows (open-ended ranges clamp at 1000), `search_drive_files` excludes trashed files by default (`include_trashed` opts back in), `update_drive_file` gains append/prepend modes, table header pinning via `create_table_with_data header_rows` and `batch_update_doc` `pin_table_header_rows`/`update_table_row_style` operations, per-edge border control on `update_paragraph_style`, speaker notes on `get_presentation`, third-party conferencing and per-end timezones on `manage_event`, `update_script_content` merges by default (`merge=False` restores full replacement), camelCase argument aliasing middleware, and several CVE-driven dependency raises. NOT included - the GFM table fix from our PR #929, which is still unmerged upstream; `populate_from_markdown` still flattens tables in 1.25.2, so the verification-and-repair guidance in the docs/push/workspace skills remains load-bearing.

### How to contribute more

If a future user surfaces friction worth fixing -

1. Plugin-level fixes (skill prose, manifest, docs, install flow) - patch this repo, cut a Scribe patch release. Examples - v0.2.1 added precondition checks and sandbox docs without touching upstream.

2. MCP-server-level fixes (tool behaviour, scope handling, retry policy, new tools) - file an issue at taylorwilsdon/google_workspace_mcp first if it requires design discussion, or open a PR directly if the right answer is mechanically clear. The contribution pattern - update our fork (`juliandickie/google_workspace_mcp`) to mirror the latest upstream (`gh repo sync juliandickie/google_workspace_mcp --source taylorwilsdon/google_workspace_mcp`), cut a feature branch off upstream main in the reference clone at `~/code/repos/taylorwilsdon/google_workspace_mcp`, push the branch to the fork, and open a single focused PR against upstream main, linking any related issue. PR #929 (2026-07-16) is the worked example of this flow; the issue #731 / PR #742 thread shows the issue-first variant. Base branches on upstream main, never on old fork branches.

3. AHPRA-specific workflow concerns - those go in the AHPRA repo's `scripts/gdocs/` rather than here. Don't pull AHPRA conventions into this plugin's general-purpose surface.

## Important conventions and gotchas

### Tool sandbox

The MCP server's `import_to_google_doc` enforces `ALLOWED_FILE_DIRS` (defaults to `~/.workspace-mcp/attachments` per our manifest). Files outside that path are rejected. **Symlinks do NOT bypass the sandbox** because the server resolves with `realpath()` before checking. The `skills/push/SKILL.md` walks Claude through auto-copying outside-sandbox files into `~/.workspace-mcp/attachments/scribe-session/` instead of trying symlinks.

### Multi-org OAuth

Internal-type OAuth consent screens only accept identities from the owning Workspace org. So a user with two Workspaces needs TWO OAuth clients - one per org. The `scripts/switch.sh` helper plus the symlink-swap pattern documented in `docs/multi-org-setup.md` is how Scribe handles this. Token caches at `~/.workspace-mcp/credentials/<email>.json` are self-contained and unaffected by which OAuth client is currently active, so authentication only happens once per email.

### Skills frontmatter

The `disable-model-invocation: true` flag in skill frontmatter prevents Claude from auto-triggering a skill based on context matching. Use it for skills that should ONLY run when the user explicitly types the slash command.

Where it applies (as of 1.1.0):

- **All 14 workflow skills** have `disable-model-invocation: true` (user-only invocation via slash command).

- **Infra skills** `auth-init`, `auth-add`, `auth-status`, `client-resolve`, and `start` have it (setup and orientation operations, not for auto-trigger).

- **The `workspace` orchestration router** does NOT have it (auto-activates on every Workspace-context turn).

- **All 10 service skills** (gmail, calendar, docs, drive, sheets, slides, contacts, tasks, forms, chat) do NOT have it (auto-activate when their service is in scope).

- **The `push` skill** does NOT have it (we want both - explicit `/scribe:push` invocation AND auto-activation when the user says "push this markdown to Drive").

The `allowed-tools` field (as of 1.3.2) is set only on the docs and push skills, to `Bash(${CLAUDE_PLUGIN_ROOT}/scripts/doc-tab-populate *)`, so the helper runs without a permission prompt while either skill is active. Per the Claude Code skills docs it only PRE-APPROVES - it does not restrict, every other tool (including all MCP tools) stays callable. `${CLAUDE_PLUGIN_ROOT}` is substituted inline in skill bodies and in `allowed-tools`, but is NOT exported to the Bash shell, so skill prose must write the path through the variable, and unquoted, so the command text matches the rule (quote handling in rule matching is undocumented).

The `argument-hint` field in skill frontmatter is the modern equivalent of `arguments` arrays from the legacy commands/ format. Use a string like `<file> [--folder <id>] [--account <email>]` rather than a structured list.

The `last-validated` field (ISO date) records when each skill was last smoke-tested against the current upstream pin. This serves the maintenance need of knowing which skills haven't been touched since upstream changed. `make validate` does not currently enforce this; it is informational.

### Icon regeneration

`docs/images/icon-1024.png` is the source of truth for all icon variants. To regenerate the smaller sizes -

```bash
make icons
```

Don't hand-edit the smaller variants. They get overwritten. If the brand mark needs a redesign, regenerate icon-1024.png via the `creators-studio:create-image` skill, then run `make icons`.

### "What about commands/?"

Don't add a `commands/` directory. The legacy commands/ format is deprecated in favour of skills/. The plugin install warning that appeared in v0.1 ("uses the legacy commands/ format - consider migrating") was the trigger for our v0.2.0 migration. The current state is correct; don't undo it.

### Cross-plugin composition

Scribe never directly calls other plugins' MCP tools or APIs. Cross-plugin orchestration happens through prose hints in workflow skills - e.g. "if the ClickUp plugin is installed, also create a ClickUp task with the email URL." Claude reads the hint, sees the ClickUp plugin's tools are available, and chains the call.

This pattern keeps Scribe decoupled from other plugins' versions. Never add direct tool references like `mcp__clickup__create_task` into Scribe skill prose; reference plugins by their user-facing names ("ClickUp plugin", "Slack plugin") so the prose is robust to plugin renames.

For dedicated multi-plugin workflows, the right place is a separate meta-orchestration plugin - see `/Users/juliandickie/code/plugin-dev/docs/2026-05-15-meta-orchestrator-concept.md`.

## Don't do this

- Don't pin upstream `workspace-mcp` to a major version range like `>=1.20`. Always pin to an exact version. Upstream patch releases occasionally introduce schema changes that need testing.

- Don't add a `commands/` directory. Skills cover both auto-activation and user invocation per the current Claude Code spec.

- Don't reference any `juliandickie/google_workspace_mcp` URL or branch (including the historical `fork-extension`) anywhere in user-facing files. The fork is a PR vehicle only, never an install path. All install paths must reference `workspace-mcp@<version>` from PyPI, which builds from taylorwilsdon's main branch.

- Don't include AHPRA-specific conventions in skill prose. The `client-resolve` skill is intentionally scoped as "AHPRA-style repo convention" and explicitly says it's a no-op in non-AHPRA repos. Don't extend other skills with AHPRA tab-label expectations or condition-id assumptions.

- Don't generate emojis in skills, README, or commit messages unless explicitly requested. The user's CLAUDE.md preference is to avoid emoji.

- Don't autonomously create new GitHub repos, push to public visibility, or send messages to upstream maintainers without explicit user confirmation. PR creation, issue filing, and repo public-private settings all require an explicit instruction from the user.

- Don't bundle other plugins' MCP tools into Scribe. Cross-plugin chaining happens via prose hints and Claude's natural skill composition, not by importing or invoking other plugins' tool namespaces directly. If a workflow needs ClickUp/Slack/etc., reference those plugins by name in the prose, never call their tools directly.

## Future work

Items flagged during the v1.0 design conversation that are not in v1.0 scope. Full context in the spec at `docs/superpowers/specs/2026-05-15-workspace-suite-expansion-design.md`.

- **Meta-orchestration plugin** - separate plugin composing Scribe + ClickUp + Spiffy + AC Builder + Slack into cross-system workflows. Concept doc at `/Users/juliandickie/code/plugin-dev/docs/2026-05-15-meta-orchestrator-concept.md`.

- **Per-skill telemetry** - count workflow invocations to inform v1.1 priorities. Requires opt-in instrumentation.

- **Workflow templates as upstream feature** - propose to taylorwilsdon as a workspace-mcp capability if the workflow pattern proves broadly useful.

- **`--permissions` granular control as setup option** - in v1.0 documented as advanced override only. v1.1 could add a `/scribe:permissions` command for interactive setup.

- **AppScript and Search service skills** - tools enabled at manifest level but no dedicated service skill yet. Add in v1.1 if usage warrants.

- **Optional GitHub Actions weekly upstream-check** - `make check-upstream` covers manual cadence; automation deferred.

## Where to find more

- **README.md** - end-user view of what the plugin does and how to install
- **docs/multi-org-setup.md** - detailed cross-Workspace setup with switch.sh
- **skills/*/SKILL.md** - the actual Claude-facing skill prose (these are read by Claude at runtime, so they're the source of truth for tool routing logic)
- **AHPRA repo's CLAUDE.md** at `/Users/juliandickie/Documents/GitHub/ahpra-writing-research-cc/CLAUDE.md` - context for the consumer that drove this plugin's original requirements
- **Upstream README** at https://github.com/taylorwilsdon/google_workspace_mcp - the underlying MCP server's docs
- **GitHub releases** at https://github.com/juliandickie/scribe-plugin/releases - per-version changelogs

## Quick orientation for a new session

If you're an AI agent picking this up cold -

1. Read this file first (you're here).
2. Skim `README.md` to understand the user-facing pitch.
3. Read `skills/workspace/SKILL.md` (the orchestration router) to understand routing logic.
4. Browse `docs/workflows.md` and `docs/services.md` for the full skill catalog without opening 30 files.
5. Open individual skill files only when you need to modify a specific one.
6. Run `make orient` for a one-shot snapshot - validates manifests, shows recent local commits, lists published GitHub releases, confirms local plugin.json version matches the latest tag, lists open issues on this repo, and shows the state of the open upstream design discussion (taylorwilsdon issue #771).

If the user asks for a change, identify which layer it belongs to (plugin, upstream MCP, or AHPRA scripts) before writing code. The "Architecture" section above maps the territory.

**Important** - the GitHub release tag is the source of truth for what's actually shipped, not local `git log`. A release tag can sit on any commit. For example, v0.3.0 was tagged directly on the substantive PyPI-switch commit `906f5180`, not on a separate "Release v0.3.0" version-bump commit. So local `git log --oneline` alone can mislead you into thinking the latest release is older than it is. `make orient` cross-checks the latest published tag against `plugin.json` for you. If those diverge, find out why before assuming the working tree is shippable or that a "Release vX.Y.Z" commit is missing.
