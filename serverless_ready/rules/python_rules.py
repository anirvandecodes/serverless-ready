"""Python file rule checker using regex (with AST fallback awareness)."""

import re
from typing import List, Optional
from .base import Issue, RuleDefinition


def check_python(
    source: str,
    file_path: str,
    rules: List[RuleDefinition],
    cell: Optional[int] = None,
) -> List[Issue]:
    """Run all enabled python-pattern rules against source code."""
    issues = []
    lines = source.splitlines()

    for rule in rules:
        if not rule.enabled:
            continue

        python_patterns = rule.patterns.get("python", [])

        # Special handling: spark_config whitelist check
        if rule.id == "spark_config" and rule.allowed_spark_configs:
            issues.extend(
                _check_spark_config(lines, file_path, rule, cell)
            )
            continue

        for pattern_entry in python_patterns:
            regex = pattern_entry.get("regex", "")
            if not regex:
                continue
            compiled = re.compile(regex)
            for lineno, line in enumerate(lines, start=1):
                if line.lstrip().startswith("#"):
                    continue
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


def _check_spark_config(
    lines: List[str],
    file_path: str,
    rule: RuleDefinition,
    cell: Optional[int],
) -> List[Issue]:
    """Flag spark.conf.set() calls where the property is not in the allowlist."""
    issues = []
    allowed = set(rule.allowed_spark_configs)

    capture_re = re.compile(
        r'spark\.conf\.set\s*\(\s*["\']([^"\']+)["\']'
    )
    for lineno, line in enumerate(lines, start=1):
        match = capture_re.search(line)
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
