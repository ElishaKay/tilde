"""Tests for tilde schema."""

from tilde.schema import (
    BookLearned,
    DomainKnowledge,
    Identity,
    PaperWritten,
    ProjectCreated,
    TeamContext,
    TechStack,
    TildeProfile,
    UserProfile,
)


def test_identity_defaults():
    """Test Identity has sensible defaults."""
    identity = Identity()
    assert identity.name == ""
    assert identity.role == ""
    assert identity.years_experience is None


def test_identity_with_values():
    """Test Identity with provided values."""
    identity = Identity(name="Allen", role="Senior SWE", years_experience=12)
    assert identity.name == "Allen"
    assert identity.role == "Senior SWE"
    assert identity.years_experience == 12


def test_tech_stack_defaults():
    """Test TechStack has sensible defaults."""
    tech = TechStack()
    assert tech.languages == []
    assert tech.preferences == []
    assert tech.environment is None


def test_book_learned():
    """Test BookLearned model."""
    book = BookLearned(
        title="Designing Data-Intensive Applications",
        insights=["Prefer append-only logs", "Understand CAP theorem"],
    )
    assert book.title == "Designing Data-Intensive Applications"
    assert len(book.insights) == 2


def test_paper_written():
    """Test PaperWritten model."""
    paper = PaperWritten(
        title="Authenticated Online Data Integration Services",
        venue="SIGMOD 2015",
        topics=["data integration", "authentication"],
    )
    assert paper.title == "Authenticated Online Data Integration Services"
    assert paper.venue == "SIGMOD 2015"


def test_project_created():
    """Test ProjectCreated model."""
    project = ProjectCreated(
        name="tilde",
        description="Local-first MCP profile server",
        technologies=["Python", "MCP"],
    )
    assert project.name == "tilde"


def test_domain_knowledge():
    """Test DomainKnowledge with all fields."""
    dk = DomainKnowledge(
        domains={"finance": "Technical indicators"},
        books_learned=[BookLearned(title="DDIA")],
        papers_written=[PaperWritten(title="Test Paper")],
        projects_created=[ProjectCreated(name="test")],
        hobbies=["Photography"],
    )
    assert len(dk.books_learned) == 1
    assert len(dk.hobbies) == 1


def test_full_profile():
    """Test complete TildeProfile."""
    profile = TildeProfile(
        schema_version="1.0.0",
        user_profile=UserProfile(
            identity=Identity(name="Allen", role="SWE"),
            tech_stack=TechStack(languages=["Python"]),
        ),
        team_context=TeamContext(organization="MyStartup"),
    )
    assert profile.schema_version == "1.0.0"
    assert profile.user_profile.identity.name == "Allen"
    assert profile.team_context is not None
    assert profile.team_context.organization == "MyStartup"


def test_profile_json_serialization():
    """Test profile can be serialized to JSON."""
    profile = TildeProfile(
        user_profile=UserProfile(
            identity=Identity(name="Test"),
        )
    )
    json_str = profile.model_dump_json()
    assert "Test" in json_str


def test_profile_from_dict():
    """Test profile can be created from dict (YAML loading)."""
    data = {
        "schema_version": "1.0.0",
        "user_profile": {
            "identity": {"name": "Allen", "role": "SWE"},
            "tech_stack": {"languages": ["Python", "TypeScript"]},
            "domain_knowledge": {
                "books_learned": [{"title": "DDIA", "insights": ["Log-based"]}]
            },
        },
    }
    profile = TildeProfile.model_validate(data)
    assert profile.user_profile.identity.name == "Allen"
    assert len(profile.user_profile.domain_knowledge.books_learned) == 1
