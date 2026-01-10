"""CLI for tilde profile management."""

import subprocess
import sys
from pathlib import Path

import typer
from rich import print as rprint
from rich.console import Console
from rich.syntax import Syntax

from tilde.schema import TildeProfile
from tilde.storage import get_storage

app = typer.Typer(
    name="tilde",
    help="Local-first MCP profile server for AI agents.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def init(
    force: bool = typer.Option(False, "--force", "-f", help="Overwrite existing profile"),
) -> None:
    """Initialize a new tilde profile."""
    storage = get_storage()

    if storage.exists() and not force:
        rprint(f"[yellow]Profile already exists at {storage.path}[/yellow]")
        rprint("Use --force to overwrite.")
        raise typer.Exit(1)

    # Create default profile
    profile = TildeProfile()
    storage.save(profile)

    rprint(f"[green]✓[/green] Created profile at [cyan]{storage.path}[/cyan]")
    rprint("\nEdit your profile with:")
    rprint(f"  [dim]tilde edit[/dim]")


@app.command()
def show(
    section: str = typer.Argument(None, help="Section to show: identity, tech_stack, domains, team"),
) -> None:
    """Display the current profile."""
    storage = get_storage()

    if not storage.exists():
        rprint("[red]No profile found.[/red] Run [cyan]tilde init[/cyan] first.")
        raise typer.Exit(1)

    profile = storage.load()

    # Get the relevant data
    if section is None:
        data = profile.model_dump(exclude_none=True)
    elif section == "identity":
        data = profile.user_profile.identity.model_dump(exclude_none=True)
    elif section == "tech_stack":
        data = profile.user_profile.tech_stack.model_dump(exclude_none=True)
    elif section == "domains":
        data = profile.user_profile.domain_knowledge.model_dump(exclude_none=True)
    elif section == "team":
        if profile.team_context:
            data = profile.team_context.model_dump(exclude_none=True)
        else:
            data = {}
    else:
        rprint(f"[red]Unknown section: {section}[/red]")
        rprint("Valid sections: identity, tech_stack, domains, team")
        raise typer.Exit(1)

    # Pretty print as YAML-like output
    import yaml

    yaml_str = yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)
    syntax = Syntax(yaml_str, "yaml", theme="monokai", line_numbers=False)
    console.print(syntax)


@app.command()
def edit() -> None:
    """Open the profile in your default editor."""
    storage = get_storage()

    if not storage.exists():
        rprint("[yellow]No profile found. Creating one...[/yellow]")
        profile = TildeProfile()
        storage.save(profile)

    # Get editor from environment
    import os

    editor = os.environ.get("EDITOR", "vim")

    rprint(f"Opening {storage.path} in {editor}...")
    subprocess.run([editor, str(storage.path)])


@app.command()
def export(
    format: str = typer.Option("json", "--format", "-f", help="Export format: json or yaml"),
) -> None:
    """Export the profile to stdout."""
    storage = get_storage()

    if not storage.exists():
        rprint("[red]No profile found.[/red]", file=sys.stderr)
        raise typer.Exit(1)

    profile = storage.load()

    if format == "json":
        print(profile.model_dump_json(indent=2, exclude_none=True))
    elif format == "yaml":
        import yaml

        data = profile.model_dump(exclude_none=True)
        print(yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False))
    else:
        rprint(f"[red]Unknown format: {format}[/red]", file=sys.stderr)
        raise typer.Exit(1)


@app.command()
def path() -> None:
    """Show the profile path."""
    storage = get_storage()
    print(storage.path)


