import tempfile
import unittest
from pathlib import Path
from agent_skill_lint.cli import lint_file,lint_path

class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        self.skill=self.root/"test-skill";self.skill.mkdir()
        self.file=self.skill/"SKILL.md"
    def tearDown(self): self.tmp.cleanup()
    def check(self,raw):
        self.file.write_text(raw,encoding="utf-8")
        return {f.code for f in lint_file(self.file)[0]}
    def valid(self,body="Instructions"):
        return "---\nname: test-skill\ndescription: Use for testing.\n---\n"+body
    def test_reference_definitions(self):
        (self.skill / "local file.md").touch()
        body = ('[guide][doc]\n[doc]: <local file.md> "title"\n'
                '[site]: https://example.org/path\n~~~md\n[example]: missing.md\n~~~')
        self.assertEqual(self.check(self.valid(body)), set())
        self.assertIn("broken-link", self.check(self.valid(body + "\n  [other]: missing.md")))

    def test_valid(self): self.assertEqual(self.check(self.valid()),set())
    def test_missing_frontmatter(self): self.assertIn("frontmatter",self.check("text"))
    def test_bad_name(self): self.assertIn("name",self.check(self.valid().replace("test-skill","Bad--Name")))
    def test_name_mismatch(self): self.assertIn("directory",self.check(self.valid().replace("test-skill","other")))
    def test_duplicate_yaml(self): self.assertIn("yaml",self.check(self.valid().replace("description:","name: duplicate\ndescription:")))
    def test_invalid_metadata(self): self.assertIn("metadata",self.check(self.valid().replace("description:","metadata: {count: 2}\ndescription:")))
    def test_broken_links(self):
        self.assertIn("broken-link",self.check(self.valid("[x](missing.md)")))
        self.assertNotIn("broken-link",self.check(self.valid("```md\n[x](missing.md)\n```")))
    def test_escape(self): self.assertIn("external-path",self.check(self.valid("[x](../outside.md)")))
    def test_duplicates(self):
        self.check(self.valid())
        second=self.root/"nested"/"test-skill";second.mkdir(parents=True)
        (second/"SKILL.md").write_text(self.valid())
        findings,count=lint_path(self.root)
        self.assertEqual(count,2);self.assertIn("duplicate-name",{f.code for f in findings})
    def test_no_skills(self): self.assertEqual(lint_path(self.root)[1],0)
