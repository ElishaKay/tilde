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