@app.command()
def ingest(
    document_path: str = typer.Argument(..., help="Path to document (PDF, EPUB, TXT, MD)"),
    topic: str = typer.Option(None, "--topic", "-t", help="Topic hint for extraction"),
    doc_type: str = typer.Option(None, "--type", help="Document type: book, resume, paper, notes"),
    model: str = typer.Option(None, "--model", "-m", help="LLM model (default: from config)"),
    auto_approve: float = typer.Option(None, "--auto-approve", help="Auto-approve updates above this confidence (0-1)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be extracted without saving"),
) -> None:
    """Ingest a document and extract profile updates.
    
    Processes a book, paper, or document to extract insights that can be added
    to your profile. Updates are queued for approval unless --auto-approve is set.
    
    Use --type resume for resumes/CVs to extract experience, education, skills, etc.
    Use --type skill for Anthropic SKILL.md files to import agent skills.
    
    Requires GOOGLE_API_KEY environment variable (or OPENAI_API_KEY as fallback).
    Configure default model with TILDE_LLM_MODEL environment variable.
    """
    from rich.progress import Progress, SpinnerColumn, TextColumn

    from tilde.ingest.loader import load_document
    from tilde.updates import get_update_queue

    # Load document
    rprint(f"[dim]Loading document:[/dim] {document_path}")
    try:
        doc = load_document(document_path)
    except FileNotFoundError:
        rprint(f"[red]File not found:[/red] {document_path}")
        raise typer.Exit(1)
    except ImportError as e:
        rprint(f"[red]Missing dependency:[/red] {e}")
        raise typer.Exit(1)
    except ValueError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)

    rprint(f"[dim]Document loaded:[/dim] {doc.title} ({len(doc.content):,} chars)")

    # Extract updates - use resume extractor if type is resume
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        if doc_type == "resume":
            progress.add_task("Extracting resume data...", total=None)
            from tilde.ingest.resume_extractor import extract_from_resume
            try:
                updates = extract_from_resume(doc, model)
            except RuntimeError as e:
                rprint(f"[red]Error:[/red] {e}")
                raise typer.Exit(1)
        elif doc_type == "skill":
            progress.add_task("Extracting skill metadata...", total=None)
            from tilde.ingest.skill_extractor import extract_from_skill
            updates = extract_from_skill(doc)
        else:
            progress.add_task("Extracting profile insights...", total=None)
            from tilde.ingest.extractor import extract_profile_updates
            try:
                updates = extract_profile_updates(doc, topic, model)
            except RuntimeError as e:
                rprint(f"[red]Error:[/red] {e}")
                raise typer.Exit(1)

    if not updates:
        rprint("[yellow]No profile updates could be extracted from this document.[/yellow]")
        return

    rprint(f"\n[green]Found {len(updates)} potential updates:[/green]\n")

    # Display updates
    from rich.table import Table

    table = Table()
    table.add_column("Field", style="green")
    table.add_column("Action")
    table.add_column("Value")
    table.add_column("Confidence")

    for u in updates:
        value_str = str(u.proposed_value)
        if len(value_str) > 50:
            value_str = value_str[:47] + "..."
        table.add_row(
            u.field_path,
            u.action,
            value_str,
            f"{u.confidence:.0%}",
        )

    console.print(table)

    if dry_run:
        rprint("\n[dim]Dry run - no updates saved.[/dim]")
        return

    # Queue updates
    queue = get_update_queue()
    approved_count = 0
    
    for update in updates:
        update_id = queue.propose(
            field_path=update.field_path,
            proposed_value=update.proposed_value,
            action=update.action,
            reason=update.reason,
            source_agent=update.source_agent,
            confidence=update.confidence,
        )
        
        if auto_approve is not None and update.confidence >= auto_approve:
            from tilde.updates import apply_update_to_profile
            
            queue.approve(update_id)
            storage = get_storage()
            profile = storage.load()
            profile_dict = profile.model_dump()
            updated_dict = apply_update_to_profile(profile_dict, update)
            updated_profile = TildeProfile.model_validate(updated_dict)
            storage.save(updated_profile)
            approved_count += 1

    pending_count = len(updates) - approved_count
    
    if approved_count > 0:
        rprint(f"\n[green]✓ Auto-approved {approved_count} high-confidence updates[/green]")
    
    if pending_count > 0:
        rprint(f"[cyan]→ {pending_count} updates pending approval[/cyan]")
        rprint("[dim]Run[/dim] tilde pending [dim]to review[/dim]")


@app.command()
def serve() -> None:
    """Start the MCP server (for debugging)."""
    from tilde.server import main as server_main

    server_main()


