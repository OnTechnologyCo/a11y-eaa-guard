# A11y EAA Guard

**Zero-Dependency WCAG 2.2 AA, European Accessibility Act (EAA) & US ADA Title II Static HTML Accessibility Auditor.**

- **Live Privacy-Safe Web Auditor (100% Client-Side):** https://ontechnologyco.github.io/a11y-eaa-guard/
- **Release ZIP:** https://github.com/OnTechnologyCo/a11y-eaa-guard/releases/tag/v1.0.0

## Why A11y EAA Guard?
With the **European Accessibility Act (EAA)** in force since June 2025 and **US DOJ ADA Title II** web accessibility rules taking effect in April 2026, shipping accessible HTML is a legal requirement — and regulatory bodies reject quick-fix overlay widgets. `a11y-eaa-guard` audits static HTML in CI/CD or directly in your browser with zero external dependencies.

## 8 WCAG 2.2 AA / EAA / ADA Rules
| Rule | Severity | WCAG Criterion | Check |
|---|---|---|---|
| `A11Y-001` | HIGH | WCAG 3.1.1 (A) | Missing `<html lang="...">` document language |
| `A11Y-002` | HIGH | WCAG 2.4.2 (A) | Missing or empty `<title>` |
| `A11Y-003` | CRITICAL | WCAG 1.1.1 (A) | `<img>` missing `alt` attribute |
| `A11Y-004` | CRITICAL | WCAG 1.3.1 / 3.3.2 (A) | Form controls missing `<label>` or `aria-label` |
| `A11Y-005` | HIGH | WCAG 4.1.2 (A) | Empty accessible name on `<button>` or `<a href>` |
| `A11Y-006` | MEDIUM | WCAG 2.4.1 / 1.3.1 (A) | Missing `<main>` landmark or `<h1>` heading |
| `A11Y-007` | HIGH | WCAG 1.4.4 (AA) | Viewport meta disabling pinch-to-zoom |
| `A11Y-008` | MEDIUM | WCAG 2.1.1 / 2.4.3 (A) | Positive `tabindex > 0` or clickable `<div>`/`<span>` without keyboard role |

## Quickstart (CLI)
```bash
python cli/a11y_eaa_guard.py samples/accessible.html
python cli/a11y_eaa_guard.py samples/inaccessible.html --json
```

## Run Tests
```bash
python -m unittest discover -v
```

## License
MIT
