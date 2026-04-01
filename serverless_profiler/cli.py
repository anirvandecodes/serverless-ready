"""CLI entry point for serverless-profiler."""

import os
import sys
import shutil

import click

from .rule_loader import load_rules, _DEFAULT_RULES_PATH
from .scanner import scan
from .reporter.console import print_report
from .reporter.html import generate_html


@click.group()
@click.version_option(package_name="serverless-profiler")
def main():
    """serverless-profiler — Scan your Databricks codebase for serverless compute compatibility."""


@main.command()
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("--config", "-c", default=None, type=click.Path(exists=True), help="Path to custom rules YAML config.")
@click.option("--output", "-o", default=None, type=click.Path(), help="Path to write HTML report (e.g. report.html).")
@click.option("--min-score", default=0, type=int, help="Exit with code 1 if readiness score is below this threshold.")
@click.option("--disable", "-d", multiple=True, metavar="RULE_ID", help="Disable a specific rule by ID. Can be used multiple times.")
def scan_cmd(path, config, output, min_score, disable):
    """Scan a directory or file for serverless compatibility issues.

    PATH is the directory or file to scan (defaults to current directory).

    Examples:\n
      serverless-profiler scan ./my-project\n
      serverless-profiler scan . --output report.html\n
      serverless-profiler scan . --config custom-rules.yaml --min-score 80\n
      serverless-profiler scan . --disable cache_api --disable jar_library
    """
    rules = load_rules(config_path=config, disabled_ids=list(disable))

    abs_path = os.path.abspath(path)
    click.echo(f"Scanning: {abs_path}")

    result = scan(abs_path, rules)

    print_report(result, base_path=abs_path)

    if output:
        generate_html(result, output_path=output, scan_path=abs_path)
        click.echo(f"\nReport saved: {output}")

    if result.score < min_score:
        click.echo(
            f"\nReadiness score {result.score} is below the required minimum of {min_score}.",
            err=True,
        )
        sys.exit(1)


@main.command("init-config")
@click.option("--output", "-o", default="serverless-profiler.yaml", type=click.Path(), help="Output path for the config file.")
def init_config(output):
    """Generate a starter rules config file you can customize.

    Edit the generated file to enable/disable rules, change severity,
    add custom patterns, or extend the allowed Spark config list.

    Examples:\n
      serverless-profiler init-config\n
      serverless-profiler init-config --output my-rules.yaml
    """
    if os.path.exists(output):
        click.confirm(f"{output} already exists. Overwrite?", abort=True)
    shutil.copy(_DEFAULT_RULES_PATH, output)
    click.echo(f"Config written to: {output}")
    click.echo("Edit it, then run: serverless-profiler scan . --config " + output)


@main.group()
def rules():
    """Manage and inspect rules."""


@rules.command("list")
@click.option("--config", "-c", default=None, type=click.Path(exists=True), help="Optional custom config to show merged rules.")
def rules_list(config):
    """List all available rules with their severity and status.

    Examples:\n
      serverless-profiler rules list\n
      serverless-profiler rules list --config my-rules.yaml
    """
    all_rules = load_rules(config_path=config)

    click.echo(f"\n{'ID':<25} {'SEVERITY':<10} {'ENABLED':<10} DESCRIPTION")
    click.echo("─" * 90)
    for rule in all_rules:
        status = click.style("yes", fg="green") if rule.enabled else click.style("no", fg="red")
        sev_color = {"BLOCKER": "red", "WARNING": "yellow", "INFO": "cyan"}.get(rule.severity, "white")
        sev = click.style(rule.severity, fg=sev_color)
        click.echo(f"{rule.id:<25} {sev:<18} {status:<18} {rule.description[:60]}")
    click.echo()


# Alias: allow `serverless-profiler scan` to also work as the default
main.add_command(scan_cmd, name="scan")