@app.command()
def config(
    save: bool = typer.Option(False, "--save", "-s", help="Save current settings to config file"),
    set_value: list[str] = typer.Option(None, "--set", help="Set a config value (format: key=value)"),
    show_path: bool = typer.Option(False, "--path", "-p", help="Show config file path only"),
) -> None:
    """Show or modify tilde configuration.
    
    Configuration is loaded from ~/.tilde/config.yaml and can be overridden
    via environment variables.
    
    Examples:
        tilde config                    # Show current config
        tilde config --save             # Save current settings to file
        tilde config --set llm_model=gemini-1.5-pro
        tilde config --set llm_model=gemini-1.5-pro --save
    
    Environment variables (override file settings):
        GOOGLE_API_KEY: Google/Gemini API key (primary)
        OPENAI_API_KEY: OpenAI API key (fallback)
        TILDE_LLM_MODEL: Override LLM model
        TILDE_EMBEDDING_MODEL: Override embedding model
        TILDE_STORAGE: Storage backend (yaml, sqlite, mem0)
    """
    from rich.panel import Panel
    from rich.table import Table

    from tilde.config import (
        CONFIG_FILE_PATH,
        get_config,
        load_config_file,
        reset_config,
        save_config,
    )

    # Just show path if requested
    if show_path:
        print(CONFIG_FILE_PATH)
        return

    # Reset cache to pick up any changes
    reset_config()
    
    # Apply --set values if provided
    if set_value:
        file_config = load_config_file()
        for item in set_value:
            if "=" not in item:
                rprint(f"[red]Invalid format:[/red] {item}")
                rprint("[dim]Use: --set key=value[/dim]")
                raise typer.Exit(1)
            key, value = item.split("=", 1)
            
            # Validate key
            valid_keys = ["llm_model", "llm_temperature", "embedding_model", 
                         "embedding_dimensions", "storage_backend"]
            if key not in valid_keys:
                rprint(f"[red]Unknown config key:[/red] {key}")
                rprint(f"[dim]Valid keys: {', '.join(valid_keys)}[/dim]")
                raise typer.Exit(1)
            
            # Convert types
            if key in ["llm_temperature"]:
                value = float(value)
            elif key in ["embedding_dimensions"]:
                value = int(value)
            
            file_config[key] = value
            rprint(f"[green]✓[/green] Set {key} = {value}")
        
        # Save if --set was used (even without --save)
        if save or set_value:
            from tilde.config import TildeConfig
            
            cfg = TildeConfig(**file_config)
            saved_path = save_config(cfg)
            rprint(f"[green]✓[/green] Saved to [cyan]{saved_path}[/cyan]")
            reset_config()
            return

    # Get current config
    try:
        cfg = get_config()
        provider = cfg.provider
        api_key_status = "[green]✓ Set[/green]"
    except RuntimeError:
        from tilde.config import TildeConfig
        cfg = TildeConfig()
        provider = "[red]Not configured[/red]"
        api_key_status = "[red]✗ Missing[/red]"

    # Check if config file exists
    config_file_exists = CONFIG_FILE_PATH.exists()
    config_file_status = "[green]exists[/green]" if config_file_exists else "[dim]not created[/dim]"

    # Build configuration table
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Key", style="cyan")
    table.add_column("Value")

    table.add_row("Provider", provider)
    table.add_row("API Key", api_key_status)
    table.add_row("", "")
    table.add_row("LLM Model", cfg.llm_model)
    table.add_row("LLM Temperature", str(cfg.llm_temperature))
    table.add_row("Embedding Model", cfg.embedding_model)
    table.add_row("Embedding Dimensions", str(cfg.embedding_dimensions))
    table.add_row("", "")
    
    # Storage info
    storage = get_storage()
    table.add_row("Storage Backend", cfg.storage_backend)
    table.add_row("Storage Path", str(storage.path))
    table.add_row("", "")
    table.add_row("Config File", str(CONFIG_FILE_PATH))
    table.add_row("Config File Status", config_file_status)

    panel = Panel(
        table,
        title="[bold]tilde Configuration[/bold]",
        border_style="blue",
    )
    console.print(panel)

    # Show save hint if no config file
    if not config_file_exists:
        rprint("\n[dim]Save current settings with:[/dim] tilde config --save")

    # Show environment variable hints if API key is missing
    if provider == "[red]Not configured[/red]":
        rprint("\n[yellow]⚠ No API key configured.[/yellow]")
        rprint("[dim]Set one of these environment variables:[/dim]")
        rprint("  export GOOGLE_API_KEY='your-key'  [dim]# Primary[/dim]")
        rprint("  export OPENAI_API_KEY='your-key'  [dim]# Fallback[/dim]")
    
    # Handle --save without --set
    if save and not set_value:
        saved_path = save_config(cfg)
        rprint(f"\n[green]✓[/green] Saved configuration to [cyan]{saved_path}[/cyan]")


