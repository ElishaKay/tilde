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


if __name__ == "__main__":
    app()
