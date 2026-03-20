"""Interactive REPL chat loop."""

from collections import deque
from typing import Optional

from rich.console import Console
from rich.live import Live
from rich.text import Text

from .config import Config
from .llm import chat as ollama_chat, OllamaError
from .retriever import retrieve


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


class ChatREPL:
    """Interactive chat REPL with RAG context and conversation history."""

    def __init__(self, config: Config):
        """Initialize chat REPL.

        Args:
            config: Config object
        """
        self.config = config
        self.console = Console()
        self.history: deque = deque(maxlen=20)  # Keep last 10 turns (user + assistant)
        self.collection_exists = self._check_collection()

    def _check_collection(self) -> bool:
        """Check if collection exists."""
        try:
            import chromadb
            db = chromadb.PersistentClient(path=str(self.config.chroma_path()))
            db.get_collection(name=self.config.collection)
            return True
        except ValueError:
            return False

    def run(self) -> None:
        """Run the chat REPL loop."""
        self.console.print(
            f"[bold cyan]RAG Chat[/bold cyan] (collection: {self.config.collection})"
        )

        if not self.collection_exists:
            self.console.print(
                "[yellow]Warning: No documents ingested yet. "
                "Run 'rag ingest' first.[/yellow]"
            )

        self.console.print("Type [bold]exit[/bold] or [bold]quit[/bold] to quit.\n")

        while True:
            try:
                user_input = self.console.input("[bold cyan]You:[/bold cyan] ").strip()
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Interrupted.[/yellow]")
                break
            except EOFError:
                self.console.print("\n[yellow]EOF.[/yellow]")
                break

            if not user_input:
                continue

            if user_input.lower() in ("exit", "quit"):
                self.console.print("[yellow]Goodbye![/yellow]")
                break

            self._handle_turn(user_input)

    def _handle_turn(self, user_message: str) -> None:
        """Process a single chat turn.

        Args:
            user_message: User's input
        """
        # Add user message to history
        self.history.append({"role": "user", "content": user_message})

        # Retrieve context
        chunks, metadatas = retrieve(user_message, self.config)

        # Warn if no context found
        if not chunks:
            self.console.print(
                "[yellow]⚠ No relevant documents found.[/yellow]"
            )
            chunks = []
            context = ""
        else:
            context = "\n\n".join(chunks)

        # Build system prompt with context
        system_prompt = build_system_prompt(self.config.personality, context)

        # Build messages for API
        messages = [
            {"role": "system", "content": system_prompt},
        ]

        # Add recent conversation history (exclude oldest messages to stay in context window)
        for msg in self.history:
            messages.append(msg)

        # Stream response
        self.console.print("[bold green]Assistant:[/bold green] ", end="")

        response_text = ""
        try:
            with Live("", refresh_per_second=10) as live:
                for token in ollama_chat(
                    messages,
                    self.config.chat_model,
                    self.config.ollama_base_url,
                    stream=True,
                ):
                    response_text += token
                    live.update(Text(response_text, style="green"))

            self.console.print()  # newline

            # Add assistant response to history
            self.history.append({"role": "assistant", "content": response_text})

            # Show sources if context was found
            if metadatas:
                self.console.print("[dim]Sources:[/dim]")
                for metadata in metadatas[:3]:  # Show top 3 sources
                    source = metadata.get("source_file", "unknown")
                    heading = metadata.get("heading", "")
                    source_str = f"{source}"
                    if heading:
                        source_str += f" > {heading}"
                    self.console.print(f"  • {source_str}")
                self.console.print()

        except OllamaError as e:
            self.console.print(f"[bold red]Error: {e}[/bold red]")
            # Remove failed turn from history
            self.history.pop()
