"""Anthropic SKILL.md extraction for tilde.

Extracts metadata from Anthropic Claude Skills (SKILL.md format) and converts
them into tilde profile skill entries.

SKILL.md format:
---
name: skill-name
description: What the skill does
---
Markdown body with instructions...

TODO (Phase 6 enhancements):
- Script bundling and execution support
- Reference resolution (inlining linked markdown files)
"""

import re
from pathlib import Path
from typing import Any

import yaml

from tilde.ingest.loader import Document
from tilde.updates import PendingUpdate


def parse_yaml_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter from markdown content.
    
    Args:
        content: The full markdown content
        
    Returns:
        Tuple of (frontmatter dict, body content)
    """
    # Match YAML frontmatter delimited by ---
    pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
    match = re.match(pattern, content, re.DOTALL)
    
    if not match:
        return {}, content
    
    frontmatter_str = match.group(1)
    body = match.group(2)
    
    try:
        frontmatter = yaml.safe_load(frontmatter_str) or {}
    except yaml.YAMLError:
        return {}, content
    
    return frontmatter, body


def validate_skill_name(name: str) -> bool:
    """Validate skill name against Anthropic conventions.
    
    Rules:
    - Lowercase only
    - Numbers and hyphens allowed
    - Max 64 characters
    - No reserved words (anthropic, claude)
    """
    if not name:
        return False
    if len(name) > 64:
        return False
    if not re.match(r'^[a-z0-9-]+$', name):
        return False
    if any(word in name.lower() for word in ['anthropic', 'claude']):
        return False
    return True


def extract_skill_metadata(content: str, source_path: str) -> dict[str, Any] | None:
    """Extract skill metadata from SKILL.md content.
    
    Args:
        content: The SKILL.md file content
        source_path: Path to the source file (for context)
        
    Returns:
        Dictionary with skill metadata, or None if not a valid skill
    """
    frontmatter, body = parse_yaml_frontmatter(content)
    
    # Require name and description
    name = frontmatter.get('name')
    description = frontmatter.get('description')
    
    if not name or not description:
        return None
    
    # Build skill metadata
    skill_data = {
        'name': name,
        'description': description,
        'source_type': 'anthropic-skill',
        'source_path': source_path,
    }
    
    # Optional fields
    if 'tags' in frontmatter:
        skill_data['tags'] = frontmatter['tags']
    
    if 'requires' in frontmatter:
        skill_data['requires'] = frontmatter['requires']
    
    # Extract summary from first paragraph of body if short enough
    if body.strip():
        first_para = body.strip().split('\n\n')[0]
        if len(first_para) < 200:
            skill_data['summary'] = first_para
    
    return skill_data


def extract_from_skill(
    document: Document,
    visibility: str = "public",
) -> list[PendingUpdate]:
    """Extract profile updates from an Anthropic SKILL.md file.
    
    Args:
        document: The loaded skill document
        visibility: Visibility setting for the skill (public/private/team)
        
    Returns:
        List of PendingUpdate objects ready to be added to the approval queue
    """
    updates: list[PendingUpdate] = []
    
    skill_data = extract_skill_metadata(document.content, document.source)
    
    if not skill_data:
        return updates
    
    # Validate skill name
    name = skill_data['name']
    if not validate_skill_name(name):
        # Still allow but warn via lower confidence
        confidence = 0.5
    else:
        confidence = 0.9
    
    # Build the skill entry for the profile
    skill_entry = {
        'name': skill_data['name'],
        'description': skill_data.get('description'),
        'visibility': visibility,
        'tags': skill_data.get('tags', []),
        'source_type': 'anthropic-skill',
    }
    
    # Add the skill to the profile
    update = PendingUpdate(
        field_path="user_profile.skills",
        action="append",
        proposed_value=skill_entry,
        reason=f"Imported from Anthropic skill: {document.source}",
        source_agent="tilde-ingest",
        confidence=confidence,
    )
    updates.append(update)
    
    return updates


def find_skill_files(directory: str | Path) -> list[Path]:
    """Find all SKILL.md files in a directory tree.
    
    Args:
        directory: Root directory to search
        
    Returns:
        List of paths to SKILL.md files
    """
    directory = Path(directory)
    skill_files = []
    
    # Look for SKILL.md files (case-insensitive)
    for pattern in ['SKILL.md', 'skill.md', 'Skill.md']:
        skill_files.extend(directory.rglob(pattern))
    
    return sorted(set(skill_files))
