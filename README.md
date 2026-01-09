# 🏠 tilde

> *Your AI agents' home directory*

**tilde** is a local-first, privacy-centric [Model Context Protocol](https://modelcontextprotocol.io/) (MCP) server that acts as the universal memory and profile layer for AI Agents.

Configure once. Use everywhere. Keep your data local.

---

## The Problem

Every time you switch AI tools, you face the same issues:

- **🔄 Repetition**: "I'm a Senior SWE", "I prefer Python", "Don't use ORMs"
- **🧩 Fragmentation**: Preferences learned in Cursor aren't available in Claude
- **🔒 Privacy Risk**: Hesitant to upload personal context to cloud providers

## The Solution

**tilde** acts as a "digital passport" that your AI agents can read:

```
┌─────────────────────────────────────────────────────────────┐
│  Claude Desktop  │   Cursor   │  Windsurf  │  Your Agent   │
└────────┬─────────┴─────┬──────┴─────┬──────┴───────┬───────┘
         │               │            │              │
         └───────────────┴─────┬──────┴──────────────┘
                               │
                    ┌──────────▼──────────┐
                    │   tilde MCP Server  │
                    │   (runs locally)    │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │   ~/.tilde/profile  │
                    │   (your data)       │
                    └─────────────────────┘
```

---

## Features

- **🏠 Local-First**: All data stays on your machine
- **📋 Structured Profiles**: Identity, tech stack, knowledge, skills
- **🔌 MCP Standard**: Works with any MCP-compliant agent
- **✏️ Human-in-the-Loop**: Agents can *propose* updates, you *approve* them
- **🔧 Extensible Schema**: Add custom fields without modifying code
- **🔒 Skills Privacy**: Control which skills are visible to agents (public/private/team)
- **🤖 Agent-Callable Skills**: Define skills that AI agents can invoke on your behalf
- **📄 Resume Import**: Bootstrap your profile from existing resume/CV
- **📚 Knowledge Sources**: Books, docs, courses, articles - unified learning model
- **👥 Team Sync**: Share coding standards across your team

---

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/topskychen/tilde.git
cd tilde

# Install with uv
uv sync

# Initialize your profile
uv run tilde init
```

### Configure Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "tilde": {
      "command": "uv",
      "args": ["--directory", "/path/to/tilde", "run", "tilde"]
    }
  }
}
```

### Configure Cursor

Add to `.cursor/mcp.json` in your project:

```json
{
  "mcpServers": {
    "tilde": {
      "command": "uv",
      "args": ["--directory", "/path/to/tilde", "run", "tilde"]
    }
  }
}
```

### Create Your Profile

Edit `~/.tilde/profile.yaml`:

```yaml
schema_version: "1.0.0"

user_profile:
  identity:
    name: "Allen"
    role: "Senior Software Engineer"
    years_experience: 12
    # Add any custom fields you need:
    language: "English, Mandarin"
    github: "topskychen"

  tech_stack:
    languages:
      - Python
      - C++
      - TypeScript
    preferences:
      - "Prefer functional programming patterns"
      - "Use Vim keybindings"
      - "Avoid heavy ORMs; prefer raw SQL or lightweight wrappers"
    environment: "MacOS, Docker, Kubernetes"

  # Knowledge sources: books, docs, courses, articles, etc.
  knowledge:
    domains:
      finance: "Focus on technical indicators, backtesting, and risk-adjusted returns"
      distributed_systems: "Expertise in consensus algorithms and fault tolerance"
    
    sources:
      - title: "Designing Data-Intensive Applications"
        source_type: "book"
        insights:
          - "Prefer append-only logs over mutable state"
          - "Understand CAP theorem tradeoffs before choosing databases"
      - title: "LangChain Documentation"
        source_type: "document"
        url: "https://docs.langchain.com"
        insights:
          - "Use LCEL for building chains"

  # Skills with privacy controls
  skills:
    - name: "Prompt Engineering"
      visibility: "public"
      tags: ["AI", "LLM"]
    - name: "Trading Strategies"
      visibility: "private"
    - name: "Team Code Review"
      visibility: "team"

team_context:
  organization: "MyStartup Inc."
  coding_standards: "PEP8 strict, 100% test coverage required for core modules"
  architecture_patterns: "Microservices via gRPC"
  do_not_use:
    - "Pickle serialization"
    - "frontend-heavy logic"
```

---

## MCP Resources

tilde exposes these resources to agents:

| Resource URI | Description |
|-------------|-------------|
| `tilde://user/profile` | Full user profile |
| `tilde://user/identity` | Name, role, experience, custom fields |
| `tilde://user/tech_stack` | Languages, preferences, environment |
| `tilde://user/knowledge` | Knowledge sources, domains, projects |
| `tilde://user/skills` | Skills (filtered by visibility) |
| `tilde://user/experience` | Work history |
| `tilde://user/education` | Education background |
| `tilde://user/projects` | Personal/open-source projects |
| `tilde://user/publications` | Papers and publications |
| `tilde://team/context` | Team coding standards and patterns |

---

## MCP Tools

| Tool | Description |
|------|-------------|
| `get_profile` | Retrieve full or partial profile |
| `get_team_context` | Get team-specific context |
| `propose_update` | Agent proposes a profile update (queued for approval) |
| `list_pending_updates` | List updates awaiting user approval |

---

## CLI Commands

```bash
tilde init                    # Create default profile
tilde show                    # Display current profile
tilde edit                    # Open profile in $EDITOR
tilde pending                 # List pending agent updates
tilde approve <id>            # Approve an update
tilde reject <id>             # Reject an update
tilde log                     # View update history
tilde ingest <file>           # Extract insights from a document
tilde export --format json    # Export profile
```

### Document Ingestion

```bash
# Ingest a book and extract insights
tilde ingest "~/Books/DDIA.pdf" --topic data_systems

# Dry run to preview what would be extracted
tilde ingest notes.md --dry-run

# Auto-approve high-confidence updates
tilde ingest paper.pdf --auto-approve 0.8
```

### Resume Import

Bootstrap your profile from an existing resume:

```bash
# Import resume (PDF, DOCX, or text)
tilde ingest ~/Documents/resume.pdf --type resume

# Preview what would be extracted
tilde ingest resume.pdf --type resume --dry-run

# Auto-approve high-confidence items
tilde ingest resume.pdf --type resume --auto-approve 0.8
```

The resume importer extracts:
- **Identity**: Name, role, years of experience
- **Experience**: Work history with companies, roles, dates
- **Education**: Degrees, institutions, graduation years
- **Tech Stack**: Programming languages, frameworks, tools
- **Projects**: Personal and open-source projects
- **Publications**: Papers, patents, articles

### Skill Import (Anthropic SKILL.md)

Import agent skills from Anthropic's SKILL.md format:

```bash
# Import a single skill file
tilde ingest ~/skills/code-formatter/SKILL.md --type skill

# Preview what would be extracted
tilde ingest SKILL.md --type skill --dry-run

# Auto-approve (metadata-only, safe to auto-approve)
tilde ingest SKILL.md --type skill --auto-approve 0.9
```

The skill importer extracts:
- **Name**: Skill identifier from YAML frontmatter
- **Description**: What the skill does
- **Tags**: Optional categorization

> **Note**: Currently extracts metadata only. Script bundling and reference resolution planned for Phase 6.

### Team Management

```bash
# Create a team
tilde team create myteam --name "My Startup" --org "ACME Corp"

# Activate team context (applies to all profile queries)
tilde team activate myteam

# Sync team config from URL or git repo
tilde team sync https://example.com/team.json --activate
tilde team sync git@github.com:myorg/team-config.git --activate

# List and manage teams
tilde team list
tilde team show
tilde team edit
tilde team deactivate
```

---

## Storage Backends

tilde supports multiple storage backends:

| Backend | Use Case | Command |
|---------|----------|---------|
| **YAML** (default) | Human-readable, git-friendly | `TILDE_STORAGE=yaml` |
| **SQLite** | Queryable, memories, faster at scale | `TILDE_STORAGE=sqlite` |
| **Mem0** | Semantic search via embeddings | `TILDE_STORAGE=mem0` |

```bash
# Use SQLite backend
export TILDE_STORAGE=sqlite
tilde init

# Query profile fields (SQLite only)
uv run python -c "
from tilde.storage import get_storage
storage = get_storage(backend='sqlite')
print(storage.query('%languages%'))
"

# Mem0 requires: uv add mem0ai  (and OPENAI_API_KEY for embeddings)
```

---

## Roadmap

- [x] **Phase 1**: MVP with profile reading
- [x] **Phase 2**: Agent-proposed updates with approval flow
- [x] **Phase 3**: Document ingestion (books, PDFs)
- [x] **Phase 4**: Team sync for B2B use cases
- [x] **Phase 5**: SQLite and Mem0 storage backends
- [ ] **Phase 6**: Skill ingestion (Anthropic SKILL.md format)
  - [x] Metadata extraction (name, description from YAML frontmatter)
  - [ ] Script bundling and execution support
  - [ ] Reference resolution (inlining linked markdown files)

---

## Why "tilde"?

In Unix, `~` (tilde) represents your home directory — the place where your personal configuration lives. **tilde** is the home for your AI identity.

---

## Philosophy

1. **Local Sovereignty**: Your data, your machine, your rules
2. **Human-in-the-Loop**: Agents propose, humans decide
3. **Composable**: Works with any MCP-compliant tool
4. **Progressive Disclosure**: Start simple, add complexity as needed

---

## License

MIT

---

## Contributing

PRs welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) first.

---

<p align="center">
  <i>Configure once. Use everywhere.</i>
</p>
