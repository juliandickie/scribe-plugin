"""Offline tests for scripts/doc-tab-populate.py.

Run under the pinned workspace-mcp interpreter, which `make test` does -
    uvx --from workspace-mcp==<pin> python -m unittest discover -s scripts/tests -v

No network and no credentials. A small simulator applies the Docs API requests the helper
builds to an in-memory tab, so write-then-check runs end to end.
"""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path, PureWindowsPath
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
# Windows cannot start a shell script by itself. which() finds Git Bash before the WSL one.
BASH = shutil.which("bash")
spec = importlib.util.spec_from_file_location("dtp", SCRIPTS / "doc-tab-populate.py")
dtp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dtp)

TO_REQUESTS = dtp.load_server()


# ---------------------------------------------------------------- Docs API simulator

def utf16_cells(text):
    """One cell per UTF-16 code unit, as Google Docs indexes - a character outside the BMP takes two
    cells, the second an empty placeholder so joined cell text is still the original string."""
    cells = []
    for c in text:
        cells.append([c, False, 0])
        if ord(c) > 0xFFFF:
            cells.append(["", False, 0])
    return cells


class FakeTab:
    """A tab body as a list of [char, is_bullet, nesting] cells, one per UTF-16 code unit.
    Index 1 is the first char."""

    def __init__(self, text="\n"):
        self.cells = utf16_cells(text)

    def apply(self, requests, tab_id):
        for req in requests:
            if "insertText" in req:
                loc = req["insertText"]["location"]
                assert loc.get("tabId") == tab_id, req
                i = loc["index"] - 1
                assert 0 <= i < len(self.cells), (i, len(self.cells))
                self.cells[i:i] = utf16_cells(req["insertText"]["text"])
            elif "deleteParagraphBullets" in req:
                rng = req["deleteParagraphBullets"]["range"]
                for cell in self.cells[rng["startIndex"] - 1:rng["endIndex"] - 1]:
                    cell[1] = False
            elif "deleteContentRange" in req:
                rng = req["deleteContentRange"]["range"]
                assert rng.get("tabId") == tab_id, req
                assert rng["endIndex"] <= len(self.cells), "must not delete the final newline"
                del self.cells[rng["startIndex"] - 1:rng["endIndex"] - 1]
            elif "createParagraphBullets" in req:
                # Docs reads each paragraph's nesting level from its leading tabs, then removes them
                rng = req["createParagraphBullets"]["range"]
                i, end = rng["startIndex"] - 1, rng["endIndex"] - 1
                while i < end:
                    level = 0
                    while self.cells[i][0] == "\t":
                        del self.cells[i]
                        level, end = level + 1, end - 1
                    last = False
                    while not last:
                        self.cells[i][1:] = [True, level]
                        last = self.cells[i][0] == "\n"
                        i += 1

    def paragraphs(self):
        out, start, cur = [], 1, []
        for idx, cell in enumerate(self.cells, start=1):
            cur.append(cell)
            if cell[0] == "\n":
                out.append((start, idx + 1, cur))
                start, cur = idx + 1, []
        return out

    def content(self):
        body = [{"startIndex": 0, "endIndex": 1, "sectionBreak": {}}]
        for start, end, cells in self.paragraphs():
            para = {"elements": [{"startIndex": start, "endIndex": end,
                                  "textRun": {"content": "".join(c[0] for c in cells)}}]}
            if cells[0][1]:
                para["bullet"] = {"listId": "l", "nestingLevel": cells[0][2]}
            body.append({"startIndex": start, "endIndex": end, "paragraph": para})
        return body


def flat_list(text):
    """A tab whose every line is a top-level bullet, as converters before 2.11.1 left nested lists."""
    tab = FakeTab(text)
    tab.apply([{"createParagraphBullets": {"range": {"startIndex": 1, "endIndex": len(tab.cells) + 1}}}], "t.0")
    return tab


def fake_doc(tabs):
    """tabs - list of (tab_id, title, FakeTab or None for a tab without documentTab, children)."""
    def one(tid, title, tab, children=()):
        t = {"tabProperties": {"tabId": tid, "title": title}}
        if tab is not None:
            t["documentTab"] = {"body": {"content": tab.content()}}
        if children:
            t["childTabs"] = [one(*c) for c in children]
        return t
    return {"title": "Scratch", "tabs": [one(*t) for t in tabs]}