@app.command()
def pending() -> None:
    """List pending profile updates from agents."""
    from rich.table import Table

    from tilde.updates import get_update_queue

    queue = get_update_queue()
    updates = queue.list_pending()

    if not updates:
        rprint("[dim]No pending updates.[/dim]")
        return

    table = Table(title="Pending Updates")
    table.add_column("ID", style="cyan")
    table.add_column("Field", style="green")
    table.add_column("Action")
    table.add_column("Value")
    table.add_column("Reason", style="dim")
    table.add_column("Confidence")

    for u in updates:
        value_str = str(u.proposed_value)
        if len(value_str) > 30:
            value_str = value_str[:27] + "..."
        
        table.add_row(
            u.id,
            u.field_path,
            u.action,
            value_str,
            u.reason or "",
            f"{u.confidence:.0%}",
        )

    console.print(table)
    rprint("\n[dim]Use[/dim] tilde approve <id> [dim]or[/dim] tilde reject <id>")


@app.command()
def approve(
    update_id: str = typer.Argument(..., help="ID of the update to approve"),
) -> None:
    """Approve a pending update and apply it to your profile."""
    from tilde.updates import apply_update_to_profile, get_update_queue

    queue = get_update_queue()
    update = queue.approve(update_id)

    if not update:
        rprint(f"[red]Update '{update_id}' not found.[/red]")
        raise typer.Exit(1)

    # Apply the update to the profile
    storage = get_storage()
    profile = storage.load()
    profile_dict = profile.model_dump()
    
    updated_dict = apply_update_to_profile(profile_dict, update)
    updated_profile = TildeProfile.model_validate(updated_dict)
    storage.save(updated_profile)

    rprint(f"[green]✓[/green] Approved and applied update [cyan]{update_id}[/cyan]")
    rprint(f"  [dim]Field:[/dim] {update.field_path}")
    rprint(f"  [dim]Action:[/dim] {update.action}")
    rprint(f"  [dim]Value:[/dim] {update.proposed_value}")


@app.command()
def reject(
    update_id: str = typer.Argument(..., help="ID of the update to reject"),
) -> None:
    """Reject a pending update."""
    from tilde.updates import get_update_queue

    queue = get_update_queue()
    update = queue.reject(update_id)

    if not update:
        rprint(f"[red]Update '{update_id}' not found.[/red]")
        raise typer.Exit(1)

    rprint(f"[yellow]✗[/yellow] Rejected update [cyan]{update_id}[/cyan]")
    rprint(f"  [dim]Field:[/dim] {update.field_path}")


@app.command()
def log(
    limit: int = typer.Option(10, "--limit", "-n", help="Number of entries to show"),
) -> None:
    """Show recent update history."""
    from rich.table import Table

    from tilde.updates import get_update_queue

    queue = get_update_queue()
    entries = queue.get_log(limit)

    if not entries:
        rprint("[dim]No update history.[/dim]")
        return

    table = Table(title="Update History")
    table.add_column("Time", style="dim")
    table.add_column("Status")
    table.add_column("Field", style="green")
    table.add_column("Value")
    table.add_column("Agent", style="dim")

    for entry in reversed(entries):
        u = entry.update
        value_str = str(u.proposed_value)
        if len(value_str) > 25:
            value_str = value_str[:22] + "..."
        
        status_style = "green" if entry.status == "approved" else "red"
        
        table.add_row(
            entry.applied_at.strftime("%m/%d %H:%M"),
            f"[{status_style}]{entry.status}[/{status_style}]",
            u.field_path,
            value_str,
            u.source_agent,
        )

    console.print(table)


# =============================================================================
# Team Commands
# =============================================================================

team_app = typer.Typer(help="Manage team context.")
app.add_typer(team_app, name="team")


@team_app.command("create")
def team_create(
    team_id: str = typer.Argument(..., help="Unique team identifier"),
    name: str = typer.Option(..., "--name", "-n", help="Team display name"),
    org: str = typer.Option(None, "--org", "-o", help="Organization name"),
) -> None:
    """Create a new team configuration."""
    from tilde.team.manager import get_team_manager

    manager = get_team_manager()
    
    try:
        config = manager.create_team(team_id, name, org)
        rprint(f"[green]✓[/green] Created team [cyan]{team_id}[/cyan]")
        rprint(f"  [dim]Name:[/dim] {config.team_name}")
        if config.organization:
            rprint(f"  [dim]Organization:[/dim] {config.organization}")
        rprint(f"\n[dim]Activate with:[/dim] tilde team activate {team_id}")
    except ValueError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@team_app.command("list")
