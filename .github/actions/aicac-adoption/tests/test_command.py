"""The `aicac` command, as another project would use it."""

import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

ACTION_DIR = Path(__file__).parents[1]
REPO_ROOT = ACTION_DIR.parents[2]
sys.path.insert(0, str(ACTION_DIR))

from scripts import cli, validate  # noqa: E402


@pytest.fixture
def aicac(monkeypatch, capsys):
    def run(*args):
        monkeypatch.setattr(sys, "argv", ["aicac", *map(str, args)])
        code = cli.main()
        captured = capsys.readouterr()
        return code, captured.out + captured.err

    return run


def test_locked_versions_match_the_action():
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
    locked = re.findall(r"^([\w.-]+==[\w.]+)", (ACTION_DIR / "requirements.txt").read_text(), re.M)
    assert sorted(project["project"]["dependencies"]) == sorted(locked)
    assert all("==" in req for req in project["build-system"]["requires"])


def test_unknown_command_lists_the_real_ones(aicac):
    code, out = aicac("nope")
    assert code == 2
    assert all(name in out for name in cli.COMMANDS)
    assert aicac("--help")[0] == 0


def test_starter_fails_until_filled_in(aicac, temp_project_dir):
    assert aicac("init", temp_project_dir)[0] == 0
    code, out = aicac("check", temp_project_dir)
    assert code == 1
    assert "empty template" in out

    context = temp_project_dir / ".ai" / "context.yaml"
    context.write_text(context.read_text().replace("TODO: Add main entrypoint path", "src/main.py"))
    assert aicac("check", temp_project_dir)[0] == 0


@pytest.mark.parametrize("extra", [[], ["--pr-body"]])
def test_init_never_touches_an_existing_context(aicac, aicac_project, extra):
    context = aicac_project / ".ai" / "context.yaml"
    before = context.read_text()
    code, _ = aicac("init", aicac_project, *extra)
    assert code == (0 if extra else 1)
    assert context.read_text() == before


def test_check_fails_on_a_stale_index_and_index_fixes_it(aicac, comprehensive_aicac_project):
    project = comprehensive_aicac_project
    assert aicac("check", project)[0] == 0  # the index is optional
    aicac("index", project)
    context = project / ".ai" / "context.yaml"
    context.write_text(context.read_text() + "summary: A new summary\n")

    code, out = aicac("check", project)
    assert code == 1
    assert "aicac index" in out
    assert json.loads(aicac("check", project, "--json")[1])["index_stale"] is True

    aicac("index", project)
    assert aicac("check", project)[0] == 0


def test_check_ignores_an_index_made_by_someone_else(aicac, comprehensive_aicac_project):
    (comprehensive_aicac_project / ".ai" / "index.yaml").write_text("# By hand\nversion: '2.0'\nsummary: Mine\nkeys: {}\n")
    assert aicac("check", comprehensive_aicac_project)[0] == 0


def test_missing_schemas_fail(aicac, aicac_project, monkeypatch, tmp_path):
    monkeypatch.setattr(validate, "SCHEMA_DIR_V2", tmp_path / "nowhere")
    code, out = aicac("check", aicac_project)
    assert code == 1
    assert "not checked" in out


def test_init_in_the_current_folder_uses_its_name(aicac, temp_project_dir, monkeypatch):
    (temp_project_dir / ".ai").mkdir()
    (temp_project_dir / ".ai" / "README.md").write_text("mine")
    monkeypatch.chdir(temp_project_dir)
    aicac("init")
    assert f"name: {temp_project_dir.name}" in Path(".ai/context.yaml").read_text()
    assert Path(".ai/README.md").read_text() == "mine"


def test_rust_project_name(aicac, temp_project_dir):
    (temp_project_dir / "Cargo.toml").write_text('[package]\nname = "rusty"\n')
    aicac("init", temp_project_dir)
    assert "name: rusty" in (temp_project_dir / ".ai" / "context.yaml").read_text()


def test_broken_yaml_gives_a_report(aicac, comprehensive_aicac_project):
    aicac("index", comprehensive_aicac_project)
    (comprehensive_aicac_project / ".ai" / "context.yaml").write_text("a: [")
    code, out = aicac("check", comprehensive_aicac_project)
    assert code == 1
    assert "invalid YAML" in out


def test_index_accepts_a_key_that_yaml_reads_as_true(aicac, comprehensive_aicac_project):
    context = comprehensive_aicac_project / ".ai" / "context.yaml"
    context.write_text(context.read_text() + "on: push\n")
    assert aicac("index", comprehensive_aicac_project)[0] == 0


def test_a_todo_app_is_not_a_template(aicac, temp_project_dir):
    aicac("init", temp_project_dir)
    context = temp_project_dir / ".ai" / "context.yaml"
    context.write_text(re.sub(r": 'TODO: Add (main|dev|test|build).*", ": todo serve", context.read_text()))
    assert "todo serve" in context.read_text()
    assert aicac("check", temp_project_dir)[0] == 0


def test_badge_works_out_the_level(aicac, comprehensive_aicac_project):
    readme = comprehensive_aicac_project / "README.md"
    readme.write_text("# Caf\u00e9\n", encoding="utf-8")
    assert aicac("badge", comprehensive_aicac_project)[0] == 0
    text = readme.read_text(encoding="utf-8")
    assert "AICaC-Comprehensive" in text and "Caf\u00e9" in text


def test_scripts_always_name_the_encoding():
    for path in (ACTION_DIR / "scripts").glob("*.py"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.search(r"open\(|read_text\(|write_text\(", line) and "'rb'" not in line:
                assert "encoding=" in line, f"{path.name}: {line.strip()}"
