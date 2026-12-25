"""Spec 2.1: one file per decision, and reading one entry at a time."""

import pytest
import yaml
from scripts import generate_index

ENTRY = "title: Use Redis\nstatus: accepted\ncontext: Sessions need a shared store.\ndecision: Use Redis for sessions.\n"


def wrapped(entry_id, entry=ENTRY):
    body = "".join(f"    {line}\n" for line in entry.splitlines())
    return f"version: '2.1'\ndecisions:\n  {entry_id}:\n{body}"


@pytest.fixture
def project(comprehensive_aicac_project):
    ai_dir = comprehensive_aicac_project / ".ai"
    (ai_dir / "decisions").mkdir()
    context = ai_dir / "context.yaml"
    data = yaml.safe_load(context.read_text())
    context.write_text("# my comment\n" + yaml.safe_dump({**data, "version": "2.1"}, sort_keys=False))
    return comprehensive_aicac_project


def set_version(project, version):
    context = project / ".ai" / "context.yaml"
    context.write_text(context.read_text().replace("2.1", version))


def add(project, name, text):
    path = project / ".ai" / "decisions" / name
    path.write_text(text)
    return path


def test_a_decision_file_passes(aicac, project):
    add(project, "USE_REDIS.yaml", wrapped("USE_REDIS"))
    assert aicac("check", project)[0] == 0


def test_the_folder_alone_counts_as_decisions(aicac, project):
    (project / ".ai" / "decisions.yaml").unlink()
    add(project, "USE_REDIS.yaml", wrapped("USE_REDIS"))
    assert "Compliance Level: Comprehensive" in aicac("check", project)[1]


@pytest.mark.parametrize(
    ("name", "text", "message"),
    [
        ("USE_REDIS.yaml", wrapped("OTHER"), "with the id USE_REDIS"),
        ("ADR-001.yaml", wrapped("ADR-001"), "also in decisions.yaml"),
        ("ADR-5.yaml", "id: ADR-5\n" + ENTRY, "aicac split --records-only"),
        ("ADR-5.yaml", wrapped("ADR-5", ENTRY.replace("accepted", "maybe")), "ADR-5.yaml: schema"),
        ("ADR-5.yaml", wrapped("ADR-5", ENTRY + "affects_components: [nope]\n"), "nope"),
        ("ADR-5.yaml", "- a list\n", "expected keys at the top level"),
        ("ADR-5.yml", wrapped("ADR-5"), "end in .yaml"),
        ("ADR-5.yaml", "a: [", "invalid YAML"),
    ],
)
def test_problems_fail_on_2_1_but_only_warn_on_2_0(aicac, project, name, text, message):
    add(project, name, text)
    code, out = aicac("check", project)
    assert (code, message in out) == (1, True), out

    set_version(project, "2.0")
    assert aicac("check", project)[0] == 0


def test_a_decision_can_be_superseded_by_one_in_the_folder(aicac, project):
    main = project / ".ai" / "decisions.yaml"
    main.write_text(main.read_text().rstrip("\n") + "\n    superseded_by: USE_REDIS\n")
    assert aicac("check", project)[0] == 1
    add(project, "USE_REDIS.yaml", wrapped("USE_REDIS"))
    assert aicac("check", project)[0] == 0


def test_adding_a_decision_file_does_not_make_the_index_stale(aicac, project):
    add(project, "ADR-5.yaml", wrapped("ADR-5"))
    aicac("index", project)
    index = yaml.safe_load((project / ".ai" / "index.yaml").read_text())
    assert index["routing"]["why_decision"] == ["decisions.yaml", "decisions/"]

    add(project, "ADR-6.yaml", wrapped("ADR-6"))
    assert generate_index.is_stale(project / ".ai") is False


def test_the_folder_does_not_change_a_2_0_project(aicac, project):
    set_version(project, "2.0")
    (project / ".ai" / "decisions.yaml").write_text(
        "version: '2.0'\ndecisions:\n- {id: ADR-1, title: Old form, status: accepted, affects_components: [gone]}\n")
    before = aicac("check", project)
    add(project, "ADR-5.yaml", wrapped("ADR-5"))
    assert aicac("check", project) == before

    (project / ".ai" / "decisions.yaml").unlink()
    assert "✗ .ai/decisions.yaml" in aicac("check", project)[1]


