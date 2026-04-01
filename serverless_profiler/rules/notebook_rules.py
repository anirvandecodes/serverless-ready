"""Jupyter notebook (.ipynb) rule checker using nbformat."""

import re
from typing import List
from .base import Issue, RuleDefinition
from .python_rules import check_python
from .sql_rules import check_sql

try:
    import nbformat
    HAS_NBFORMAT = True
except ImportError:
    HAS_NBFORMAT = False

# Magic command → language mapping
MAGIC_LANG = {
    "%python": "python",
    "%sql": "sql",
    "%scala": "scala",
    "%r": "r",
    "%sh": "sh",
    "%md": "md",
    "%run": None,
    "%fs": None,
}

MAGIC_RE = re.compile(r"^\s*%(python|sql|scala|r|sh|md|run|fs)\b", re.IGNORECASE)


def _cell_language(cell_source: str, notebook_language: str) -> str:
    """Detect the effective language of a cell."""
    first_line = cell_source.strip().splitlines()[0] if cell_source.strip() else ""
    m = MAGIC_RE.match(first_line)
    if m:
        return m.group(1).lower()
    return notebook_language


def check_notebook(
    path: str,
    rules: List[RuleDefinition],
) -> List[Issue]:
    """Parse a .ipynb file and run rules per cell."""
    if not HAS_NBFORMAT:
        return []

    try:
        with open(path, "r", encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
    except Exception:
        return []

    # Detect notebook-level default language
    kernel = nb.metadata.get("kernelspec", {}).get("language", "python").lower()
    nb_language = kernel if kernel in ("python", "sql", "scala", "r") else "python"

    issues: List[Issue] = []

    for cell_idx, cell in enumerate(nb.cells, start=1):
        if cell.cell_type not in ("code",):
            continue

        source = cell.get("source", "")
        if not source.strip():
            continue

        # Check notebook_magic rules first (language-level blockers)
        for rule in rules:
            if not rule.enabled:
                continue
            for magic in rule.patterns.get("notebook_magic", []):
                magic_clean = magic.strip().lower()
                first_line = source.strip().splitlines()[0].strip().lower()
                if first_line.startswith(magic_clean):
                    issues.append(
                        Issue(
                            rule_id=rule.id,
                            severity=rule.severity,
                            file=path,
                            line=1,
                            cell=cell_idx,
                            message=rule.description,
                            fix_before=rule.fix_before,
                            fix_after=rule.fix_after,
                            fix_docs=rule.fix_docs,
                        )
                    )

        lang = _cell_language(source, nb_language)

        # Strip magic line before passing to sub-checkers
        lines = source.splitlines()
        if lines and MAGIC_RE.match(lines[0]):
            cell_source = "\n".join(lines[1:])
            line_offset = 1
        else:
            cell_source = source
            line_offset = 0

        if lang == "python":
            cell_issues = check_python(cell_source, path, rules, cell=cell_idx)
        elif lang == "sql":
            cell_issues = check_sql(cell_source, path, rules, cell=cell_idx)
        else:
            cell_issues = []

        # Adjust line numbers to account for stripped magic line
        for issue in cell_issues:
            issue.line += line_offset

        issues.extend(cell_issues)

    return issues
