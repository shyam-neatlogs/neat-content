import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


class AudienceTests(unittest.TestCase):
    def test_only_own_words_grouped_by_kind(self):
        from scripts.voice_audit import audit

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "kit.zip"
            with ZipFile(path, "w") as z:
                for i, kind in enumerate(("orig", "reply", "quote")):
                    z.writestr(
                        f"a/personas/U1/samples/x/{i}.md",
                        f"---\nkind: {kind}\ndate: 2026-01-01\nlikes: 4\n---\nown text\n\n[quoted post]\nmore words here",
                    )
                z.writestr("a/holdout/U1/samples/x/4.md", "Private held out")
            report = audit(path)
            self.assertEqual(len(report), 3)
            self.assertEqual(report["x/quote"]["median_words"], 2)
            self.assertNotIn("own text", str(report))
            with ZipFile(path, "a") as z:
                z.writestr("a/personas/U2/samples/x/4.md", "another person")
            with self.assertRaises(ValueError):
                audit(path)