def test_the_folder_does_not_change_a_2_0_index(project):
    set_version(project, "2.0")
    before = generate_index.render(project / ".ai")
    add(project, "ADR-5.yaml", wrapped("ADR-5"))
    assert generate_index.render(project / ".ai") == before


# ------------------------------------------------------------- list and show


def test_list_and_show(aicac, project):
    add(project, "USE_REDIS.yaml", wrapped("USE_REDIS"))
    add(project, "ADR-5.yaml", "id: ADR-5\n" + ENTRY)
    out = aicac("list", "decisions", "--project", project)[1]
    assert [line.split()[0] for line in out.splitlines()] == ["ADR-001", "ADR-5", "USE_REDIS"]
    assert "USE_REDIS  [accepted] Use Redis" in out
    assert "add_feature" in aicac("list", "--project", project)[1]

    code, out = aicac("show", "ADR-001", "ADR-5", "--project", project)
    assert code == 0
    assert "# .ai/decisions.yaml\n  ADR-001:" in out
    assert "USE_REDIS" not in out

    code, out = aicac("show", "ADR-001", "ADR-999", "--project", project)
    assert code == 1
    assert "Not found: ADR-999" in out


# ------------------------------------------------------------- split


TRICKY = """\
# Top comment
version: '2.0'
summary: All of them
decisions:
  ADR-1:  # why
    title: Keep "quotes" and é
    status: accepted
    context: |
      # not a comment

      Two paragraphs.
    decision: &same Do the thing.
  # about ADR-2
  ADR-2:
    title: Uses an alias
    status: accepted
    context: >-
      Folded
      text.
    decision: *same
  # about ADR-3
  ADR-3: {title: On one line, status: accepted, context: Long enough, decision: Fine too}
"""


def test_split_keeps_every_decision_exactly(aicac, project):
    ai_dir = project / ".ai"
    (ai_dir / "decisions.yaml").write_text(TRICKY, encoding="utf-8")
    set_version(project, "2.0")
    bare = add(project, "ADR-5.yaml", "# note\nid: ADR-5\n" + ENTRY + "rationale: |\n  id: not this one\n")
    before = {**yaml.safe_load(TRICKY)["decisions"], "ADR-5": yaml.safe_load(bare.read_text())}
    del before["ADR-5"]["id"]

    assert aicac("split", project, "--dry-run")[0] == 0
    assert (ai_dir / "decisions.yaml").exists()
    code, out = aicac("split", project)
    assert code == 0
    assert "# Top comment\nsummary: All of them" in out

    assert not (ai_dir / "decisions.yaml").exists()
    after = {}
    for path in (ai_dir / "decisions").glob("*.yaml"):
        after.update(yaml.safe_load(path.read_text(encoding="utf-8"))["decisions"])
    assert after == before
    first = (ai_dir / "decisions" / "ADR-1.yaml").read_text(encoding="utf-8")
    assert "# why" in first and "about ADR-2" not in first
    assert "# about ADR-3" in (ai_dir / "decisions" / "ADR-3.yaml").read_text(encoding="utf-8")
    assert "# note" in bare.read_text()
    context = (ai_dir / "context.yaml").read_text()
    assert "version: '2.1'" in context and "# my comment" in context
    assert aicac("check", project)[0] == 0


def test_records_only_leaves_decisions_yaml_alone(aicac, project):
    main = project / ".ai" / "decisions.yaml"
    before = main.read_text()
    add(project, "ADR-5.yaml", "id: ADR-5\n" + ENTRY)
    assert aicac("split", project, "--records-only")[0] == 0
    assert main.read_text() == before
    assert aicac("check", project)[0] == 0


