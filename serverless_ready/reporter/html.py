"""Self-contained HTML report generator using Jinja2."""

import os
from typing import Optional
from ..scanner import ScanResult

try:
    from jinja2 import Template
    HAS_JINJA = True
except ImportError:
    HAS_JINJA = False

_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Serverless Ready Report</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f7fa; color: #1a1a2e; }
  .header { background: #1a1a2e; color: white; padding: 32px 40px; }
  .header h1 { font-size: 24px; font-weight: 700; margin-bottom: 4px; }
  .header p { opacity: 0.7; font-size: 14px; }
  .score-card { display: inline-flex; align-items: center; gap: 16px; background: white; border-radius: 12px; padding: 20px 28px; margin: 24px 40px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
  .score-circle { width: 80px; height: 80px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 800; color: white; }
  .score-circle.green  { background: #22c55e; }
  .score-circle.yellow { background: #f59e0b; }
  .score-circle.red    { background: #ef4444; }
  .score-label { font-size: 16px; font-weight: 600; }
  .score-sub   { font-size: 13px; color: #666; margin-top: 4px; }
  .stats { display: flex; gap: 16px; margin: 0 40px 24px; flex-wrap: wrap; }
  .stat { background: white; border-radius: 8px; padding: 16px 24px; min-width: 120px; box-shadow: 0 1px 4px rgba(0,0,0,0.06); }
  .stat-num { font-size: 28px; font-weight: 800; }
  .stat-num.red    { color: #ef4444; }
  .stat-num.yellow { color: #f59e0b; }
  .stat-num.blue   { color: #3b82f6; }
  .stat-label { font-size: 12px; color: #888; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.5px; }
  .controls { margin: 0 40px 16px; display: flex; gap: 8px; flex-wrap: wrap; }
  .btn { border: 1px solid #ddd; background: white; border-radius: 6px; padding: 6px 14px; font-size: 13px; cursor: pointer; transition: all 0.15s; }
  .btn:hover { background: #f0f4ff; border-color: #6366f1; }
  .btn.active { background: #6366f1; color: white; border-color: #6366f1; }
  .file-section { margin: 0 40px 24px; }
  .file-header { font-size: 14px; font-weight: 600; color: #444; background: #eef2ff; padding: 10px 16px; border-radius: 8px 8px 0 0; border: 1px solid #e0e7ff; font-family: monospace; cursor: pointer; user-select: none; display: flex; justify-content: space-between; align-items: center; }
  .file-header:hover { background: #e0e7ff; }
  .file-header .chevron { font-size: 11px; color: #6366f1; transition: transform 0.2s; }
  .file-header.collapsed { border-radius: 8px; }
  .file-header.collapsed .chevron { transform: rotate(-90deg); }
  .file-body { border: 1px solid #e0e7ff; border-top: none; border-radius: 0 0 8px 8px; overflow: hidden; }
  .issue-table { width: 100%; border-collapse: collapse; background: white; }
  .issue-table th { text-align: left; padding: 10px 14px; font-size: 12px; color: #888; text-transform: uppercase; letter-spacing: 0.5px; background: #fafbff; border-bottom: 1px solid #e8eaf0; }
  .issue-table td { padding: 12px 14px; font-size: 13px; border-bottom: 1px solid #f0f2f8; vertical-align: top; }
  .issue-table tr:last-child td { border-bottom: none; }
  .sev { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; }
  .sev.BLOCKER { background: #fee2e2; color: #b91c1c; }
  .sev.WARNING { background: #fef3c7; color: #92400e; }
  .sev.INFO    { background: #dbeafe; color: #1e40af; }
  .rule-id { font-family: monospace; font-size: 12px; color: #6366f1; }
  .fix-block { margin-top: 8px; }
  .fix-label { font-size: 11px; color: #888; margin-bottom: 2px; }
  .code { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 4px; padding: 4px 8px; font-family: monospace; font-size: 12px; display: block; white-space: pre-wrap; }
  .code.before { border-left: 3px solid #ef4444; }
  .code.after  { border-left: 3px solid #22c55e; }
  .docs-link { font-size: 11px; color: #6366f1; text-decoration: none; }
  .docs-link:hover { text-decoration: underline; }
  .no-issues { text-align: center; padding: 48px; color: #22c55e; font-size: 18px; font-weight: 600; }
  footer { text-align: center; padding: 24px; color: #aaa; font-size: 12px; }
</style>
</head>
<body>
<div class="header">
  <h1>Serverless Ready Report</h1>
  <p>Generated: {{ generated_at }} &nbsp;|&nbsp; Path: {{ scan_path }}</p>
</div>

<div class="score-card">
  <div class="score-circle {{ score_color }}">{{ score }}</div>
  <div>
    <div class="score-label">Readiness Score</div>
    <div class="score-sub">{{ score_label }}</div>
  </div>
</div>

<div class="stats">
  <div class="stat"><div class="stat-num">{{ files_scanned }}</div><div class="stat-label">Files Scanned</div></div>
  <div class="stat"><div class="stat-num red">{{ blocker_count }}</div><div class="stat-label">Blockers</div></div>
  <div class="stat"><div class="stat-num yellow">{{ warning_count }}</div><div class="stat-label">Warnings</div></div>
  <div class="stat"><div class="stat-num blue">{{ info_count }}</div><div class="stat-label">Info</div></div>
</div>

{% if issues_by_file %}
<div class="controls">
  <button class="btn active" onclick="filterAll(this)">All</button>
  <button class="btn" onclick="filterSev('BLOCKER', this)">Blockers only</button>
  <button class="btn" onclick="filterSev('WARNING', this)">Warnings only</button>
  <button class="btn" onclick="filterSev('INFO', this)">Info only</button>
  <button class="btn" onclick="collapseAll()" style="margin-left:auto;">Collapse all</button>
  <button class="btn" onclick="expandAll()">Expand all</button>
</div>

{% for fpath, issues in issues_by_file.items() %}
<div class="file-section">
  <div class="file-header" onclick="toggleFile(this)">
    <span>{{ fpath }}</span>
    <span class="chevron">▼</span>
  </div>
  <div class="file-body">
  <table class="issue-table">
    <thead>
      <tr>
        <th>Severity</th>
        <th>Location</th>
        <th>Rule</th>
        <th>Issue &amp; Fix</th>
      </tr>
    </thead>
    <tbody>
    {% for issue in issues %}
      <tr class="issue-row" data-sev="{{ issue.severity }}">
        <td><span class="sev {{ issue.severity }}">{{ issue.severity }}</span></td>
        <td style="white-space:nowrap; font-family:monospace; font-size:12px;">{{ issue.location() }}</td>
        <td><span class="rule-id">{{ issue.rule_id }}</span></td>
        <td>
          <div>{{ issue.message }}</div>
          {% if issue.fix_before or issue.fix_after %}
          <div class="fix-block">
            {% if issue.fix_before %}<div class="fix-label">Before</div><code class="code before">{{ issue.fix_before }}</code>{% endif %}
            {% if issue.fix_after %}<div class="fix-label" style="margin-top:6px;">After</div><code class="code after">{{ issue.fix_after }}</code>{% endif %}
          </div>
          {% endif %}
          {% if issue.fix_docs %}<a class="docs-link" href="{{ issue.fix_docs }}" target="_blank">Docs ↗</a>{% endif %}
        </td>
      </tr>
    {% endfor %}
    </tbody>
  </table>
  </div>
</div>
{% endfor %}

{% else %}
<div class="no-issues">No serverless compatibility issues found!</div>
{% endif %}

<footer>Generated by serverless-ready &nbsp;|&nbsp; <a href="https://docs.databricks.com/aws/en/compute/serverless/limitations" target="_blank">Serverless Limitations Docs</a></footer>

<script>
function toggleFile(header) {
  const body = header.nextElementSibling;
  const collapsed = header.classList.toggle('collapsed');
  body.style.display = collapsed ? 'none' : '';
}
function collapseAll() {
  document.querySelectorAll('.file-header').forEach(h => {
    h.classList.add('collapsed');
    h.nextElementSibling.style.display = 'none';
  });
}
function expandAll() {
  document.querySelectorAll('.file-header').forEach(h => {
    h.classList.remove('collapsed');
    h.nextElementSibling.style.display = '';
  });
}
function filterAll(btn) {
  document.querySelectorAll('.issue-row').forEach(r => r.style.display = '');
  document.querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
}
function filterSev(sev, btn) {
  document.querySelectorAll('.issue-row').forEach(r => {
    r.style.display = r.dataset.sev === sev ? '' : 'none';
  });
  document.querySelectorAll('.btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
}
</script>
</body>
</html>
"""


def generate_html(result: ScanResult, output_path: str, scan_path: str = "") -> None:
    """Write a self-contained HTML report to output_path."""
    if not HAS_JINJA:
        print("Warning: jinja2 not installed — skipping HTML report.")
        return

    import datetime

    score = result.score
    if score >= 80:
        score_color = "green"
        score_label = "Ready for serverless"
    elif score >= 50:
        score_color = "yellow"
        score_label = "Needs work before serverless migration"
    else:
        score_color = "red"
        score_label = "Code is not ready for serverless"

    template = Template(_TEMPLATE)
    html = template.render(
        generated_at=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        scan_path=os.path.abspath(scan_path) if scan_path else "",
        score=score,
        score_color=score_color,
        score_label=score_label,
        files_scanned=result.files_scanned,
        blocker_count=len(result.blockers),
        warning_count=len(result.warnings),
        info_count=len(result.infos),
        issues_by_file=result.issues_by_file(),
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
