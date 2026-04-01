"""Load and merge rule definitions from YAML files."""

import os
import yaml
from typing import List, Optional
from .rules.base import RuleDefinition

_DEFAULT_RULES_PATH = os.path.join(os.path.dirname(__file__), "default_rules.yaml")


def _parse_rule(raw: dict) -> RuleDefinition:
    fix = raw.get("fix", {})
    return RuleDefinition(
        id=raw["id"],
        enabled=raw.get("enabled", True),
        severity=raw.get("severity", "WARNING").upper(),
        description=raw.get("description", ""),
        patterns=raw.get("patterns", {}),
        allowed_spark_configs=raw.get("allowed_spark_configs", []),
        fix_before=fix.get("before", ""),
        fix_after=fix.get("after", ""),
        fix_docs=fix.get("docs", ""),
    )


def load_rules(
    config_path: Optional[str] = None,
    disabled_ids: Optional[List[str]] = None,
) -> List[RuleDefinition]:
    """
    Load built-in rules from default_rules.yaml.
    If config_path is provided, merge/override with user config:
      - Rules in user config with matching id: override fields
      - Rules in user config with new id: append as custom rules
    disabled_ids: list of rule ids to disable (from --disable CLI flag)
    """
    with open(_DEFAULT_RULES_PATH, "r") as f:
        default_data = yaml.safe_load(f)

    rules_by_id = {r["id"]: r for r in default_data.get("rules", [])}

    if config_path:
        with open(config_path, "r") as f:
            user_data = yaml.safe_load(f)
        for user_rule in user_data.get("rules", []):
            rid = user_rule.get("id")
            if rid in rules_by_id:
                # Merge: user values override defaults
                rules_by_id[rid].update(user_rule)
            else:
                # New custom rule
                rules_by_id[rid] = user_rule

    disabled_set = set(disabled_ids or [])
    result = []
    for raw in rules_by_id.values():
        rule = _parse_rule(raw)
        if rule.id in disabled_set:
            rule.enabled = False
        result.append(rule)

    return result
