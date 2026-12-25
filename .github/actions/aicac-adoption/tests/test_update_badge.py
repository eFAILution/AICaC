"""
Tests for update_badge.py - README badge updating
"""

import pytest
import sys
import time
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))

from update_badge import BadgeUpdater


class TestBadgeUpdater:
    """Tests for BadgeUpdater class."""

    def test_initialization(self, temp_project_dir):
        """Test badge updater initialization."""
        updater = BadgeUpdater(str(temp_project_dir))
        assert updater.project_path == temp_project_dir
        assert updater.readme_path == temp_project_dir / 'README.md'

    def test_get_badge_for_level(self):
        """Test badge generation for each level."""
        updater = BadgeUpdater('.')

        badge = updater.get_badge_for_level('Comprehensive')
        assert 'Comprehensive' in badge
        assert 'success' in badge

        badge = updater.get_badge_for_level('Standard')
        assert 'Standard' in badge
        assert 'brightgreen' in badge

        badge = updater.get_badge_for_level('Minimal')
        assert 'Minimal' in badge
        assert 'green' in badge

        badge = updater.get_badge_for_level('None')
        assert 'Not%20Adopted' in badge

    def test_has_badge_true(self, aicac_project):
        """Test badge detection when badge exists."""
        updater = BadgeUpdater(str(aicac_project))
        readme_content = (aicac_project / 'README.md').read_text()
        assert updater.has_badge(readme_content) is True

    def test_has_badge_false(self, readme_without_badge):
        """Test badge detection when badge doesn't exist."""
        updater = BadgeUpdater(str(readme_without_badge))
        readme_content = (readme_without_badge / 'README.md').read_text()
        assert updater.has_badge(readme_content) is False

    def test_update_badge_replace_existing(self, readme_with_outdated_badge):
        """Test updating existing badge."""
        updater = BadgeUpdater(str(readme_with_outdated_badge))
        success, message = updater.update_badge('Comprehensive')

        assert success is True
        assert 'Updated' in message

        # Verify badge was updated
        readme_content = (readme_with_outdated_badge / 'README.md').read_text()
        assert 'Comprehensive' in readme_content
        assert 'success' in readme_content
        # Old badge should be gone
        assert readme_content.count('[![AICaC]') == 1

    def test_update_badge_add_new(self, readme_without_badge):
        """Test adding new badge when none exists."""
        updater = BadgeUpdater(str(readme_without_badge))
        success, message = updater.update_badge('Standard')

        assert success is True
        assert 'Added' in message

        # Verify badge was added
        readme_content = (readme_without_badge / 'README.md').read_text()
        assert '[![AICaC]' in readme_content
        assert 'Standard' in readme_content
        assert 'brightgreen' in readme_content

    def test_update_badge_no_readme(self, temp_project_dir):
        """Test handling when README doesn't exist."""
        updater = BadgeUpdater(str(temp_project_dir))
        success, message = updater.update_badge('Minimal')

        assert success is False
        assert 'README.md not found' in message

    def test_update_badge_preserves_content(self, readme_without_badge):
        """Test that updating badge preserves other content."""
        original_content = (readme_without_badge / 'README.md').read_text()

        updater = BadgeUpdater(str(readme_without_badge))
        updater.update_badge('Minimal')

        new_content = (readme_without_badge / 'README.md').read_text()

        # Original content should still be present
        assert '## Description' in new_content
        assert 'test project' in new_content
        assert '## Installation' in new_content
        # New badge added
        assert '[![AICaC]' in new_content

    def test_update_badge_preserves_other_badges(self, readme_without_badge):
        """Test that other badges are preserved."""
        updater = BadgeUpdater(str(readme_without_badge))
        updater.update_badge('Standard')

        readme_content = (readme_without_badge / 'README.md').read_text()

        # Original badges should still exist
        assert '[![Build]' in readme_content
        assert '[![License]' in readme_content
        # New badge added
        assert '[![AICaC]' in readme_content

    def test_check_badge_accuracy_accurate(self, aicac_project):
        """Test badge accuracy check when badge is correct."""
        updater = BadgeUpdater(str(aicac_project))
        is_accurate, current = updater.check_badge_accuracy('Minimal')

        assert is_accurate is True
        assert current is not None
        assert 'Minimal' in current

    def test_check_badge_accuracy_inaccurate(self, readme_with_outdated_badge):
        """Test badge accuracy check when badge is outdated."""
        updater = BadgeUpdater(str(readme_with_outdated_badge))
        is_accurate, current = updater.check_badge_accuracy('Comprehensive')

        assert is_accurate is False
        assert current is not None
        assert 'Minimal' in current  # Old badge

    def test_check_badge_accuracy_no_badge(self, readme_without_badge):
        """Test badge accuracy check when no badge exists."""
        updater = BadgeUpdater(str(readme_without_badge))
        is_accurate, current = updater.check_badge_accuracy('Standard')

        assert is_accurate is False
        assert current is None

    def test_check_badge_accuracy_no_readme(self, temp_project_dir):
        """Test badge accuracy check when README doesn't exist."""
        updater = BadgeUpdater(str(temp_project_dir))
        is_accurate, current = updater.check_badge_accuracy('Standard')

        assert is_accurate is False
        assert current is None

    def test_badge_placement_after_heading(self, temp_project_dir):
        """Test badge is placed after first heading."""
        readme = """# My Project

Some description.
"""
        readme_path = temp_project_dir / 'README.md'
        readme_path.write_text(readme)

        updater = BadgeUpdater(str(temp_project_dir))
        updater.update_badge('Standard')

        content = readme_path.read_text()
        lines = content.split('\n')

        # Badge should be after heading
        heading_index = next(i for i, line in enumerate(lines) if line.startswith('#'))
        badge_index = next(i for i, line in enumerate(lines) if '[![AICaC]' in line)

        assert badge_index > heading_index

    def test_badge_placement_with_existing_badges(self, readme_without_badge):
        """Test badge is added to existing badge section."""
        updater = BadgeUpdater(str(readme_without_badge))
        updater.update_badge('Minimal')

        content = (readme_without_badge / 'README.md').read_text()
        lines = content.split('\n')

        # Find all badge lines
        badge_lines = [i for i, line in enumerate(lines) if '[![' in line]

        # Should have 3 badges now (Build, License, AICaC)
        assert len(badge_lines) >= 3

        # AICaC badge should be near other badges
        aicac_index = next(i for i, line in enumerate(lines) if '[![AICaC]' in line)
        assert any(abs(aicac_index - idx) <= 2 for idx in badge_lines[:-1])

    def test_update_badge_idempotency(self, readme_without_badge):
        """Test that updating badge multiple times with same level is safe."""
        updater = BadgeUpdater(str(readme_without_badge))

        # Update first time
        success1, msg1 = updater.update_badge('Standard')
        assert success1 is True
        assert 'Added' in msg1

        content1 = (readme_without_badge / 'README.md').read_text()

        # Update second time with same level
        success2, msg2 = updater.update_badge('Standard')
        assert success2 is True
        assert 'Updated' in msg2

        content2 = (readme_without_badge / 'README.md').read_text()

        # Should still have exactly one AICaC badge
        assert content2.count('[![AICaC]') == 1
        assert 'Standard' in content2

    def test_update_badge_different_levels(self, readme_without_badge):
        """Test updating badge through different compliance levels."""
        updater = BadgeUpdater(str(readme_without_badge))
        readme_path = readme_without_badge / 'README.md'

        # Start with Minimal
        updater.update_badge('Minimal')
        content = readme_path.read_text()
        assert 'Minimal' in content
        assert 'green' in content

        # Upgrade to Standard
        updater.update_badge('Standard')
        content = readme_path.read_text()
        assert 'Standard' in content
        assert 'brightgreen' in content
        assert 'Minimal' not in content

        # Upgrade to Comprehensive
        updater.update_badge('Comprehensive')
        content = readme_path.read_text()
        assert 'Comprehensive' in content
        assert 'success' in content
        assert 'Standard' not in content


