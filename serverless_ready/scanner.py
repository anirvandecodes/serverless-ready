"""File walker and rule dispatcher."""

import os
from dataclasses import dataclass, field
from typing import List

from .rules.base import Issue, RuleDefinition
from .rules.python_rules import check_python
from .rules.sql_rules import check_sql
from .rules.notebook_rules import check_notebook

SUPPORTED_EXTENSIONS = {".py", ".sql", ".ipynb"}


@dataclass
class ScanResult:
    issues: List[Issue] = field(default_factory=list)
    files_scanned: int = 0

    @property
    def blockers(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "BLOCKER"]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "WARNING"]

    @property
    def infos(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == "INFO"]

    @property
    def score(self) -> int:
        blockers = self.blockers
        warnings = self.warnings
        infos = self.infos
        if len(blockers) == 0:
            # No blockers: 50–100 range (yellow to green)
            return max(50, 100 - len(warnings) * 5 - len(infos) * 1)
        else:
            # Has blockers: 0–49 range (always red — not ready)
            return max(0, 49 - len(blockers) * 5 - len(warnings) * 2)

    def issues_by_file(self) -> dict:
        grouped: dict = {}
        for issue in sorted(self.issues, key=lambda i: (i.file, i.cell or 0, i.line)):
            grouped.setdefault(issue.file, []).append(issue)
        return grouped


def scan(path: str, rules: List[RuleDefinition]) -> ScanResult:
    """Walk path (file or directory) and run rules on all supported files."""
    result = ScanResult()

    if os.path.isfile(path):
        files = [path]
    else:
        files = []
        for root, dirs, fnames in os.walk(path):
            # Skip hidden dirs and common non-code dirs
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("__pycache__", ".git", "node_modules", ".venv", "venv")]
            for fname in fnames:
                ext = os.path.splitext(fname)[1].lower()
                if ext in SUPPORTED_EXTENSIONS:
                    files.append(os.path.join(root, fname))

    for fpath in sorted(files):
        result.files_scanned += 1
        ext = os.path.splitext(fpath)[1].lower()

        if ext == ".ipynb":
            issues = check_notebook(fpath, rules)
        elif ext == ".py":
            try:
                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                    source = f.read()
            except Exception:
                continue
            issues = check_python(source, fpath, rules)
        elif ext == ".sql":
            try:
                with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                    source = f.read()
            except Exception:
                continue
            issues = check_sql(source, fpath, rules)
        else:
            issues = []

        result.issues.extend(issues)

    return result