def team_list() -> None:
    """List all available teams."""
    from rich.table import Table

    from tilde.team.manager import get_team_manager

    manager = get_team_manager()
    teams = manager.list_teams()
    active_id = manager.get_active_team_id()

    if not teams:
        rprint("[dim]No teams configured.[/dim]")
        rprint("[dim]Create one with:[/dim] tilde team create <id> --name 'Team Name'")
        return

    table = Table(title="Teams")
    table.add_column("ID", style="cyan")
    table.add_column("Name")
    table.add_column("Organization", style="dim")
    table.add_column("Active")

    for team_id in teams:
        config = manager.get_team(team_id)
        if config:
            is_active = "✓" if team_id == active_id else ""
            table.add_row(
                team_id,
                config.team_name,
                config.organization or "",
                f"[green]{is_active}[/green]",
            )

    console.print(table)


@team_app.command("show")
def team_show(
    team_id: str = typer.Argument(None, help="Team ID (default: active team)"),
) -> None:
    """Show team configuration."""
    import yaml

    from tilde.team.manager import get_team_manager

    manager = get_team_manager()
    
    if team_id is None:
        team_id = manager.get_active_team_id()
        if not team_id:
            rprint("[yellow]No active team. Specify a team ID or activate one.[/yellow]")
            raise typer.Exit(1)

    config = manager.get_team(team_id)
    if not config:
        rprint(f"[red]Team '{team_id}' not found.[/red]")
        raise typer.Exit(1)

    data = config.model_dump(exclude_none=True)
    yaml_str = yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)
    syntax = Syntax(yaml_str, "yaml", theme="monokai", line_numbers=False)
    console.print(syntax)


@team_app.command("activate")
def team_activate(
    team_id: str = typer.Argument(..., help="Team ID to activate"),
) -> None:
    """Activate a team context."""
    from tilde.team.manager import get_team_manager

    manager = get_team_manager()
    
    try:
        config = manager.activate_team(team_id)
        rprint(f"[green]✓[/green] Activated team [cyan]{team_id}[/cyan]")
        rprint(f"  [dim]Team context will be included in profile responses.[/dim]")
    except ValueError as e:
        rprint(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@team_app.command("deactivate")
def team_deactivate() -> None:
    """Deactivate the current team context."""
    from tilde.team.manager import get_team_manager

    manager = get_team_manager()
    active = manager.get_active_team_id()
    
    if not active:
        rprint("[yellow]No team is currently active.[/yellow]")
        return
    
    manager.deactivate_team()
    rprint(f"[yellow]✗[/yellow] Deactivated team [cyan]{active}[/cyan]")


@team_app.command("sync")
def team_sync(
    source: str = typer.Argument(..., help="Source: file path, URL, or git repo"),
    activate: bool = typer.Option(False, "--activate", "-a", help="Activate the team after syncing"),
) -> None:
    """Sync team configuration from a source.
    
    Supports local files, HTTP URLs, and git repositories.
    """
    from tilde.team.sync import get_team_sync

    sync = get_team_sync()
    result = sync.auto_sync(source)

    if result.success:
        rprint(f"[green]✓[/green] {result.message}")
        if result.changes:
            for change in result.changes:
                rprint(f"  [dim]•[/dim] {change}")
        
        if activate and result.team_id:
            from tilde.team.manager import get_team_manager
            manager = get_team_manager()
            manager.activate_team(result.team_id)
            rprint(f"[green]✓[/green] Activated team [cyan]{result.team_id}[/cyan]")
    else:
        rprint(f"[red]✗[/red] {result.message}")
        raise typer.Exit(1)


@team_app.command("edit")
def team_edit(
    team_id: str = typer.Argument(None, help="Team ID (default: active team)"),
) -> None:
    """Edit team configuration in your default editor."""
    import os
    import subprocess

    from tilde.team.manager import get_team_manager

    manager = get_team_manager()
    
    if team_id is None:
        team_id = manager.get_active_team_id()
        if not team_id:
            rprint("[yellow]No active team. Specify a team ID.[/yellow]")
            raise typer.Exit(1)

    config = manager.get_team(team_id)
    if not config:
        rprint(f"[red]Team '{team_id}' not found.[/red]")
        raise typer.Exit(1)

    path = manager._get_team_path(team_id)
    editor = os.environ.get("EDITOR", "vim")
    
    rprint(f"Opening {path} in {editor}...")
    subprocess.run([editor, str(path)])


if __name__ == "__main__":
    app()
