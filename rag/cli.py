"""Click CLI entry point and subcommands."""

from pathlib import Path

import click
import chromadb
from rich.console import Console
from rich.table import Table

from .config import Config, load_config
from .chat import ChatREPL
from .ingest import ingest_directory, ingest_file
from .llm import OllamaError
from .retriever import retrieve, list_collections, ensure_collection_exists


console = Console()


def build_system_prompt(personality: str, context: str) -> str:
    """Build system prompt with personality and context.

    Args:
        personality: The AI's personality/system prompt
        context: Retrieved context or empty string

    Returns:
        Complete system prompt string
    """
    prompt = personality.rstrip() + "\n\nContext:\n"
    return prompt + (context if context else "(No context available)")


@click.group()
@click.pass_context
def main(ctx):
    """Local RAG CLI over Markdown Files."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config()
    ensure_collection_exists(ctx.obj["config"])


@main.command()
@click.argument("path")
@click.option(
    "--collection",
    default=None,
    help="Collection name (overrides config)",
)
@click.option(
    "--clean",
    is_flag=True,
    help="Delete source docs before re-indexing (handles file shrinkage)",
)
@click.pass_context
def ingest(ctx, path: str, collection: str, clean: bool):
    """Ingest markdown files into the RAG database.

    PATH can be a directory or a single .md file.
    """
    config = ctx.obj["config"]

    if collection:
        config.collection = collection

    try:
        target = Path(path).expanduser()

        if target.is_dir():
            result = ingest_directory(path, config, clean=clean)
        elif target.is_file():
            result = ingest_file(path, config, clean=clean)
            # Wrap single file result in summary format
            result = {
                "files": 1,
                "chunks": result["chunks"],
                "details": [result],
            }
        else:
            console.print(f"[red]Path not found: {path}[/red]")
            return

        # Print summary table
        if result["details"]:
            table = Table(title="Ingestion Summary")
            table.add_column("File", style="cyan")
            table.add_column("Chunks", justify="right", style="magenta")

            for detail in result["details"]:
                filepath = Path(detail["filepath"]).name
                table.add_row(filepath, str(detail["chunks"]))

            console.print(table)
            console.print(
                f"[green]✓ Ingested {result['files']} file(s), "
                f"{result['chunks']} chunk(s)[/green]"
            )
        else:
            console.print("[yellow]No markdown files found.[/yellow]")

    except OllamaError as e:
        console.print(f"[red]Error: {e}[/red]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@main.command()
@click.argument("query")
@click.option(
    "--collection",
    default=None,
    help="Collection name (overrides config)",
)
@click.option(
    "--model",
    default=None,
    help="Chat model (overrides config)",
)
@click.option(
    "--top-k",
    type=int,
    default=None,
    help="Number of chunks to retrieve (overrides config)",
)
@click.option(
    "--show-sources",
    is_flag=True,
    help="Show source documents",
)
@click.option(
    "--personality",
    default=None,
    help="AI personality (overrides config)",
)
@click.pass_context
def query(
    ctx,
    query: str,
    collection: str,
    model: str,
    top_k: int,
    show_sources: bool,
    personality: str,
):
    """Run a one-shot Q&A query."""
    config = ctx.obj["config"]

    if collection:
        config.collection = collection
    if model:
        config.chat_model = model
    if top_k:
        config.top_k = top_k
    if personality:
        config.personality = personality

    try:
        # Retrieve context
        chunks, metadatas = retrieve(query, config)

        if not chunks:
            console.print(
                "[yellow]⚠ No relevant documents found. "
                "Try 'rag ingest' first.[/yellow]"
            )
            context = ""
        else:
            context = "\n\n".join(chunks)

        # Build system prompt
        system_prompt = build_system_prompt(config.personality, context)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query},
        ]

        # Stream response
        console.print()
        response_text = ""
        for token in ollama_chat(
            messages,
            config.chat_model,
            config.ollama_base_url,
            stream=True,
        ):
            response_text += token
            console.print(token, end="")

        console.print("\n")

        # Show sources
        if show_sources and metadatas:
            console.print("[dim]Sources:[/dim]")
            for metadata in metadatas[:3]:
                source = metadata.get("source_file", "unknown")
                heading = metadata.get("heading", "")
                source_str = f"{source}"
                if heading:
                    source_str += f" > {heading}"
                console.print(f"  • {source_str}")

    except OllamaError as e:
        console.print(f"[red]Error: {e}[/red]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@main.command()
@click.option(
    "--collection",
    default=None,
    help="Collection name (overrides config)",
)
@click.option(
    "--personality",
    default=None,
    help="AI personality (overrides config)",
)
@click.pass_context
def chat(ctx, collection: str, personality: str):
    """Start an interactive chat REPL with RAG context."""
    config = ctx.obj["config"]

    if collection:
        config.collection = collection
    if personality:
        config.personality = personality

    try:
        repl = ChatREPL(config)
        repl.run()
    except OllamaError as e:
        console.print(f"[red]Error: {e}[/red]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@main.command()
@click.pass_context
def list(ctx):
    """List collections and document counts."""
    config = ctx.obj["config"]

    try:
        collections = list_collections(config)

        if not collections:
            console.print("[yellow]No collections found.[/yellow]")
            return

        table = Table(title="Collections")
        table.add_column("Collection", style="cyan")
        table.add_column("Documents", justify="right", style="magenta")

        for col in collections:
            table.add_row(col["name"], str(col["count"]))

        console.print(table)

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


@main.command()
@click.option(
    "--collection",
    default=None,
    help="Collection name to delete (overrides config)",
)
@click.option(
    "--confirm",
    is_flag=True,
    help="Skip confirmation prompt",
)
@click.pass_context
def clear(ctx, collection: str, confirm: bool):
    """Delete a collection (with confirmation)."""
    config = ctx.obj["config"]

    if collection:
        target_collection = collection
    else:
        target_collection = config.collection

    if not confirm:
        confirmed = click.confirm(
            f"Delete collection '{target_collection}'? This cannot be undone.",
            default=False,
        )
        if not confirmed:
            console.print("[yellow]Cancelled.[/yellow]")
            return

    try:
        db = chromadb.PersistentClient(path=str(config.chroma_path()))
        db.delete_collection(name=target_collection)
        console.print(f"[green]✓ Deleted collection '{target_collection}'[/green]")
    except ValueError as e:
        console.print(f"[yellow]Collection not found: {target_collection}[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")


# Import chat function for use in query command
from .llm import chat as ollama_chat


if __name__ == "__main__":
    main()
