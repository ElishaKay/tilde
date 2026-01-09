"""Storage backends for tilde profiles."""

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Protocol

import yaml

from tilde.schema import TildeProfile


def get_default_profile_path() -> Path:
    """Get the default profile path (~/.tilde/profile.yaml)."""
    return Path.home() / ".tilde" / "profile.yaml"


class StorageBackend(Protocol):
    """Protocol for storage backends."""

    def load(self) -> TildeProfile:
        """Load the profile from storage."""
        ...

    def save(self, profile: TildeProfile) -> None:
        """Save the profile to storage."""
        ...

    def exists(self) -> bool:
        """Check if the profile exists."""
        ...


class YAMLStorage:
    """YAML file storage backend for human-readable profiles."""

    def __init__(self, path: Path | None = None):
        self.path = path or get_default_profile_path()

    def load(self) -> TildeProfile:
        """Load profile from YAML file."""
        if not self.exists():
            return TildeProfile()

        with open(self.path) as f:
            data = yaml.safe_load(f)

        if data is None:
            return TildeProfile()

        return TildeProfile.model_validate(data)

    def save(self, profile: TildeProfile) -> None:
        """Save profile to YAML file."""
        # Ensure directory exists
        self.path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to dict, excluding None values for cleaner YAML
        data = profile.model_dump(exclude_none=True)

        with open(self.path, "w") as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    def exists(self) -> bool:
        """Check if the profile file exists."""
        return self.path.exists()


def get_storage(path: Path | None = None) -> YAMLStorage:
    """Get a storage backend instance.
    
    Currently only supports YAML, but designed for future extensibility.
    """
    # Check environment variable for custom path
    env_path = os.environ.get("TILDE_PROFILE")
    if env_path:
        path = Path(env_path)

    return YAMLStorage(path)