HTML_README = """<h1 align="center">My Project</h1>

<p align="center">
  <a href="https://example.com/ci"><img src="https://img.shields.io/badge/build-passing-green.svg" alt="CI"></a>
  <a href="https://github.com/eFAILution/AICaC">{badge}</a>
</p>

## See it in action

Some text.
"""
URL = "https://img.shields.io/badge/AICaC-"


class TestHtmlBadge:
    """A README can show the badge as an <img>, for example in a centered block."""

    @pytest.mark.parametrize("before, after", [
        (f'<img src="{URL}Minimal-green.svg" alt="AICaC">',
         f'<img src="{URL}Comprehensive-success.svg" alt="AICaC">'),
        (f"<img alt='AI context' height='20' src='{URL}Not%20Adopted-red.svg?style=flat-square' />",
         f"<img alt='AI context' height='20' src='{URL}Comprehensive-success.svg?style=flat-square' />"),
        (f'<IMG\n  alt="AICaC-Minimal-green.svg"\n  SRC="{URL}Minimal-green.svg">',
         f'<IMG\n  alt="AICaC-Minimal-green.svg"\n  SRC="{URL}Comprehensive-success.svg">'),
        (f'<img src="{URL}Not Adopted-red.svg" alt="AICaC">',
         f'<img src="{URL}Comprehensive-success.svg" alt="AICaC">'),
        (f'<img alt="a -> b" src="{URL}Minimal-green.svg">',
         f'<img alt="a -> b" src="{URL}Comprehensive-success.svg">'),
    ], ids=["usual", "other attributes", "several lines", "space in the name", "arrow in the text"])
    def test_updates_the_image_and_adds_nothing(self, temp_project_dir, before, after):
        readme = temp_project_dir / 'README.md'
        readme.write_text(HTML_README.format(badge=before))
        updater = BadgeUpdater(str(temp_project_dir))
        assert updater.check_badge_accuracy('Comprehensive') == (False, before)

        success, message = updater.update_badge('Comprehensive')

        assert success is True
        assert 'Updated' in message
        assert readme.read_text() == HTML_README.format(badge=after)
        assert updater.check_badge_accuracy('Comprehensive') == (True, after)

    def test_a_right_badge_is_left_alone(self, temp_project_dir):
        readme = temp_project_dir / 'README.md'
        text = HTML_README.format(badge=f'<img src="{URL}Comprehensive-success.svg" alt="AICaC">')
        readme.write_text(text)
        BadgeUpdater(str(temp_project_dir)).update_badge('Comprehensive')
        assert readme.read_text() == text

    @pytest.mark.parametrize("other", [
        '<img src="https://img.shields.io/badge/build-passing-green.svg" alt="AICaC">',
        f'<img data-src="{URL}Minimal-green.svg" src="logo.png">',
        f'<a href="{URL}Minimal-green.svg">AICaC</a>',
    ], ids=["another badge", "another attribute", "a link"])
    def test_other_html_is_not_the_badge(self, other):
        assert BadgeUpdater('.').has_badge(other) is False

    def test_only_the_first_image_is_the_badge(self):
        table = f'<img src="{URL}Minimal-green.svg"> <img src="{URL}Standard-brightgreen.svg">'
        text = f'<img src="{URL}Minimal-green.svg">\n{table}'
        assert BadgeUpdater('.').set_badges(text, 'Comprehensive') == f'<img src="{URL}Comprehensive-success.svg">\n{table}'

    @pytest.mark.parametrize("piece", ["<img ", "<img\n", '<img a="', f'<img src="{URL}', '<img src="x.png" '])
    def test_a_long_broken_readme_stays_fast(self, piece):
        start = time.perf_counter()
        assert BadgeUpdater('.').has_badge(piece * (300_000 // len(piece))) is False
        assert time.perf_counter() - start < 2  # a pattern that can run to the end of the file takes over a minute
