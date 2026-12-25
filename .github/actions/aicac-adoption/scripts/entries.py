"""Read single entries from .ai/, and split decisions into one file each (spec 2.1).

Entries are copied as text, so comments and formatting survive.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

from . import generate_index
from .validate import AICaCValidator

# file -> the key that holds its entries
STORES = {
    "decisions.yaml": "decisions",
    "errors.yaml": "errors",
    "workflows.yaml": "workflows",
    "architecture.yaml": "components",
}
ID = re.compile(r"(ADR[-_][0-9]+|[A-Z][A-Z0-9_-]+)")  # same as decisions.schema.json, and safe as a file name


class _StrictLoader(yaml.SafeLoader):
    """PyYAML keeps the last of two equal keys and says nothing. That would lose a decision."""

    def construct_mapping(self, node, deep=False):
        keys = [key.value for key, _ in node.value if isinstance(key, yaml.ScalarNode)]
        twice = sorted({key for key in keys if keys.count(key) > 1})
        if twice:
            raise yaml.constructor.ConstructorError(None, None, f"{', '.join(twice)} is in there twice", node.start_mark)
        return super().construct_mapping(node, deep)


def _load(path: Path) -> dict:
    loader = _StrictLoader(path.read_text(encoding="utf-8"))
    try:
        node = loader.get_single_node()
        data = loader.construct_document(node) if node else {}
    finally:
        loader.dispose()
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected keys at the top level")
    return data


def _sections(path: Path, store: str) -> dict[str, str]:
    """Return {entry id: its lines, unchanged} for a file keyed by id."""
    text = path.read_text(encoding="utf-8")
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    pairs = root.value if isinstance(root, yaml.MappingNode) else []
    top, entries = next(((key, value) for key, value in pairs if key.value == store), (None, None))
    if not isinstance(entries, yaml.MappingNode) or entries.flow_style:
        return {}
    lines = text.splitlines(keepends=True)
    after = [key.start_mark.line for key, _ in pairs if key.start_mark.line > entries.start_mark.line]

    starts, floor = [], top.start_mark.line + 1
    for key, _ in entries.value:
        start = key.start_mark.line
        # a comment right above an entry, at the same indent, belongs to that entry
        while start > floor and re.match(rf" {{{key.start_mark.column}}}#", lines[start - 1]):
            start -= 1
        starts.append(start)
        floor = key.start_mark.line + 1
    ends = [*starts[1:], min(after, default=len(lines))]
    return {
        str(key.value): "".join(lines[start:end]).rstrip("\n") + "\n"
        for (key, _), start, end in zip(entries.value, starts, ends)
    }


def _files(ai_dir: Path) -> list[tuple[Path, str]]:
    main = [(ai_dir / name, store) for name, store in STORES.items() if (ai_dir / name).exists()]
    return main + [(path, "decisions") for path in sorted((ai_dir / "decisions").glob("*.yaml"))]


def _is_bare(data: dict) -> bool:
    """True for a file that holds one entry without the version and decisions lines around it."""
    return "id" in data and "decisions" not in data


def _readable(ai_dir: Path):
    """Yield (path, store, data) and skip files that can't be read, so one bad file doesn't hide the rest."""
    for path, store in _files(ai_dir):
        try:
            data = _load(path)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"Skipped {path}, because it can't be read: {' '.join(str(exc).split())}", file=sys.stderr)
            continue
        if isinstance(data.get(store), list) or (store not in data and "error_patterns" in data):
            print(f"Skipped {path}, because it uses the old list form. Run: aicac migrate", file=sys.stderr)
            continue
        yield path, store, data


def list_entries() -> int:
    """List every entry as one line: id, status, title."""
    parser = argparse.ArgumentParser(description=list_entries.__doc__)
    parser.add_argument("kind", nargs="?", choices=sorted(STORES.values()), help="default: all")
    parser.add_argument("--project", default=".")
    args = parser.parse_args()

    empty = True
    for _, store, data in _readable(Path(args.project) / ".ai"):
        if args.kind and store != args.kind:
            continue
        entries = {data["id"]: data} if _is_bare(data) else data.get(store) or {}
        for entry_id, entry in entries.items():
            entry = entry if isinstance(entry, dict) else {}
            title = next((entry[k] for k in ("title", "symptom", "description", "purpose") if entry.get(k)), "")
            title = " ".join(str(title).split())
            status = f"[{entry['status']}] " if entry.get("status") else ""
            print(f"{entry_id}  {status}{title[:100]}")
            empty = False
    if empty:
        print("No entries yet.", file=sys.stderr)
    return 0


def show() -> int:
    """Print single entries, so nobody has to read a whole file."""
    parser = argparse.ArgumentParser(description=show.__doc__)
    parser.add_argument("ids", nargs="+", metavar="id")
    parser.add_argument("--project", default=".")
    args = parser.parse_args()

    ai_dir = Path(args.project) / ".ai"
    missing = set(args.ids)
    for path, store, data in _readable(ai_dir):
        bare = {str(data["id"]): path.read_text(encoding="utf-8")} if _is_bare(data) else None
        sections = bare or _sections(path, store)
        for entry_id in args.ids:
            if entry_id in sections:
                print(f"# {path.relative_to(ai_dir.parent)}\n{sections[entry_id]}")
                missing.discard(entry_id)
    if missing:
        print(f"Not found: {', '.join(sorted(missing))}. See them all with: aicac list", file=sys.stderr)
    return 1 if missing else 0


# ------------------------------------------------------------------- split


def _record(entry_id: str, entry: dict, section: str) -> str:
    """One decision as a file of its own. Falls back to a plain dump if the copied text reads differently."""
    text = f"version: '2.1'\ndecisions:\n{section}"
    try:
        if yaml.safe_load(text) == {"version": "2.1", "decisions": {entry_id: entry}}:
            return text
    except yaml.YAMLError:
        pass
    body = {"version": "2.1", "decisions": {entry_id: entry}}
    return yaml.safe_dump(body, sort_keys=False, allow_unicode=True, width=110)


def _all_decisions(ai_dir: Path) -> dict:
    """Every decision in both places. An id that is in both is an error."""
    found: dict = {}
    for path, store in _files(ai_dir):
        if store != "decisions":
            continue
        data = _load(path)
        entries = data.get("decisions") or {}
        if _is_bare(data):
            entries = {data["id"]: {k: v for k, v in data.items() if k != "id"}}
        if not isinstance(entries, dict):
            raise ValueError(f"{path}: decisions must be keyed by id first. Run: aicac migrate")
        for entry_id, entry in entries.items():
            if entry_id in found:
                raise ValueError(f"{path}: {entry_id} is also somewhere else. Remove one of them")
            found[entry_id] = entry
    return found


def _split(ai_dir: Path, records_only: bool) -> str:
    """Do the whole move in ai_dir. Returns the text that has no place in the new files."""
    main, context = ai_dir / "decisions.yaml", ai_dir / "context.yaml"

    raw = context.read_bytes().decode("utf-8")
    if not re.match(r"2\.0*[1-9]", str(_load(context).get("version"))):
        bumped = re.sub(r"^version:[^\r\n#]*", "version: '2.1'", raw, count=1, flags=re.M)
        before, after = yaml.safe_load(raw), yaml.safe_load(bumped)
        if not str(before.get("version")).startswith("2.0") or after != {**before, "version": "2.1"}:
            raise ValueError(f"{context}: can't change this version line. Set it to version: '2.1' yourself, then try again")
        context.write_bytes(bumped.encode("utf-8"))

    writes: dict[Path, str] = {}
    for path in sorted((ai_dir / "decisions").glob("*.yaml")):
        data = _load(path)
        if not _is_bare(data):
            continue
        entry_id = str(data.pop("id"))
        text = path.read_text(encoding="utf-8")
        body = [line for line in text.splitlines() if not re.match(r"id:|---\s*$", line)]
        section = f"  {entry_id}:\n" + "".join(f"    {line}".rstrip() + "\n" for line in body)
        writes[path] = _record(entry_id, data, section)

    left_over = ""
    if main.exists() and not records_only:
        data = _load(main)
        extra = sorted(set(data) - {"version", "schema", "summary", "decisions"})
        if extra:
            raise ValueError(f"{main}: also holds {', '.join(extra)}, which would be lost. Move that somewhere else first")
        sections = _sections(main, "decisions")
        for entry_id, entry in (data.get("decisions") or {}).items():
            if not ID.fullmatch(str(entry_id)):
                raise ValueError(f"{main}: {entry_id} can't be a file name. Rename it to something like USE_REDIS")
            writes[ai_dir / "decisions" / f"{entry_id}.yaml"] = _record(entry_id, entry, sections.get(entry_id, ""))
        header = re.split(r"^decisions:", main.read_text(encoding="utf-8"), maxsplit=1, flags=re.M)[0]
        left_over = "\n".join(line for line in header.splitlines() if line and not re.match(r"version:|schema:|---", line))

    (ai_dir / "decisions").mkdir(exist_ok=True)
    for path, content in writes.items():
        path.write_text(content, encoding="utf-8")
    if not records_only:
        main.unlink(missing_ok=True)
    if generate_index.is_ours(ai_dir):
        (ai_dir / "index.yaml").write_text(generate_index.render(ai_dir), encoding="utf-8")
    return left_over


def split() -> int:
    """Move the project to spec 2.1: one decision per file in .ai/decisions/."""
    parser = argparse.ArgumentParser(description=split.__doc__)
    parser.add_argument("project_path", nargs="?", default=".")
    parser.add_argument("--records-only", action="store_true",
                        help="only fix files already in .ai/decisions/ and leave decisions.yaml alone")
    parser.add_argument("--dry-run", action="store_true", help="try it on a copy and change nothing")
    args = parser.parse_args()

    ai_dir = Path(args.project_path) / ".ai"
    try:
        links = [str(p) for p in [ai_dir / "decisions", *ai_dir.rglob("*")] if p.is_symlink()]
        if links:
            raise ValueError(f"{', '.join(links)}: is a link to somewhere else. Replace it with the real file first")

        # Do it all on a copy. Go on only if every decision is unchanged and the result passes.
        before = _all_decisions(ai_dir)
        with tempfile.TemporaryDirectory() as folder:
            trial = Path(folder) / ".ai"
            shutil.copytree(ai_dir, trial)
            try:
                left_over = _split(trial, args.records_only)
            except (OSError, ValueError) as exc:
                raise ValueError(str(exc).replace(str(trial), str(ai_dir))) from exc
            if _all_decisions(trial) != before:
                raise ValueError("a decision would change")
            results = AICaCValidator(folder).validate()
            if not results["valid"]:
                raise ValueError("the result would not pass:\n  " + "\n  ".join(results["errors"] or [results["error"]]))
            count = len(list((trial / "decisions").glob("*.yaml")))
        if not args.dry_run:
            _split(ai_dir, args.records_only)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Nothing was changed. {exc}", file=sys.stderr)
        return 1

    print(f"{'Would have' if args.dry_run else 'Now has'} {count} decision file(s) in {ai_dir / 'decisions'}, on spec 2.1.")
    if left_over:
        print(f"decisions.yaml also had this at the top. It has no place in the new files, so keep it if you need it:\n{left_over}")
    return 0