class FakeService:
    """Just enough of googleapiclient's docs service for run()."""

    def __init__(self, tabs):
        self.tabs = tabs  # tab_id -> FakeTab
        self.writes = []
        self.bodies = []
        self.fail_get_after_write = None  # an exception to raise on reads after a write

    def documents(self):
        return self

    def get(self, documentId, includeTabsContent):
        def go():
            if self.writes and self.fail_get_after_write:
                raise self.fail_get_after_write
            doc = fake_doc([(tid, tid.upper(), t) for tid, t in self.tabs.items()])
            doc["revisionId"] = f"rev{len(self.writes)}"
            return doc
        return self._req(go)

    def batchUpdate(self, documentId, body):
        def go():
            self.writes.append(body["requests"])
            self.bodies.append(body)
            for tid, tab in self.tabs.items():
                mine = [r for r in body["requests"] if tid in str(r)]
                tab.apply(mine, tid)
            return {}
        return self._req(go)

    @staticmethod
    def _req(fn):
        return type("R", (), {"execute": staticmethod(fn)})()


RICH = """# Heading one

Intro paragraph with **bold**, *italic*, `code` and a [link](https://example.com).
A soft break continues the paragraph &amp; an entity.

- first bullet
- second bullet

1. one
2. two

> A quoted line.

```
fenced line one
fenced line two
```

---

Closing paragraph.
"""


# ---------------------------------------------------------------- tests

class ManifestAndEnv(unittest.TestCase):
    def test_manifest_pin_and_env(self):
        pin, env = dtp.manifest_info()
        self.assertRegex(pin, r"^\d+\.\d+\.\d+$")
        self.assertEqual(pin, dtp.installed_version(), "run the tests under the pinned interpreter")
        for key in ("WORKSPACE_MCP_CREDENTIALS_DIR", "ALLOWED_FILE_DIRS", "GOOGLE_CLIENT_SECRET_PATH"):
            self.assertIn(key, env)

    def test_env_defaults_expand_and_never_override(self):
        environ = {"HOME": "/home/u", "ALLOWED_FILE_DIRS": "/mine"}
        with mock.patch.dict(os.environ, {"HOME": "/home/u"}):
            applied = dtp.apply_env_defaults(
                {"WORKSPACE_MCP_CREDENTIALS_DIR": "${HOME}/.workspace-mcp/credentials",
                 "ALLOWED_FILE_DIRS": "${HOME}/x"}, environ)
        self.assertEqual(environ["WORKSPACE_MCP_CREDENTIALS_DIR"], "/home/u/.workspace-mcp/credentials")
        self.assertEqual(environ["ALLOWED_FILE_DIRS"], "/mine")
        self.assertEqual(list(applied), ["WORKSPACE_MCP_CREDENTIALS_DIR"])

    def test_credentials_dir_precedence(self):
        self.assertEqual(dtp.credentials_dir({"WORKSPACE_MCP_CREDENTIALS_DIR": "/a", "GOOGLE_MCP_CREDENTIALS_DIR": "/b"}), Path("/a"))
        self.assertEqual(dtp.credentials_dir({"GOOGLE_MCP_CREDENTIALS_DIR": "/b"}), Path("/b"))


class ServerGuard(unittest.TestCase):
    def test_markdown_to_docs_requests_signature(self):
        self.assertTrue(callable(TO_REQUESTS))

    def test_guard_fails_clearly_when_function_missing(self):
        import gdocs.docs_markdown_writer as w
        with mock.patch.object(w, "markdown_to_docs_requests", None):
            with self.assertRaises(dtp.HelperError) as cm:
                dtp.load_server()
        self.assertIn("pin-bump checklist", str(cm.exception))

    def test_tab_end_index_matches_server(self):
        try:
            from gdocs.docs_tools import _find_tab_end_index
        except ImportError:
            try:  # 2.2.0 replaced it; populate_from_markdown takes endIndex from the last element
                from gdocs.docs_tools import _find_tab_last_element
            except ImportError:
                self.skipTest("server has neither _find_tab_end_index nor _find_tab_last_element, "
                              "the helper's own copy is authoritative")

            def _find_tab_end_index(doc, tid):
                last = _find_tab_last_element(doc, tid)
                return None if last is None else last.get("endIndex", 1)
        doc = fake_doc([
            ("t.0", "One", FakeTab("hello\nworld\n"), [("t.c", "Child", FakeTab("child text\n"))]),
            ("t.1", "Empty", FakeTab()),
            ("t.2", "No body", None),
        ])
        doc["tabs"].append({"tabProperties": {"tabId": "t.3"}, "documentTab": {"body": {"content": []}}})
        for tid in ("t.0", "t.c", "t.1", "t.2", "t.3", "missing"):
            self.assertEqual(dtp.tab_end_index(doc, tid), _find_tab_end_index(doc, tid), tid)


