import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "cli"))

import a11y_eaa_guard  # noqa: E402


class TestA11yEaaGuard(unittest.TestCase):
    def test_accessible_html_scores_100(self) -> None:
        html = (ROOT / "samples" / "accessible.html").read_text(encoding="utf-8")
        report = a11y_eaa_guard.audit_html(html)
        self.assertEqual(report["score"], 100)
        self.assertEqual(report["grade"], "WCAG_AA_READY")
        self.assertEqual(report["findingCount"], 0)

    def test_inaccessible_html_catches_all_8_rules(self) -> None:
        html = (ROOT / "samples" / "inaccessible.html").read_text(encoding="utf-8")
        report = a11y_eaa_guard.audit_html(html)
        rule_ids = {f["rule_id"] for f in report["findings"]}
        expected = {f"A11Y-00{i}" for i in range(1, 9)}
        self.assertEqual(rule_ids, expected)
        self.assertEqual(report["score"], 0)
        self.assertEqual(report["grade"], "NON_COMPLIANT")

    def test_decorative_empty_alt_and_wrapped_label_pass(self) -> None:
        html = """<!DOCTYPE html>
        <html lang="en">
        <head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Clean</title></head>
        <body><main><h1>Clean</h1><img src="bg.png" alt=""><label>Name <input type="text"></label></main></body>
        </html>"""
        report = a11y_eaa_guard.audit_html(html)
        self.assertEqual(report["score"], 100)
        self.assertEqual(report["findingCount"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
