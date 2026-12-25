"""The measurement script loads the right files for each format."""

from pathlib import Path

import pytest

from token_measurement import DocumentationLoader

SAMPLE_PROJECT = Path(__file__).parents[2] / "examples" / "sample-project"


@pytest.fixture
def loader():
    return DocumentationLoader(SAMPLE_PROJECT)


def test_full_load_includes_every_ai_file(loader):
    _, files = loader.load_aicac_full()

    for path in (SAMPLE_PROJECT / ".ai").glob("*.yaml"):
        assert f".ai/{path.name}" in files


@pytest.mark.parametrize(
    ("question_type", "expected"),
    [
        ("IR", ["context"]),
        ("AU", ["architecture", "decisions"]),
        ("CW", ["workflows", "errors"]),
    ],
)
def test_selective_load_reads_only_the_routed_files(loader, question_type, expected):
    content, files = loader.load_aicac_selective(question_type)

    assert files == ["AGENTS.md", *(f".ai/{name}.yaml" for name in expected)]
    for name in expected:
        assert (SAMPLE_PROJECT / ".ai" / f"{name}.yaml").read_text() in content
