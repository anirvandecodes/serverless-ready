"""Base dataclasses for rules and issues."""

from dataclasses import dataclass, field
from typing import Optional


SEVERITY_ORDER = {"BLOCKER": 0, "WARNING": 1, "INFO": 2}


@dataclass
class Issue:
    rule_id: str
    severity: str          # BLOCKER | WARNING | INFO
    file: str
    line: int
    cell: Optional[int]    # notebook cell index, None for plain files
    message: str
    fix_before: str
    fix_after: str
    fix_docs: str = ""

    @property
    def severity_rank(self) -> int:
        return SEVERITY_ORDER.get(self.severity, 99)

    def location(self) -> str:
        if self.cell is not None:
            return f"cell {self.cell}, line {self.line}"
        return f"line {self.line}"


@dataclass
class RuleDefinition:
    id: str
    enabled: bool
    severity: str
    description: str
    patterns: dict = field(default_factory=dict)
    allowed_spark_configs: list = field(default_factory=list)
    fix_before: str = ""
    fix_after: str = ""
    fix_docs: str = ""