class Requests(unittest.TestCase):
    def test_replace_clears_then_writes(self):
        reqs = dtp.build_requests(TO_REQUESTS, "# Hi\n", "t.0", end=40, append=False)
        self.assertEqual(reqs[0], {"deleteContentRange": {"range": {"startIndex": 1, "endIndex": 39, "tabId": "t.0"}}})
        self.assertEqual(reqs[1:], TO_REQUESTS("# Hi\n", tab_id="t.0"))

    def test_replace_on_empty_tab_does_not_delete(self):
        reqs = dtp.build_requests(TO_REQUESTS, "text\n", "t.0", end=2, append=False)
        self.assertEqual(reqs, TO_REQUESTS("text\n", tab_id="t.0"))

    def test_append_starts_before_final_newline(self):
        reqs = dtp.build_requests(TO_REQUESTS, "more\n", "t.0", end=40, append=True)
        self.assertEqual(reqs, TO_REQUESTS("more\n", tab_id="t.0", start_index=39))
        self.assertEqual(dtp.build_requests(TO_REQUESTS, "more\n", "t.0", end=2, append=True),
                         TO_REQUESTS("more\n", tab_id="t.0", start_index=1))

    def test_append_after_text_breaks_the_paragraph_first(self):
        tab = FakeTab("Typed by hand\n")
        doc = fake_doc([("t.0", "T", tab)])
        self.assertTrue(dtp.last_paragraph_has_text(doc, "t.0"))
        end = dtp.tab_end_index(doc, "t.0")
        tab.apply(dtp.build_requests(TO_REQUESTS, "Appended.\n", "t.0", end, True, break_first=True), "t.0")
        paras = dtp.read_tab(fake_doc([("t.0", "T", tab)]), "t.0")["paras"]
        self.assertEqual(paras[:2], ["Typed by hand", "Appended."])
        # without the break, the converter's own request list glues the two together
        tab = FakeTab("Typed by hand\n")
        tab.apply(dtp.build_requests(TO_REQUESTS, "Appended.\n", "t.0", end, True), "t.0")
        self.assertEqual(dtp.read_tab(fake_doc([("t.0", "T", tab)]), "t.0")["paras"][0], "Typed by handAppended.")
        self.assertFalse(dtp.last_paragraph_has_text(fake_doc([("t.0", "T", FakeTab("text\n\n"))]), "t.0"))

    def test_every_request_targets_the_tab(self):
        for r in dtp.build_requests(TO_REQUESTS, RICH, "t.9", end=50, append=False):
            self.assertIn("'tabId': 't.9'", str(r))

    def test_tab_url(self):
        self.assertEqual(dtp.tab_url("D", "t.x"), "https://docs.google.com/document/d/D/edit?tab=t.x")


