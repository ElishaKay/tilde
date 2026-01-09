"""Tests for tilde storage."""

import tempfile
from pathlib import Path

import pytest
import yaml

from tilde.schema import Identity, TildeProfile, UserProfile
from tilde.storage import YAMLStorage


@pytest.fixture
def temp_profile_path():
    """Create a temporary profile path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir) / "profile.yaml"


def test_yaml_storage_save_and_load(temp_profile_path: Path):
    """Test saving and loading a profile."""
    storage = YAMLStorage(temp_profile_path)

    # Create and save profile
    profile = TildeProfile(
        user_profile=UserProfile(
            identity=Identity(name="Allen", role="SWE", years_experience=12)
        )
    )
    storage.save(profile)

    # Verify file exists
    assert temp_profile_path.exists()

    # Load and verify
    loaded = storage.load()
    assert loaded.user_profile.identity.name == "Allen"
    assert loaded.user_profile.identity.years_experience == 12


def test_yaml_storage_creates_directory(temp_profile_path: Path):
    """Test that save creates parent directories."""
    nested_path = temp_profile_path.parent / "nested" / "dir" / "profile.yaml"
    storage = YAMLStorage(nested_path)

    profile = TildeProfile()
    storage.save(profile)

    assert nested_path.exists()


def test_yaml_storage_load_nonexistent(temp_profile_path: Path):
    """Test loading from nonexistent file returns default profile."""
    storage = YAMLStorage(temp_profile_path)

    profile = storage.load()
    assert profile.schema_version == "1.0.0"
    assert profile.user_profile.identity.name == ""


def test_yaml_storage_exists(temp_profile_path: Path):
    """Test exists() method."""
    storage = YAMLStorage(temp_profile_path)

    assert not storage.exists()

    storage.save(TildeProfile())
    assert storage.exists()


def test_yaml_storage_human_readable(temp_profile_path: Path):
    """Test that saved YAML is human-readable."""
    storage = YAMLStorage(temp_profile_path)

    profile = TildeProfile(
        user_profile=UserProfile(
            identity=Identity(name="Allen")
        )
    )
    storage.save(profile)

    # Read raw file content
    content = temp_profile_path.read_text()

    # Should be readable YAML, not minified
    assert "name: Allen" in content
    assert "schema_version:" in content

    # Should parse as YAML
    data = yaml.safe_load(content)
    assert data["user_profile"]["identity"]["name"] == "Allen"
