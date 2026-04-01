"""Unit tests for individual rules and end-to-end scanning."""

import os
import sys
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from serverless_profiler.rule_loader import load_rules
from serverless_profiler.rules.python_rules import check_python
from serverless_profiler.rules.sql_rules import check_sql
from serverless_profiler.scanner import scan

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
def rules():
    return load_rules()


def issues_for_rule(issues, rule_id):
    return [i for i in issues if i.rule_id == rule_id]


# ── Python rules ──────────────────────────────────────────────────────────────

class TestRDDApi:
    def test_rdd_detected(self, rules):
        src = "result = df.rdd.map(lambda x: x[0])"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "rdd_api" for i in issues)

    def test_spark_context_detected(self, rules):
        src = "sc = SparkContext()"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "rdd_api" for i in issues)

    def test_map_partitions_detected(self, rules):
        src = "rdd.mapPartitions(lambda it: [sum(it)])"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "rdd_api" for i in issues)

    def test_parallelize_detected(self, rules):
        src = "sc.parallelize([1, 2, 3])"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "rdd_api" for i in issues)


class TestCacheApi:
    def test_cache_detected(self, rules):
        src = "df.cache()"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "cache_api" for i in issues)

    def test_persist_detected(self, rules):
        src = "df.persist()"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "cache_api" for i in issues)


class TestDbfsAccess:
    def test_dbfs_path_detected(self, rules):
        src = "df = spark.read.csv('dbfs:/mnt/data.csv')"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "dbfs_access" for i in issues)

    def test_dbfs_mount_detected(self, rules):
        src = "dbutils.fs.mount(source='s3://bucket', mount_point='/mnt/data')"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "dbfs_access" for i in issues)

    def test_volume_path_not_flagged(self, rules):
        src = 'df = spark.read.csv("/Volumes/catalog/schema/vol/data.csv")'
        issues = check_python(src, "test.py", rules)
        assert not any(i.rule_id == "dbfs_access" for i in issues)


class TestStreamingTrigger:
    def test_trigger_once_detected(self, rules):
        src = "query = df.writeStream.trigger(Trigger.Once()).start()"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "streaming_trigger" for i in issues)

    def test_trigger_available_now_not_flagged(self, rules):
        src = "query = df.writeStream.trigger(availableNow=True).start()"
        issues = check_python(src, "test.py", rules)
        assert not any(i.rule_id == "streaming_trigger" for i in issues)


class TestEnvVariables:
    def test_environ_get_detected(self, rules):
        src = "token = os.environ.get('TOKEN')"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "env_variables" for i in issues)

    def test_getenv_detected(self, rules):
        src = "token = os.getenv('TOKEN')"
        issues = check_python(src, "test.py", rules)
        assert any(i.rule_id == "env_variables" for i in issues)


class TestSparkConfig:
    def test_blocked_property_detected(self, rules):
        src = "spark.conf.set('spark.executor.memory', '4g')"
        issues = check_python(src, "test.py", rules)
        flagged = issues_for_rule(issues, "spark_config")
        assert len(flagged) == 1
        assert "spark.executor.memory" in flagged[0].message

    def test_allowed_property_not_flagged(self, rules):
        src = "spark.conf.set('spark.sql.shuffle.partitions', '200')"
        issues = check_python(src, "test.py", rules)
        assert not any(i.rule_id == "spark_config" for i in issues)

    def test_allowed_timezone_not_flagged(self, rules):
        src = "spark.conf.set('spark.sql.session.timeZone', 'UTC')"
        issues = check_python(src, "test.py", rules)
        assert not any(i.rule_id == "spark_config" for i in issues)


# ── SQL rules ─────────────────────────────────────────────────────────────────

class TestSqlRules:
    def test_load_data_detected(self, rules):
        sql = "LOAD DATA INPATH '/mnt/data.csv' INTO TABLE my_table;"
        issues = check_sql(sql, "test.sql", rules)
        assert any(i.rule_id == "hive_syntax" for i in issues)

    def test_cache_table_detected(self, rules):
        sql = "CACHE TABLE orders;"
        issues = check_sql(sql, "test.sql", rules)
        assert any(i.rule_id == "cache_api" for i in issues)

    def test_global_temp_view_detected(self, rules):
        sql = "SELECT * FROM global_temp.my_view;"
        issues = check_sql(sql, "test.sql", rules)
        assert any(i.rule_id == "global_temp_view" for i in issues)

    def test_blocked_sql_config_detected(self, rules):
        sql = "SET spark.executor.memory = 4g;"
        issues = check_sql(sql, "test.sql", rules)
        assert any(i.rule_id == "spark_config" for i in issues)

    def test_allowed_sql_config_not_flagged(self, rules):
        sql = "SET spark.sql.shuffle.partitions = 200;"
        issues = check_sql(sql, "test.sql", rules)
        assert not any(i.rule_id == "spark_config" for i in issues)

    def test_hive_variable_detected(self, rules):
        sql = "SELECT * FROM ${hivevar:my_table};"
        issues = check_sql(sql, "test.sql", rules)
        assert any(i.rule_id == "hive_syntax" for i in issues)


# ── End-to-end scanner tests ──────────────────────────────────────────────────

class TestScanner:
    def test_bad_etl_has_blockers(self, rules):
        result = scan(os.path.join(FIXTURES, "bad_etl.py"), rules)
        assert result.files_scanned == 1
        assert len(result.blockers) > 0

    def test_good_etl_has_no_blockers(self, rules):
        result = scan(os.path.join(FIXTURES, "good_etl.py"), rules)
        assert result.files_scanned == 1
        assert len(result.blockers) == 0

    def test_bad_sql_has_issues(self, rules):
        result = scan(os.path.join(FIXTURES, "bad_queries.sql"), rules)
        assert result.files_scanned == 1
        assert len(result.issues) > 0

    def test_score_range(self, rules):
        result = scan(os.path.join(FIXTURES, "bad_etl.py"), rules)
        assert 0 <= result.score <= 100

    def test_allowed_configs_not_flagged_in_bad_etl(self, rules):
        result = scan(os.path.join(FIXTURES, "bad_etl.py"), rules)
        config_issues = issues_for_rule(result.issues, "spark_config")
        # Only the 2 bad configs should be flagged, not the 2 allowed ones
        blocked_props = [i.message for i in config_issues]
        assert not any("spark.sql.shuffle.partitions" in m for m in blocked_props)
        assert not any("spark.sql.session.timeZone" in m for m in blocked_props)


# ── Rule loader / configurability tests ──────────────────────────────────────

class TestRuleLoader:
    def test_disable_rule(self):
        rules = load_rules(disabled_ids=["cache_api"])
        cache_rule = next(r for r in rules if r.id == "cache_api")
        assert not cache_rule.enabled

    def test_all_rules_loaded(self):
        rules = load_rules()
        rule_ids = [r.id for r in rules]
        expected = ["rdd_api", "cache_api", "dbfs_access", "streaming_trigger",
                    "global_temp_view", "hive_syntax", "r_language", "scala_notebook",
                    "spark_config", "env_variables", "jar_library", "spark_logs"]
        for eid in expected:
            assert eid in rule_ids, f"Rule '{eid}' not found in loaded rules"

    def test_severity_values(self):
        rules = load_rules()
        for rule in rules:
            assert rule.severity in ("BLOCKER", "WARNING", "INFO")
