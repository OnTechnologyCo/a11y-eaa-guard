(function () {
  "use strict";

  const SEVERITY_PENALTY = { CRITICAL: 20, HIGH: 15, MEDIUM: 10, LOW: 5 };
  const NON_LABEL_INPUT_TYPES = new Set(["hidden", "submit", "button", "reset", "image"]);

  const SAMPLE_INACCESSIBLE = [
    "<!DOCTYPE html>",
    "<html>",
    "<head>",
    '  <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">',
    "  <title></title>",
    "</head>",
    "<body>",
    '  <div class="header">Welcome</div>',
    '  <img src="hero.png">',
    "  <form>",
    '    <input type="email" placeholder="Email">',
    '    <button type="submit"></button>',
    "  </form>",
    '  <a href="/promo"></a>',
    '  <div onclick="openModal()" tabindex="5">Click here</div>',
    "</body>",
    "</html>"
  ].join("\n");

  const SAMPLE_ACCESSIBLE = [
    "<!DOCTYPE html>",
    '<html lang="en">',
    "<head>",
    '  <meta charset="UTF-8">',
    '  <meta name="viewport" content="width=device-width, initial-scale=1.0">',
    "  <title>Acme Accessible Checkout</title>",
    "</head>",
    "<body>",
    "  <main>",
    "    <h1>Checkout</h1>",
    '    <img src="shield.svg" alt="Verified SSL Security Badge">',
    "    <form>",
    '      <label for="email">Work Email</label>',
    '      <input id="email" type="email" required>',
    '      <button type="submit">Complete Purchase</button>',
    "    </form>",
    '    <a href="/support">Contact Accessibility Support</a>',
    "  </main>",
    "</body>",
    "</html>"
  ].join("\n");

  function auditHtml(rawHtml) {
    const parser = new DOMParser();
    const doc = parser.parseFromString(rawHtml, "text/html");
    const findings = [];

    // A11Y-001: <html lang>
    const htmlLang = (doc.documentElement && doc.documentElement.getAttribute("lang") || "").trim();
    if (!htmlLang) {
      findings.push({
        rule_id: "A11Y-001",
        severity: "HIGH",
        wcag: "WCAG 3.1.1 (A)",
        message: "Document <html> element is missing a valid 'lang' attribute.",
        remediation: "Add lang='en' (or your primary BCP-47 language code) to <html>."
      });
    }

    // A11Y-002: <title>
    const titleEl = doc.querySelector("title");
    if (!titleEl || !titleEl.textContent.trim()) {
      findings.push({
        rule_id: "A11Y-002",
        severity: "HIGH",
        wcag: "WCAG 2.4.2 (A)",
        message: "Document is missing a descriptive non-empty <title> element.",
        remediation: "Add a concise, unique <title> inside <head>."
      });
    }

    // A11Y-003: <img> missing alt
    const imgsMissingAlt = Array.from(doc.querySelectorAll("img")).filter(function (img) {
      return !img.hasAttribute("alt");
    });
    if (imgsMissingAlt.length > 0) {
      findings.push({
        rule_id: "A11Y-003",
        severity: "CRITICAL",
        wcag: "WCAG 1.1.1 (A)",
        message: imgsMissingAlt.length + " <img> element(s) missing an 'alt' attribute.",
        remediation: "Provide descriptive alt text for informative images, or alt='' for decorative images."
      });
    }

    // A11Y-004: Unlabeled form controls
    const labelFors = new Set(
      Array.from(doc.querySelectorAll("label[for]"))
        .map(function (l) { return (l.getAttribute("for") || "").trim(); })
        .filter(Boolean)
    );
    const unlabeled = Array.from(doc.querySelectorAll("input, select, textarea")).filter(function (el) {
      if (el.tagName.toLowerCase() === "input") {
        const t = (el.getAttribute("type") || "text").toLowerCase();
        if (NON_LABEL_INPUT_TYPES.has(t)) return false;
      }
      if ((el.getAttribute("aria-label") || "").trim() || (el.getAttribute("aria-labelledby") || "").trim()) {
        return false;
      }
      if (el.closest("label")) return false;
      const id = (el.getAttribute("id") || "").trim();
      if (id && labelFors.has(id)) return false;
      return true;
    });
    if (unlabeled.length > 0) {
      findings.push({
        rule_id: "A11Y-004",
        severity: "CRITICAL",
        wcag: "WCAG 1.3.1 / 3.3.2 (A)",
        message: unlabeled.length + " form control(s) missing an associated <label> or aria-label.",
        remediation: "Associate every <input>/<select>/<textarea> with <label for='id'> or aria-label."
      });
    }

    // A11Y-005: Empty interactive elements
    const emptyInteractives = Array.from(doc.querySelectorAll("button, a[href]")).filter(function (el) {
      const hasAttr = Boolean(
        (el.getAttribute("aria-label") || "").trim() ||
        (el.getAttribute("aria-labelledby") || "").trim() ||
        (el.getAttribute("title") || "").trim()
      );
      if (hasAttr) return false;
      if ((el.textContent || "").trim()) return false;
      const imgWithAlt = el.querySelector("img[alt]");
      if (imgWithAlt && (imgWithAlt.getAttribute("alt") || "").trim()) return false;
      return true;
    });
    if (emptyInteractives.length > 0) {
      findings.push({
        rule_id: "A11Y-005",
        severity: "HIGH",
        wcag: "WCAG 4.1.2 (A)",
        message: emptyInteractives.length + " interactive element(s) (<button>/<a href>) have no accessible name.",
        remediation: "Add visible text, aria-label, or an <img alt='...'> inside every <button> and <a href>."
      });
    }

    // A11Y-006: <main> landmark and <h1>
    const hasMain = Boolean(doc.querySelector("main, [role='main']"));
    const hasH1 = Boolean(doc.querySelector("h1"));
    if (!hasMain || !hasH1) {
      const missing = [];
      if (!hasMain) missing.push("<main> landmark");
      if (!hasH1) missing.push("<h1> primary heading");
      findings.push({
        rule_id: "A11Y-006",
        severity: "MEDIUM",
        wcag: "WCAG 2.4.1 / 1.3.1 (A)",
        message: "Missing structural semantics: " + missing.join(" and ") + ".",
        remediation: "Wrap primary content in <main> and provide a clear <h1> page heading."
      });
    }

    // A11Y-007: Viewport zoom lock
    const viewportMeta = doc.querySelector("meta[name='viewport' i]");
    const vpContent = viewportMeta ? (viewportMeta.getAttribute("content") || "").toLowerCase() : "";
    if (/user-scalable\s*=\s*(no|0)\b/.test(vpContent) || /maximum-scale\s*=\s*1(\.0+)?(\s|,|$)/.test(vpContent)) {
      findings.push({
        rule_id: "A11Y-007",
        severity: "HIGH",
        wcag: "WCAG 1.4.4 (AA)",
        message: "Viewport meta tag disables user pinch-to-zoom (user-scalable=no or maximum-scale=1).",
        remediation: "Use <meta name='viewport' content='width=device-width, initial-scale=1.0'> without zoom locks."
      });
    }

    // A11Y-008: Positive tabindex or clickable div/span without keyboard support
    const positiveTab = Array.from(doc.querySelectorAll("[tabindex]")).filter(function (el) {
      const v = parseInt((el.getAttribute("tabindex") || "").trim(), 10);
      return !isNaN(v) && v > 0;
    }).length;
    const clickableDivSpan = Array.from(doc.querySelectorAll("div[onclick], span[onclick]")).filter(function (el) {
      return !el.hasAttribute("tabindex") || !el.hasAttribute("role");
    }).length;
    if (positiveTab > 0 || clickableDivSpan > 0) {
      const parts = [];
      if (positiveTab > 0) parts.push(positiveTab + " positive tabindex (>0)");
      if (clickableDivSpan > 0) parts.push(clickableDivSpan + " clickable <div>/<span> without role+tabindex");
      findings.push({
        rule_id: "A11Y-008",
        severity: "MEDIUM",
        wcag: "WCAG 2.1.1 / 2.4.3 (A)",
        message: "Keyboard & focus order barrier: " + parts.join(" and ") + ".",
        remediation: "Use native <button>/<a> elements and avoid positive tabindex values."
      });
    }

    const penalty = findings.reduce(function (acc, f) {
      return acc + (SEVERITY_PENALTY[f.severity] || 10);
    }, 0);
    const score = Math.max(0, 100 - penalty);
    const hasCritical = findings.some(function (f) { return f.severity === "CRITICAL"; });
    const grade = score >= 85 && !hasCritical ? "WCAG_AA_READY" : score >= 50 ? "NEEDS_REMEDIATION" : "NON_COMPLIANT";

    return { score: score, grade: grade, findings: findings };
  }

  function renderAudit(rawHtml) {
    const report = auditHtml(rawHtml);
    const banner = document.getElementById("scoreBanner");
    const list = document.getElementById("findingsList");

    while (list.firstChild) list.removeChild(list.firstChild);

    banner.className = "score-banner " + (report.grade === "WCAG_AA_READY" ? "pass" : report.grade === "NEEDS_REMEDIATION" ? "warn" : "fail");
    banner.textContent = "WCAG 2.2 AA Score: " + report.score + "/100 (" + report.grade + ") · " + report.findings.length + " finding(s)";

    if (report.findings.length === 0) {
      const li = document.createElement("li");
      li.className = "finding-item";
      li.textContent = "PASS: All 8 static WCAG 2.2 AA / EAA / ADA Title II checks satisfied.";
      list.appendChild(li);
      return;
    }

    report.findings.forEach(function (f) {
      const li = document.createElement("li");
      li.className = "finding-item";

      const head = document.createElement("div");
      head.className = "finding-head";

      const sev = document.createElement("span");
      sev.className = "sev sev-" + f.severity;
      sev.textContent = f.severity;

      const title = document.createElement("span");
      title.textContent = f.rule_id + " · " + f.wcag;

      head.appendChild(sev);
      head.appendChild(title);

      const msg = document.createElement("p");
      msg.className = "finding-msg";
      msg.textContent = f.message;

      const fix = document.createElement("p");
      fix.className = "finding-fix";
      fix.textContent = "Fix: " + f.remediation;

      li.appendChild(head);
      li.appendChild(msg);
      li.appendChild(fix);
      list.appendChild(li);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("htmlInput");
    document.getElementById("auditBtn").addEventListener("click", function () {
      renderAudit(input.value);
    });
    document.getElementById("loadInaccessibleBtn").addEventListener("click", function () {
      input.value = SAMPLE_INACCESSIBLE;
      renderAudit(input.value);
    });
    document.getElementById("loadAccessibleBtn").addEventListener("click", function () {
      input.value = SAMPLE_ACCESSIBLE;
      renderAudit(input.value);
    });
    document.getElementById("fileInput").addEventListener("change", function (ev) {
      const file = ev.target.files && ev.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function () {
        input.value = String(reader.result || "");
        renderAudit(input.value);
      };
      reader.readAsText(file);
    });

    input.value = SAMPLE_INACCESSIBLE;
    renderAudit(input.value);
  });
})();