@pytest.mark.parametrize(
    "main",
    [
        "version: '2.0'\ndecisions:\n  ../../evil: {title: Bad}\n",
        "version: '2.0'\ndecisions:\n- id: ADR-1\n",
        "version: '2.0'\nnotes: keep me\ndecisions:\n  ADR-1: {title: Fine}\n",
        "version: '2.0'\ndecisions:\n  ADR-5: {title: Twice}\n",
        "version: '2.0'\ndecisions:\n" + 2 * "  ADR-1: {title: Same id, status: accepted, context: Long enough, decision: Yes}\n",
        "version: '2.0'\ndecisions:\n  " + "A" * 300 + ": {title: Long id, status: accepted, context: Long enough, decision: Yes}\n",
        "version: '2.0'\ndecisions:\n  ADR-1: {title: Would not pass the check}\n",
        "- a list\n",
        "a: [",
    ],
    ids=["unsafe name", "v1 list", "other content", "already there", "same id twice", "id too long", "invalid result",
         "not a mapping", "broken"],
)
def test_split_changes_nothing_when_unsure(aicac, project, main):
    (project / ".ai" / "decisions.yaml").write_text(main)
    add(project, "ADR-5.yaml", "id: ADR-5\n" + ENTRY)
    before = {p: p.read_text() for p in (project / ".ai").rglob("*.yaml")}
    code, out = aicac("split", project)
    assert code == 1
    assert "Nothing was changed" in out
    assert "/tmp" not in out.replace(str(project), "")
    assert {p: p.read_text() for p in (project / ".ai").rglob("*.yaml")} == before


@pytest.mark.parametrize("line", ['"version": "2.0"', "version: '3.0'", "version: >-\n  2.0", "version: '1.1'"])
def test_split_refuses_a_version_line_it_cannot_change(aicac, project, line):
    set_version(project, "2.0")
    context = project / ".ai" / "context.yaml"
    context.write_text(context.read_text().replace("version: '2.0'", line))
    assert line in context.read_text()
    before = context.read_text()
    code, out = aicac("split", project)
    assert code == 1
    assert "Nothing was changed" in out
    assert context.read_text() == before
    assert (project / ".ai" / "decisions.yaml").exists()


def test_split_keeps_windows_line_endings_in_context(aicac, project):
    set_version(project, "2.0")
    context = project / ".ai" / "context.yaml"
    context.write_bytes(context.read_text().replace("\n", "\r\n").encode())
    assert aicac("split", project)[0] == 0
    assert b"version: '2.1'\r\n" in context.read_bytes()


def test_split_never_writes_through_a_link(aicac, project, tmp_path):
    outside = tmp_path / "outside.yaml"
    outside.write_text("id: ADR-5\n" + ENTRY)
    (project / ".ai" / "decisions" / "ADR-5.yaml").symlink_to(outside)
    code, out = aicac("split", project)
    assert code == 1
    assert "link" in out
    assert outside.read_text() == "id: ADR-5\n" + ENTRY


def test_one_broken_file_does_not_hide_the_rest(aicac, project):
    (project / ".ai" / "errors.yaml").write_text("a: [")
    add(project, "ADR-5.yaml", "a: [")
    code, out = aicac("show", "ADR-001", "--project", project)
    assert code == 0
    assert "Skipped" in out
    assert "ADR-001" in aicac("list", "decisions", "--project", project)[1]
    code, out = aicac("index", project)
    assert code == 1
    assert "aicac check" in out


@pytest.mark.parametrize("old", ["errors:\n- {id: E1}\n", "error_patterns:\n- {pattern: E1}\n"])
def test_list_says_when_a_file_is_in_the_old_form(aicac, project, old):
    (project / ".ai" / "errors.yaml").write_text("version: '1.0'\n" + old)
    assert "aicac migrate" in aicac("list", "errors", "--project", project)[1]


def test_a_new_project_starts_on_the_current_spec(aicac, tmp_path):
    assert aicac("init", tmp_path)[0] == 0
    assert "version: '2.1'" in (tmp_path / ".ai" / "context.yaml").read_text(encoding="utf-8")
    assert aicac("list", "--project", tmp_path) == (0, "No entries yet.\n")


def test_check_names_the_folder_when_there_is_no_decisions_file(aicac, project):
    assert aicac("split", project)[0] == 0
    out = aicac("check", project)[1]
    assert "✓ .ai/decisions/\n" in out
    assert "✓ .ai/decisions.yaml" not in out
