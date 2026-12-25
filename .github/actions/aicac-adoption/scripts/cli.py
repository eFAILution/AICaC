"""The `aicac` command. Each subcommand runs one of the scripts in this folder.

    uvx --from git+https://github.com/eFAILution/AICaC@<full commit> aicac check
"""

from __future__ import annotations

import argparse
import json
import sys

import yaml

from . import bootstrap, entries, generate_index, install_shims, migrate_v2
from .update_badge import BadgeUpdater
from .validate import AICaCValidator


def check() -> int:
    """Validate .ai/ and fail if a committed index.yaml is out of date."""
    parser = argparse.ArgumentParser(description=check.__doc__)
    parser.add_argument("project_path", nargs="?", default=".")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args()

    validator = AICaCValidator(args.project_path, strict=args.strict)
    results = validator.validate()
    # The index is built from the other files, so it says nothing until those are valid
    results["index_stale"] = results["valid"] and generate_index.is_stale(validator.ai_dir)

    if args.json:
        print(json.dumps(results, indent=2, default=str))
    else:
        validator.print_report(results)
        if results["index_stale"]:
            print("❌ .ai/index.yaml is out of date. Run: aicac index")
    return 0 if results["valid"] and not results["index_stale"] else 1


def badge() -> int:
    """Check .ai/ and set the matching badge in README.md."""
    parser = argparse.ArgumentParser(description=badge.__doc__)
    parser.add_argument("project_path", nargs="?", default=".")
    args = parser.parse_args()

    results = AICaCValidator(args.project_path).validate()
    if not results["valid"]:
        print("Nothing was changed, because .ai/ has problems. Run: aicac check", file=sys.stderr)
        return 1
    updated, message = BadgeUpdater(args.project_path).update_badge(results["compliance_level"])
    print(message)
    return 0 if updated else 1


COMMANDS = {
    "check": (check, "validate .ai/ and its index"),
    "list": (entries.list_entries, "list every entry: id, status, title"),
    "show": (entries.show, "print single entries by id"),
    "index": (generate_index.main, "rebuild .ai/index.yaml"),
    "init": (bootstrap.main, "create a starter .ai/"),
    "migrate": (migrate_v2.main, "move a v1 .ai/ to v2"),
    "split": (entries.split, "move decisions to one file each (spec 2.1)"),
    "badge": (badge, "set the README badge"),
    "shims": (install_shims.main, "write pointer files for other AI tools"),
}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # Windows can't print the check marks otherwise

    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        asked_for_help = len(sys.argv) == 2 and sys.argv[1] in ("-h", "--help")
        out = sys.stdout if asked_for_help else sys.stderr
        print("usage: aicac <command> [project] [options]\n", file=out)
        for name, (_, summary) in COMMANDS.items():
            print(f"  {name:<8} {summary}", file=out)
        print("\nRun 'aicac <command> --help' for its options.", file=out)
        return 0 if asked_for_help else 2

    command = sys.argv.pop(1)
    sys.argv[0] = f"aicac {command}"
    try:
        return COMMANDS[command][0]() or 0
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        print(f"A file in .ai/ can't be read. Run: aicac check\n{exc}", file=sys.stderr)
        return 1
