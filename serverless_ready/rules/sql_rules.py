"""SQL file rule checker using regex."""

import re
from typing import List, Optional
from .base import Issue, RuleDefinition


def check_sql(
    source: str,
    file_path: str,
    rules: List[RuleDefinition],
    cell: Optional[int] = None,
) -> List[Issue]:
    """Run all enabled sql-pattern rules against SQL source."""
    issues = []
    lines = source.splitlines()

    for rule in rules:
        if not rule.enabled:
            continue

        sql_patterns = rule.patterns.get("sql", [])

        # Special handling: spark_config whitelist for SQL SET statements
        if rule.id == "spark_config" and rule.allowed_spark_configs:
            issues.extend(
                _check_sql_spark_config(lines, file_path, rule, cell)
            )
            continue

        for pattern_entry in sql_patterns:
            regex = pattern_entry.get("regex", "")
            if not regex:
                continue
            compiled = re.compile(regex)
            for lineno, line in enumerate(lines, start=1):
                if compiled.search(line):
                    issues.append(
                        Issue(
                            rule_id=rule.id,
                            severity=rule.severity,
                            file=file_path,
                            line=lineno,
                            cell=cell,
                            message=rule.description,
                            fix_before=rule.fix_before,
                            fix_after=rule.fix_after,
                            fix_docs=rule.fix_docs,
                        )
                    )

    return issues


def _check_sql_spark_config(
    lines: List[str],
    file_path: str,
    rule: RuleDefinition,
    cell: Optional[int],
) -> List[Issue]:
    """Flag SET spark.property = value where the property is not in the allowlist."""
    issues = []
    allowed = set(rule.allowed_spark_configs)

    set_re = re.compile(r'(?i)SET\s+(spark\.[a-zA-Z0-9_.]+)')
    for lineno, line in enumerate(lines, start=1):
        match = set_re.search(line)
        if match:
            prop = match.group(1)
            if prop not in allowed:
                issues.append(
                    Issue(
                        rule_id=rule.id,
                        severity=rule.severity,
                        file=file_path,
                        line=lineno,
                        cell=cell,
                        message=f"{rule.description} (property: '{prop}')",
                        fix_before=rule.fix_before,
                        fix_after=rule.fix_after,
                        fix_docs=rule.fix_docs,
                    )
                )
    return issues
