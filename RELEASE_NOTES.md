# 🎉 tilde v0.1.0 — Initial Release

> *Your AI agents' home directory*

**tilde** is now available on PyPI! Install with:

```bash
pip install tilde-ai
tilde init
```

## ✨ Features

- **🏠 Local-First**: Your data stays on your machine by default
- **📋 Structured Profiles**: Identity, tech stack, knowledge, skills
- **🔌 MCP Standard**: Works with Claude Desktop, Cursor, Windsurf, and any MCP-compliant agent
- **✏️ Human-in-the-Loop**: Agents propose updates, you approve them
- **🔧 Extensible Schema**: Add custom fields without modifying code
- **🔒 Skills Privacy**: Control which skills are visible to agents (public/private/team)
- **🤖 Agent-Callable Skills**: Define skills that AI agents can invoke on your behalf
- **📄 Resume Import**: Bootstrap your profile from existing resume/CV
- **📚 Knowledge Sources**: Books, docs, courses, articles — unified learning model
- **👥 Team Sync**: Share coding standards across your team

## 📦 What's Included

- Full MCP server implementation
- CLI for profile management (`tilde init`, `tilde show`, `tilde edit`)
- Skills import/export (Anthropic SKILL.md format)
- Resume ingestion with LLM extraction
- SQLite and Mem0 storage backends
- Document ingestion for knowledge management

## 🚀 Quick Start

```bash
pip install tilde-ai
tilde init
tilde show
```

Configure Claude Desktop or Cursor — see [README](https://github.com/topskychen/tilde#readme) for details.

## 📖 Documentation

Full documentation available at: https://github.com/topskychen/tilde

---

*Configure once. Use everywhere. Your data, your control.*
