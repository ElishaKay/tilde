"""Pydantic models for tilde profile schema."""

from pydantic import BaseModel


class Identity(BaseModel):
    """User identity information."""

    name: str = ""
    role: str = ""
    years_experience: int | None = None


class TechStack(BaseModel):
    """Technical preferences and environment."""

    languages: list[str] = []
    preferences: list[str] = []
    environment: str | None = None


class BookLearned(BaseModel):
    """A book that shaped the user's thinking."""

    title: str
    insights: list[str] = []


class PaperWritten(BaseModel):
    """A paper the user has published."""

    title: str
    venue: str | None = None
    topics: list[str] = []


class ProjectCreated(BaseModel):
    """A project the user has built."""

    name: str
    description: str | None = None
    technologies: list[str] = []


class DomainKnowledge(BaseModel):
    """Domain expertise and background."""

    domains: dict[str, str] = {}
    books_learned: list[BookLearned] = []
    papers_written: list[PaperWritten] = []
    projects_created: list[ProjectCreated] = []
    hobbies: list[str] = []


class UserProfile(BaseModel):
    """Complete user profile."""

    identity: Identity = Identity()
    tech_stack: TechStack = TechStack()
    domain_knowledge: DomainKnowledge = DomainKnowledge()


class TeamContext(BaseModel):
    """Team-level coding standards and patterns."""

    organization: str = ""
    coding_standards: str | None = None
    architecture_patterns: str | None = None
    do_not_use: list[str] = []


class TildeProfile(BaseModel):
    """Root profile schema with versioning."""

    schema_version: str = "1.0.0"
    user_profile: UserProfile = UserProfile()
    team_context: TeamContext | None = None
