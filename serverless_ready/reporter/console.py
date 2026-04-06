"""Colored console reporter."""

import os
from typing import List
from ..scanner import ScanResult

try:
    from colorama import Fore, Style, init as colorama_init
    colorama_init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False


def _color(text: str, color_code: str) -> str:
    if HAS_COLOR:
        return f"{color_code}{text}{Style.RESET_ALL}"
    return text


def _severity_color(severity: str) -> str:
    if not HAS_COLOR:
        return ""
    return {
        "BLOCKER": Fore.RED,
        "WARNING": Fore.YELLOW,
        "INFO": Fore.CYAN,
    }.get(severity, "")


def _score_label(score: int) -> str:
    if score >= 80:
        label = "Ready for serverless"
        color = Fore.GREEN if HAS_COLOR else ""
    elif score >= 50:
        label = "Needs work before serverless migration"
        color = Fore.YELLOW if HAS_COLOR else ""
    else:
        label = "Not ready for serverless"
        color = Fore.RED if HAS_COLOR else ""

    badge = f"{score}/100"
    if HAS_COLOR:
        return f"{color}{badge}  {label}{Style.RESET_ALL}"
    return f"{badge}  {label}"


def print_report(result: ScanResult, base_path: str = "") -> None:
    """Print issues grouped by file to stdout."""
    issues_by_file = result.issues_by_file()

    if not issues_by_file:
        print(_color("\nNo serverless compatibility issues found!", Fore.GREEN if HAS_COLOR else ""))
    else:
        for fpath, issues in issues_by_file.items():
            # Show relative path if possible
            display_path = os.path.relpath(fpath, base_path) if base_path else fpath
            print(f"\n{_color(display_path, Style.BRIGHT if HAS_COLOR else '')}")

            for issue in issues:
                sev_color = _severity_color(issue.severity)
                tag = _color(f"[{issue.severity}]", sev_color)
                loc = issue.location()
                print(f"  {tag} {loc} | {_color(issue.rule_id, Style.DIM if HAS_COLOR else '')} | {issue.message}")
                if issue.fix_after:
                    print(f"           Fix: {issue.fix_after}")
                if issue.fix_docs:
                    print(f"           Docs: {issue.fix_docs}")

    _print_summary(result)


def _print_summary(result: ScanResult) -> None:
    sep = "─" * 52
    print(f"\n{sep}")
    print(f"  Files scanned : {result.files_scanned}")
    print(f"  Blockers      : {_color(str(len(result.blockers)), Fore.RED if HAS_COLOR else '')}")
    print(f"  Warnings      : {_color(str(len(result.warnings)), Fore.YELLOW if HAS_COLOR else '')}")
    print(f"  Info          : {len(result.infos)}")
    print(f"  Readiness Score: {_score_label(result.score)}")
    print(sep)
