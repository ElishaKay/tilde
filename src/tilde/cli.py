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
    model: str = typer.Option("gemini-2.0-flash", "--model", "-m", help="LLM model to use"),
    auto_approve: float = typer.Option(None, "--auto-approve", help="Auto-approve updates above this confidence (0-1)"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be extracted without saving"),
) -> None:
    """Ingest a document and extract profile updates.
    
    Processes a book, paper, or document to extract insights that can be added
    to your profile. Updates are queued for approval unless --auto-approve is set.
    
    Requires GOOGLE_API_KEY or OPENAI_API_KEY environment variable.
    """
    from rich.progress import Progress, SpinnerColumn, TextColumn

    from tilde.ingest.extractor import extract_profile_updates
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

    # Extract updates
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        progress.add_task("Extracting profile insights...", total=None)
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


if __name__ == "__main__":
    app()
