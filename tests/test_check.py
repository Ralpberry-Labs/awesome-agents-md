"""Tests for tools/agents_md_check.py. Run: python3 -m unittest discover -s tests"""
import importlib.util
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("chk", os.path.join(ROOT, "tools", "agents_md_check.py"))
chk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chk)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def w(self, rel, text):
        p = os.path.join(self.d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    def rules(self):
        return sorted(x["rule"] for x in chk.check(self.d)[1])

    def test_clean(self):
        self.w("AGENTS.md", "# A\nRun `make test`. See [docs](docs/x.md).\n")
        self.w("docs/x.md", "x")
        self.w("CLAUDE.md", "@AGENTS.md\n")
        self.assertEqual(self.rules(), [])

    def test_finds_all_kinds(self):
        self.w("AGENTS.md", "`x`")
        self.w(".github/copilot-instructions.md", "`x`")
        self.w(".github/instructions/tests.instructions.md", "x")
        self.w(".cursor/rules/a.mdc", "x")
        self.w("node_modules/pkg/AGENTS.md", "`x`")
        files = chk.check(self.d)[0]
        self.assertIn(".github/copilot-instructions.md", files)
        self.assertIn(os.path.join(".cursor", "rules", "a.mdc"), files)
        self.assertIn(os.path.join(".github", "instructions", "tests.instructions.md"), files)
        self.assertNotIn(os.path.join("node_modules", "pkg", "AGENTS.md"), files)

    def test_claude_shadow(self):
        self.w("AGENTS.md", "`x`")
        self.w("CLAUDE.md", "# Claude\n`y`")
        self.assertIn("claude-shadow", self.rules())

    def test_claude_local_shadow_and_nested(self):
        self.w("apps/web/AGENTS.md", "`x`")
        self.w("CLAUDE.local.md", "notes")
        self.assertIn("claude-shadow", self.rules())

    def test_sibling_dir_claude_does_not_shadow(self):
        self.w("apps/web/AGENTS.md", "`x`")
        self.w("apps/api/CLAUDE.md", "`y`")
        self.assertNotIn("claude-shadow", self.rules())

    def test_override_sibling_empty_broken_secret(self):
        self.w("svc/AGENTS.md", "`x`")
        self.w("svc/AGENTS.override.md", "`y` [a](missing.md) AKIA" + "ABCDEFGHIJKLMNOP")
        self.w("other/AGENTS.md", "   \n")
        r = self.rules()
        for rule in ("override-sibling", "broken-link", "secret", "empty"):
            self.assertIn(rule, r)

    def test_size_chain(self):
        self.w("AGENTS.md", "`x`\n" + "a" * 20000)
        self.w("pkg/AGENTS.md", "`y`\n" + "b" * 15000)
        self.assertIn("size-chain", self.rules())
        self.w("pkg/AGENTS.md", "`y`\n" + "b" * 5000)
        self.assertNotIn("size-chain", self.rules())

    def test_no_commands_and_long(self):
        self.w("AGENTS.md", "Be nice.\n" * 310)
        r = self.rules()
        self.assertIn("no-commands", r)
        self.assertIn("long", r)

    def test_exit_code(self):
        self.w("AGENTS.md", "[x](nope.md) `a`")
        self.assertEqual(chk.main([self.d]), 1)

    def test_repo_examples_are_clean(self):
        base = os.path.join(ROOT, "examples")
        for name in os.listdir(base):
            files, findings = chk.check(os.path.join(base, name))
            self.assertTrue(files, name)
            self.assertEqual(findings, [], name)


if __name__ == "__main__":
    unittest.main()