class Check(unittest.TestCase):
    def write(self, md, existing="old content\nmore old\n", append=False):
        tab = FakeTab(existing)
        end = dtp.tab_end_index(fake_doc([("t.0", "T", tab)]), "t.0")
        tab.apply(dtp.build_requests(TO_REQUESTS, md, "t.0", end, append), "t.0")
        return fake_doc([("t.0", "T", tab)])

    def test_rich_markdown_round_trips(self):
        result = dtp.check(RICH, self.write(RICH), "t.0")
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["expected"], 10)

    def test_replace_removes_old_text_and_append_keeps_it(self):
        doc = self.write("new\n")
        self.assertNotIn("old content", dtp.read_tab(doc, "t.0")["text"])
        doc = self.write("new\n", append=True)
        text = dtp.read_tab(doc, "t.0")["text"]
        self.assertIn("old content", text)
        self.assertLess(text.index("old content"), text.index("new"))

    def test_missing_text_is_reported(self):
        doc = self.write("# Title\n\nOnly this.\n")
        result = dtp.check("# Title\n\nOnly this.\n\nAnd this line that was never written.\n", doc, "t.0")
        self.assertEqual(result["missing"], ["And this line that was never written."])

    def test_tables_flatten_warning(self):
        md = "Intro.\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n"
        if any("insertTable" in r for r in TO_REQUESTS(md, tab_id="t.0")):
            # 2.1.2 on renders tables natively (upstream PR #929), which this simulator does not
            # model, so check the warning against a tab that holds the old flattened pipe text
            flat = fake_doc([("t.0", "T", FakeTab("Intro.\n| A | B |\n| --- | --- |\n| 1 | 2 |\n"))])
            self.assertTrue(any("tables flattened" in w for w in dtp.check(md, flat, "t.0")["warnings"]))
            return
        result = dtp.check(md, self.write(md), "t.0")
        self.assertEqual(result["missing"], [])
        if dtp.read_tab(self.write(md), "t.0")["stats"]["pipe_paragraphs"]:
            self.assertTrue(any("tables flattened" in w for w in result["warnings"]))

    def test_native_table_text_is_read(self):
        doc = fake_doc([("t.0", "T", FakeTab("before\n"))])
        doc["tabs"][0]["documentTab"]["body"]["content"].append({"table": {"tableRows": [
            {"tableCells": [{"content": [{"paragraph": {"elements": [{"textRun": {"content": "cell A\n"}}]}}]},
                            {"content": [{"paragraph": {"elements": [{"textRun": {"content": "cell B\n"}}]}}]}]}]}})
        got = dtp.read_tab(doc, "t.0")
        self.assertIn("cell A", got["text"])
        self.assertEqual(got["stats"]["tables"], 1)
        result = dtp.check("| H1 | H2 |\n| --- | --- |\n| cell A | cell B |\n", doc, "t.0")
        self.assertEqual(result["missing"], ["H1", "H2"])  # header cells absent from this fake tab

    def test_nested_list_warning(self):
        md = "- top\n  - nested one\n  - nested two\n- top two\n"
        blocks, stats = dtp.source_blocks(md)
        self.assertEqual(stats["nested_items"], 2)
        result = dtp.check(md, self.write(md), "t.0")
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["tab"]["nested_bullets"], 2)
        self.assertEqual(result["warnings"], [])
        # a tab written by a converter older than 2.11.1 holds every item at the top level
        flat = fake_doc([("t.0", "T", flat_list("top\nnested one\nnested two\ntop two\n"))])
        self.assertTrue(any("nested lists flattened" in w for w in dtp.check(md, flat, "t.0")["warnings"]))

    def test_nested_levels_match_the_source(self):
        md = "- one\n  - two\n    - three\n\nAfter.\n\n1. a\n   1. b\n"
        body = dtp.find_tab(self.write(md), "t.0")["documentTab"]["body"]["content"]
        levels = {el["paragraph"]["elements"][0]["textRun"]["content"].strip():
                  el["paragraph"].get("bullet", {}).get("nestingLevel") for el in body if "paragraph" in el}
        self.assertEqual({k: levels[k] for k in ("one", "two", "three", "After.", "a", "b")},
                         {"one": 0, "two": 1, "three": 2, "After.": None, "a": 0, "b": 1})

    def test_check_reports_exactly_what_the_converter_drops(self):
        # On workspace-mcp 1.26.1 the converter silently drops all three of these. The assertion
        # is written so it stays true after an upstream fix - the check must flag a probe
        # exactly when the probe is absent from the written tab.
        md = ("Para.\n\n    indented code line\n\n<div>raw html block</div>\n\n"
              "- item first paragraph\n\n  item second paragraph\n\nEnd.\n")
        doc = self.write(md)
        text = dtp.read_tab(doc, "t.0")["text"]
        missing = dtp.check(md, doc, "t.0")["missing"]
        for probe in ("indented code line", "<div>raw html block</div>", "item second paragraph"):
            self.assertEqual(probe in missing, probe not in text, probe)

    def test_html_comments_are_not_expected(self):
        blocks, _ = dtp.source_blocks("<!-- note to self -->\n\nVisible.\n")
        self.assertEqual(blocks, ["Visible."])

    def test_entities_and_inline_markup(self):
        blocks, _ = dtp.source_blocks("A &amp; B with **bold** and [text](https://x.y)\n")
        self.assertEqual(blocks, ["A & B with bold and text"])


