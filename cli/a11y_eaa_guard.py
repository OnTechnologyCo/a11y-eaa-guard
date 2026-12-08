#!/usr/bin/env python3
"""A11y EAA Guard — Zero-Dependency WCAG 2.2 AA / EAA / ADA Title II Static HTML Auditor."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


SEVERITY_PENALTY = {
    "CRITICAL": 20,
    "HIGH": 15,
    "MEDIUM": 10,
    "LOW": 5,
}

NON_LABEL_INPUT_TYPES = {"hidden", "submit", "button", "reset", "image"}


@dataclass
class Finding:
    rule_id: str
    severity: str
    wcag: str
    message: str
    remediation: str


class _HtmlA11yCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: Optional[str] = None
        self.title_text: List[str] = []
        self.in_title = False
        self.has_main = False
        self.has_h1 = False
        self.viewport_blocks_zoom = False
        self.imgs_missing_alt = 0
        self.label_for_ids: Set[str] = set()
        self.label_depth = 0
        self.unlabeled_controls: List[str] = []
        self.positive_tabindex = 0
        self.clickable_non_semantic = 0

        # Track open interactive elements (<button>, <a href>)
        self._interactive_stack: List[Dict[str, Any]] = []
        self.empty_interactives: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}

        if t == "html":
            lang = attr_map.get("lang", "").strip()
            if lang:
                self.html_lang = lang
        elif t == "title":
            self.in_title = True
        elif t == "main" or attr_map.get("role", "").lower() == "main":
            self.has_main = True
        elif t == "h1":
            self.has_h1 = True
        elif t == "meta" and attr_map.get("name", "").lower() == "viewport":
            content = attr_map.get("content", "").lower()
            if re.search(r"user-scalable\s*=\s*(no|0)\b", content) or re.search(
                r"maximum-scale\s*=\s*1(\.0+)?(\s|,|$)", content
            ):
                self.viewport_blocks_zoom = True
        elif t == "img":
            if "alt" not in attr_map:
                self.imgs_missing_alt += 1
            elif self._interactive_stack and attr_map.get("alt", "").strip():
                self._interactive_stack[-1]["has_name"] = True
        elif t == "label":
            self.label_depth += 1
            if attr_map.get("for", "").strip():
                self.label_for_ids.add(attr_map["for"].strip())
        elif t in {"input", "select", "textarea"}:
            itype = attr_map.get("type", "text").lower() if t == "input" else t
            if itype not in NON_LABEL_INPUT_TYPES:
                has_aria = bool(attr_map.get("aria-label", "").strip() or attr_map.get("aria-labelledby", "").strip())
                cid = attr_map.get("id", "").strip()
                if not has_aria and self.label_depth == 0:
                    self.unlabeled_controls.append(cid or f"<{t}>")
        elif t == "button" or (t == "a" and "href" in attr_map):
            has_name = bool(
                attr_map.get("aria-label", "").strip()
                or attr_map.get("aria-labelledby", "").strip()
                or attr_map.get("title", "").strip()
            )
            self._interactive_stack.append({"tag": t, "has_name": has_name})

        # Tabindex > 0
        if "tabindex" in attr_map:
            try:
                if int(attr_map["tabindex"].strip()) > 0:
                    self.positive_tabindex += 1
            except ValueError:
                pass

        # Clickable div/span without keyboard support
        if t in {"div", "span"} and "onclick" in attr_map:
            if "tabindex" not in attr_map or "role" not in attr_map:
                self.clickable_non_semantic += 1

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == "label" and self.label_depth > 0:
            self.label_depth -= 1
        elif t in {"button", "a"} and self._interactive_stack:
            top = self._interactive_stack[-1]
            if top["tag"] == t:
                self._interactive_stack.pop()
                if not top["has_name"]:
                    self.empty_interactives.append(f"<{t}>")

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if self.in_title:
            self.title_text.append(data)
        if text and self._interactive_stack:
            self._interactive_stack[-1]["has_name"] = True


def audit_html(html: str) -> Dict[str, Any]:
    col = _HtmlA11yCollector()
    col.feed(html)
    col.close()

    # Resolve any controls that had an id matched by a later <label for="...">
    truly_unlabeled = [c for c in col.unlabeled_controls if c not in col.label_for_ids]

    findings: List[Finding] = []

    if not col.html_lang:
        findings.append(
            Finding(
                rule_id="A11Y-001",
                severity="HIGH",
                wcag="WCAG 3.1.1 (A)",
                message="Document <html> element is missing a valid 'lang' attribute.",
                remediation="Add lang='en' (or your primary BCP-47 language code) to the <html> tag.",
            )
        )

    if not "".join(col.title_text).strip():
        findings.append(
            Finding(
                rule_id="A11Y-002",
                severity="HIGH",
                wcag="WCAG 2.4.2 (A)",
                message="Document is missing a descriptive non-empty <title> element.",
                remediation="Add a concise, unique <title> inside <head> describing the page purpose.",
            )
        )

    if col.imgs_missing_alt > 0:
        findings.append(
            Finding(
                rule_id="A11Y-003",
                severity="CRITICAL",
                wcag="WCAG 1.1.1 (A)",
                message=f"{col.imgs_missing_alt} <img> element(s) missing an 'alt' attribute.",
                remediation="Provide descriptive alt text for informative images, or alt='' for purely decorative images.",
            )
        )

    if truly_unlabeled:
        findings.append(
            Finding(
                rule_id="A11Y-004",
                severity="CRITICAL",
                wcag="WCAG 1.3.1 / 3.3.2 (A)",
                message=f"{len(truly_unlabeled)} form control(s) missing an associated <label> or aria-label.",
                remediation="Associate every <input>/<select>/<textarea> with <label for='id'> or aria-label.",
            )
        )

    if col.empty_interactives:
        findings.append(
            Finding(
                rule_id="A11Y-005",
                severity="HIGH",
                wcag="WCAG 4.1.2 (A)",
                message=f"{len(col.empty_interactives)} interactive element(s) ({', '.join(col.empty_interactives[:5])}) have no accessible name.",
                remediation="Add visible text, aria-label, or an <img alt='...'> inside every <button> and <a href>.",
            )
        )

    if not col.has_main or not col.has_h1:
        missing_parts = []
        if not col.has_main:
            missing_parts.append("<main> landmark")
        if not col.has_h1:
            missing_parts.append("<h1> primary heading")
        findings.append(
            Finding(
                rule_id="A11Y-006",
                severity="MEDIUM",
                wcag="WCAG 2.4.1 / 1.3.1 (A)",
                message="Missing structural semantics: " + " and ".join(missing_parts) + ".",
                remediation="Wrap primary content in <main> and provide a clear <h1> page heading.",
            )
        )

    if col.viewport_blocks_zoom:
        findings.append(
            Finding(
                rule_id="A11Y-007",
                severity="HIGH",
                wcag="WCAG 1.4.4 (AA)",
                message="Viewport meta tag disables user pinch-to-zoom (user-scalable=no or maximum-scale=1).",
                remediation="Use <meta name='viewport' content='width=device-width, initial-scale=1.0'> without zoom locks.",
            )
        )

    if col.positive_tabindex > 0 or col.clickable_non_semantic > 0:
        details = []
        if col.positive_tabindex > 0:
            details.append(f"{col.positive_tabindex} positive tabindex (>0)")
        if col.clickable_non_semantic > 0:
            details.append(f"{col.clickable_non_semantic} clickable <div>/<span> without role+tabindex")
        findings.append(
            Finding(
                rule_id="A11Y-008",
                severity="MEDIUM",
                wcag="WCAG 2.1.1 / 2.4.3 (A)",
                message="Keyboard & focus order barrier: " + " and ".join(details) + ".",
                remediation="Use native <button>/<a> elements and rely on natural DOM order (tabindex='0' or '-1' only).",
            )
        )

    penalty = sum(SEVERITY_PENALTY.get(f.severity, 10) for f in findings)
    score = max(0, 100 - penalty)
    if score >= 85 and not any(f.severity == "CRITICAL" for f in findings):
        grade = "WCAG_AA_READY"
    elif score >= 50:
        grade = "NEEDS_REMEDIATION"
    else:
        grade = "NON_COMPLIANT"

    return {
        "score": score,
        "grade": grade,
        "findingCount": len(findings),
        "findings": [asdict(f) for f in findings],
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="A11y EAA Guard — WCAG 2.2 AA / EAA / ADA Title II Static HTML Accessibility Auditor"
    )
    parser.add_argument("html_file", help="Path to HTML file to audit")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output JSON report")
    parser.add_argument("--min-score", type=int, default=85, help="Minimum passing score (default: 85)")
    args = parser.parse_args(argv)

    path = Path(args.html_file)
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 2

    html = path.read_text(encoding="utf-8-sig")
    report = audit_html(html)
    report["file"] = str(path)

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"A11y EAA Guard — {path.name}")
        print(f"Score: {report['score']}/100 ({report['grade']}) | Findings: {report['findingCount']}")
        if not report["findings"]:
            print("PASS: No static WCAG 2.2 AA / EAA / ADA Title II barriers detected.")
        else:
            for f in report["findings"]:
                print(f"  [{f['severity']}] {f['rule_id']} ({f['wcag']}): {f['message']}")
                print(f"      Fix: {f['remediation']}")

    return 0 if report["score"] >= args.min_score else 1


if __name__ == "__main__":
    raise SystemExit(main())