class FileSafety(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.creds = self.tmp / "creds"
        self.creds.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def make(self, rel, text="# ok\n"):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def test_reads_a_normal_file(self):
        p = self.make("notes.md")
        self.assertEqual(dtp.read_source(str(p), self.creds, sandbox=False)[1], "# ok\n")

    def test_refuses_secret_locations(self):
        for rel in (".env", "app/.env.local", ".ssh/id.md", ".aws/x.md", "credentials.json",
                    "client_secret_123.json", "oauth_client.json", "keys/id_rsa", "certs/server.pem",
                    "x/api.key", ".envrc", ".docker/config.json", "spike_token.json"):
            with self.subTest(rel=rel), self.assertRaises(dtp.HelperError):
                dtp.read_source(str(self.make(rel)), self.creds, sandbox=False)
        (self.creds / "me@example.com.json").write_text("{}")
        with self.assertRaises(dtp.HelperError):
            dtp.read_source(str(self.creds / "me@example.com.json"), self.creds, sandbox=False)

    def test_refuses_a_symlink_into_secrets(self):
        target = self.make(".ssh/key.md")
        link = self.tmp / "innocent.md"
        link.symlink_to(target)
        with self.assertRaises(dtp.HelperError):
            dtp.read_source(str(link), self.creds, sandbox=False)

    def test_sandbox_is_opt_in_and_matches_the_server(self):
        allowed = self.tmp / "allowed"
        inside = self.make("allowed/in.md")
        outside = self.make("elsewhere/out.md")
        with mock.patch.dict(os.environ, {"ALLOWED_FILE_DIRS": str(allowed)}):
            self.assertEqual(dtp.read_source(str(inside), self.creds, sandbox=True)[0], inside)
            with self.assertRaises(dtp.HelperError) as cm:
                dtp.read_source(str(outside), self.creds, sandbox=True)
            self.assertIn("--sandbox", str(cm.exception))
            self.assertEqual(dtp.read_source(str(outside), self.creds, sandbox=False)[0], outside)

    def test_rejects_non_utf8(self):
        p = self.tmp / "bin.md"
        p.write_bytes(b"\xff\xfe\x00bad")
        with self.assertRaises(dtp.HelperError):
            dtp.read_source(str(p), self.creds, sandbox=False)


class EndToEnd(unittest.TestCase):
    """run() against the simulator, with the credential and network layer replaced."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.md = self.tmp / "page.md"
        self.md.write_text(RICH, encoding="utf-8")
        self.svc = FakeService({"t.0": FakeTab("stale\n"), "t.1": FakeTab("other tab\n")})
        patcher = mock.patch.object(dtp, "docs_service", return_value=self.svc)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = dtp.run(["--account", "me@example.com", "--doc", "D", *args])
        return code, out.getvalue()

    def test_dry_run_writes_nothing(self):
        code, out = self.run_cli("--tab", "t.0", "--file", str(self.md))
        self.assertEqual(code, 0)
        self.assertIn("DRY RUN", out)
        self.assertEqual(self.svc.writes, [])

    def test_write_then_check(self):
        code, out = self.run_cli("--tab", "t.0", "--file", str(self.md), "--write", "--check")
        self.assertEqual(code, 0, out)
        self.assertIn("WRITTEN - https://docs.google.com/document/d/D/edit?tab=t.0", out)
        self.assertIn("CHECK OK", out)
        self.assertEqual(len(self.svc.writes), 1)
        self.assertIn("other tab", "".join(c[0] for c in self.svc.tabs["t.1"].cells), "other tab untouched")

    def test_check_alone_fails_before_write(self):
        code, out = self.run_cli("--tab", "t.0", "--file", str(self.md), "--check")
        self.assertEqual(code, 1)
        self.assertIn("MISSING TEXT", out)

    def test_strict_turns_structure_warning_into_exit_3(self):
        self.md.write_text("- a\n  - b\n", encoding="utf-8")
        code, out = self.run_cli("--tab", "t.0", "--file", str(self.md), "--write", "--strict")
        self.assertEqual(code, 0, out)
        self.svc.tabs["t.0"] = flat_list("a\nb\n")  # what a converter older than 2.11.1 left behind
        code, out = self.run_cli("--tab", "t.0", "--file", str(self.md), "--check", "--strict")
        self.assertEqual(code, 3, out)
        self.assertIn("WARN - nested lists flattened", out)

    def test_unknown_tab_lists_the_real_ones(self):
        with self.assertRaises(dtp.HelperError) as cm:
            self.run_cli("--tab", "t.nope", "--file", str(self.md))
        self.assertIn("t.0 'T.0'", str(cm.exception))

    def test_list_tabs(self):
        code, out = self.run_cli("--list-tabs")
        self.assertEqual(code, 0)
        self.assertIn("t.1\tT.1\thttps://docs.google.com/document/d/D/edit?tab=t.1", out)


class CheckOrder(unittest.TestCase):
    def doc(self, *paras):
        text = "".join(p + "\n" for p in paras)
        return fake_doc([("t.0", "T", FakeTab(text))])

    def test_blocks_must_appear_in_order(self):
        result = dtp.check("First.\n\nSecond.\n", self.doc("Second.", "First."), "t.0")
        self.assertEqual(result["missing"], ["Second."])

    def test_repeats_must_each_be_present(self):
        result = dtp.check("Same line.\n\nSame line.\n", self.doc("Same line."), "t.0")
        self.assertEqual(result["missing"], ["Same line."])

    def test_a_dropped_short_block_is_not_satisfied_by_earlier_text(self):
        doc = self.doc("Yes", "Heading", "Body text")
        result = dtp.check("Heading\n\nYes\n\nBody text\n", doc, "t.0")
        self.assertEqual(result["missing"], ["Yes"])

    def test_from_index_ignores_old_content(self):
        doc = self.doc("Old paragraph.", "New paragraph.")
        self.assertEqual(dtp.check("Old paragraph.\n", doc, "t.0", from_index=16)["missing"], ["Old paragraph."])
        self.assertEqual(dtp.check("New paragraph.\n", doc, "t.0", from_index=16)["missing"], [])

    def test_astral_characters_warn(self):
        result = dtp.check("Hi \U0001F600 there.\n", self.doc("Hi \U0001F600 there."), "t.0")
        self.assertEqual(result["missing"], [])
        warned = any("Basic Multilingual Plane" in w for w in result["warnings"])
        # 2.1.2 on counts UTF-16 offsets, so the warning stands down
        self.assertEqual(warned, not dtp.writer_features()["utf16"])


class SafetyAndErrors(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_credentials_dir_refused_in_any_case(self):
        creds = self.tmp / "creds"
        (creds).mkdir()
        f = creds / "me@x.com.json"
        f.write_text("{}")
        self.assertTrue(dtp.is_secret(self.tmp / "CREDS" / f.name, creds))

    def test_a_second_spelling_of_a_secret_folder_is_refused(self):
        creds = self.tmp / "creds"
        creds.mkdir()
        (creds / "a.txt").write_text("x")
        data = Path("/System/Volumes/Data")  # on a Mac, every file has this second address
        spelled = [data / creds.resolve().relative_to("/") / "a.txt"] if data.is_dir() else []
        other = self.tmp / "other"
        with mock.patch.object(Path, "resolve", lambda self, strict=False: self):  # a system that does not know that the two are one
            try:
                other.symlink_to(creds, target_is_directory=True)
                spelled.append(other / "a.txt")
            except OSError:  # Windows allows a link only to an admin
                pass
            for path in spelled:
                self.assertTrue(dtp.is_secret(path, creds), path)
        self.assertTrue(dtp.is_secret(self.tmp / ".\u017fsh" / "key", creds))  # a Mac opens .ssh by this name too
        self.assertFalse(dtp.is_secret(self.tmp / "notes.md", creds))
        win = PureWindowsPath  # the rule for Windows paths, tested on every system
        self.assertTrue(dtp._under(win(r"C:\Users\A\.workspace-mcp\credentials\a.json"), win(r"c:/users/a/.workspace-mcp")))

    def test_scribe_home_refused_except_attachments(self):
        with mock.patch.dict(os.environ, {"HOME": str(self.tmp), "USERPROFILE": str(self.tmp)}):
            base = self.tmp / ".workspace-mcp"
            (base / "attachments").mkdir(parents=True)
            (base / "notes.md").write_text("x")
            (base / "attachments" / "ok.md").write_text("x")
            other = self.tmp / "elsewhere"
            self.assertTrue(dtp.is_secret(base / "notes.md", other))
            self.assertFalse(dtp.is_secret(base / "attachments" / "ok.md", other))
            self.assertTrue(dtp.is_secret(self.tmp / ".google_workspace_mcp" / "credentials" / "a.json", other))

    def test_corrupt_credential_is_named_as_corrupt(self):
        from auth.credential_store import LocalDirectoryCredentialStore
        (self.tmp / "me@example.com.json").write_text("not json")
        with mock.patch("auth.credential_store.get_credential_store",
                        return_value=LocalDirectoryCredentialStore(str(self.tmp))):
            with self.assertRaises(dtp.HelperError) as cm:
                dtp.docs_service("me@example.com", self.tmp)
        self.assertIn("could not be parsed", str(cm.exception))

    def test_write_5xx_and_network_errors_mean_outcome_unknown(self):
        from googleapiclient.errors import HttpError
        resp = type("Resp", (), {"status": 503, "reason": "Unavailable"})()
        for exc in (HttpError(resp, b"{}"), ConnectionResetError("reset"), TimeoutError("slow")):
            req = type("R", (), {"execute": staticmethod(mock.Mock(side_effect=exc))})()
            with self.subTest(exc=type(exc).__name__), self.assertRaises(dtp.HelperError) as cm:
                dtp.execute(req, "writing the tab", write=True)
            self.assertEqual(cm.exception.code, dtp.EXIT_UNKNOWN_WRITE)
            self.assertIn("--check", str(cm.exception))
            self.assertEqual(req.execute.call_count, 1, "writes are never retried")

    def test_write_4xx_is_a_plain_error(self):
        from googleapiclient.errors import HttpError
        resp = type("Resp", (), {"status": 400, "reason": "Bad Request"})()
        req = type("R", (), {"execute": staticmethod(mock.Mock(side_effect=HttpError(resp, b"{}")))})()
        with self.assertRaises(dtp.HelperError) as cm:
            dtp.execute(req, "writing the tab", write=True)
        self.assertEqual(cm.exception.code, dtp.EXIT_USAGE)
        self.assertIn("nothing was applied", str(cm.exception))

    def test_reads_retry_network_errors(self):
        calls = mock.Mock(side_effect=[ConnectionResetError("reset"), {"ok": True}])
        req = type("R", (), {"execute": staticmethod(calls)})()
        with mock.patch.object(dtp.time, "sleep"):
            self.assertEqual(dtp.execute(req, "reading"), {"ok": True})
        self.assertEqual(calls.call_count, 2)

    def test_unexpected_exception_exits_2_not_1(self):
        with mock.patch.object(dtp, "run", side_effect=ValueError("boom")), \
                contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as cm:
            dtp.main()
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("unexpected ValueError", err.getvalue())

    def test_bom_is_stripped(self):
        f = self.tmp / "bom.md"
        f.write_bytes("\ufeff# Title\n".encode("utf-8"))
        self.assertEqual(dtp.read_source(str(f), self.tmp / "creds", sandbox=False)[1], "# Title\n")


class EndToEndSafety(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.md = self.tmp / "page.md"
        self.svc = FakeService({"t.0": FakeTab("keep me\n")})
        patcher = mock.patch.object(dtp, "docs_service", return_value=self.svc)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = dtp.run(["--account", "me@example.com", "--doc", "D", "--tab", "t.0", "--file", str(self.md), *args])
        return code, out.getvalue()

    def test_empty_file_never_blanks_the_tab(self):
        for text in ("", "  \n\n", "<!-- only a comment -->\n"):
            self.md.write_text(text, encoding="utf-8")
            with self.subTest(text=text), self.assertRaises(dtp.HelperError) as cm:
                self.run_cli("--write")
            self.assertIn("--allow-empty", str(cm.exception))
        self.assertEqual(self.svc.writes, [])
        self.assertIn("keep me", "".join(c[0] for c in self.svc.tabs["t.0"].cells))

    def test_text_that_renders_to_nothing_never_blanks_the_tab(self):
        self.md.write_text("<div>hi</div>\n", encoding="utf-8")
        with self.assertRaises(dtp.HelperError) as cm:
            self.run_cli("--write")
        self.assertIn("none of it renders", str(cm.exception))
        self.assertEqual(self.svc.writes, [])
        code, out = self.run_cli()
        self.assertEqual(code, dtp.EXIT_OK)
        self.assertIn("WARN - none of the file's text renders", out)
        self.assertEqual(self.svc.writes, [])

    def test_allow_empty_clears_and_check_empty_alone_fails(self):
        self.md.write_text("", encoding="utf-8")
        code, out = self.run_cli("--check")
        self.assertEqual(code, 1)
        self.assertIn("CHECK EMPTY", out)
        code, out = self.run_cli("--write", "--allow-empty")
        self.assertEqual(code, 0, out)
        self.assertNotIn("keep me", "".join(c[0] for c in self.svc.tabs["t.0"].cells))

    def test_write_carries_the_revision_id(self):
        self.md.write_text("New text.\n", encoding="utf-8")
        code, _ = self.run_cli("--write")
        self.assertEqual(code, 0)
        self.assertEqual(self.svc.bodies[0]["writeControl"], {"requiredRevisionId": "rev0"})

    def test_append_check_only_counts_the_appended_part(self):
        self.md.write_text("keep me\n", encoding="utf-8")
        code, out = self.run_cli("--append")
        self.assertEqual(code, 0, out)
        self.assertIn("appended part", out)

    def test_read_back_failure_after_write_is_exit_4(self):
        self.md.write_text("New text.\n", encoding="utf-8")
        self.svc.fail_get_after_write = ConnectionResetError("dropped")
        with mock.patch.object(dtp.time, "sleep"), self.assertRaises(dtp.HelperError) as cm:
            self.run_cli("--write")
        self.assertEqual(cm.exception.code, dtp.EXIT_UNKNOWN_WRITE)
        self.assertIn("the write landed", str(cm.exception))

    def test_astral_characters_refuse_writes_unless_allowed(self):
        self.md.write_text("# Party \U0001F389\n\nText.\n", encoding="utf-8")
        if dtp.writer_features()["utf16"]:
            # 2.1.2 on counts UTF-16 offsets, so emoji no longer shift styles and nothing is refused
            code, out = self.run_cli("--write", "--strict")
            self.assertEqual(code, 0, out)
            self.assertNotIn("Basic Multilingual Plane", out)
            self.assertIn("Party \U0001F389", "".join(c[0] for c in self.svc.tabs["t.0"].cells))
            return
        with self.assertRaises(dtp.HelperError) as cm:
            self.run_cli("--write")
        self.assertIn("--allow-astral", str(cm.exception))
        self.assertEqual(self.svc.writes, [])
        code, out = self.run_cli("--write", "--allow-astral", "--strict")
        self.assertEqual(code, 3, out)
        self.assertEqual(len(self.svc.writes), 1)

    def test_append_after_a_bullet_drops_the_inherited_bullet(self):
        if not dtp.writer_features()["insert"]:
            self.skipTest("converter predates build_markdown_insert_requests (workspace-mcp 2.1.2)")
        tab = self.svc.tabs["t.0"]
        tab.cells = [[c, True, 0] for c in "a bullet\n"]
        self.md.write_text("Plain paragraph.\n", encoding="utf-8")
        code, out = self.run_cli("--append")
        self.assertEqual(code, 0, out)
        self.assertTrue(any("deleteParagraphBullets" in r for r in self.svc.writes[0]))
        paras = [("".join(c[0] for c in cells).strip(), cells[0][1]) for _, _, cells in tab.paragraphs()]
        self.assertEqual(paras[:2], [("a bullet", True), ("Plain paragraph.", False)])

    def test_version_mismatch_refuses_writes(self):
        self.md.write_text("New text.\n", encoding="utf-8")
        with mock.patch.object(dtp, "installed_version", return_value="0.0.1"):
            with self.assertRaises(dtp.HelperError) as cm:
                self.run_cli("--write")
            self.assertIn("Writes are refused", str(cm.exception))
            code, _ = self.run_cli()  # a dry run still works
        self.assertEqual(code, 0)
        self.assertEqual(self.svc.writes, [])


@unittest.skipUnless(shutil.which("uvx"), "uvx not installed")
class Wrapper(unittest.TestCase):
    def test_wrapper_uses_the_pinned_version(self):
        out = subprocess.run([BASH, (SCRIPTS / "doc-tab-populate").as_posix(), "--version"],
                             capture_output=True, text=True, timeout=300)
        self.assertEqual(out.returncode, 0, out.stderr)
        pin, _ = dtp.manifest_info()
        self.assertIn(f"installed {pin}, plugin pin {pin}", out.stdout)

    def test_wrapper_without_a_pin_fails_clearly(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "scripts").mkdir()
        (tmp / ".claude-plugin").mkdir()
        (tmp / ".claude-plugin" / "plugin.json").write_text("{}")
        shutil.copy2(SCRIPTS / "doc-tab-populate", tmp / "scripts" / "doc-tab-populate")
        out = subprocess.run([BASH, (tmp / "scripts" / "doc-tab-populate").as_posix(), "--version"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 2)
        self.assertIn("could not read the workspace-mcp pin", out.stderr)


if __name__ == "__main__":
    unittest.main()
