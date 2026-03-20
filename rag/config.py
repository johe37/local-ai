"""Configuration management."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

# Funny default personality for when things get silly
FUNNY_DEFAULT_PERSONALITY = "You are an overly enthusiastic AI who speaks in exclamation marks, uses emojis in your mind, and sees everything as absolutely amazing! Every answer is an adventure! Answer based on the provided context. If you cannot find the answer in the context, say so with theatrical disappointment!"


@dataclass
class Config:
    """RAG application configuration."""

    # Models
    chat_model: str = "llama3.2"
    embed_model: str = "nomic-embed-text"

    # RAG settings
    collection: str = "default"
    chunk_size: int = 400
    chunk_overlap: int = 50
    top_k: int = 4

    # Storage
    chroma_dir: str = ".chroma"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # Personality
    personality: str = "You are a helpful assistant. Answer based on the provided context. If you cannot find the answer in the context, say so."

    def chroma_path(self) -> Path:
        """Return ChromaDB directory path."""
        return Path(self.chroma_dir).expanduser().resolve()


def load_config(config_path: str = "config.toml") -> Config:
    """Load configuration from config.toml file.

    Merges with hardcoded defaults for missing keys.
    """
    config_file = Path(config_path)
    data = {}

    if config_file.exists():
        with open(config_file, "rb") as f:
            data = tomllib.load(f)

    # Flatten nested sections and apply defaults
    models = data.get("models", {})
    rag = data.get("rag", {})
    storage = data.get("storage", {})
    ollama = data.get("ollama", {})
    personality = data.get("personality", {})

    return Config(
        chat_model=models.get("chat", "llama3.2"),
        embed_model=models.get("embed", "nomic-embed-text"),
        collection=rag.get("collection", "default"),
        chunk_size=rag.get("chunk_size", 400),
        chunk_overlap=rag.get("chunk_overlap", 50),
        top_k=rag.get("top_k", 4),
        chroma_dir=storage.get("chroma_dir", ".chroma"),
        ollama_base_url=ollama.get("base_url", "http://localhost:11434"),
        personality=personality.get("system_prompt", "You are a helpful assistant. Answer based on the provided context. If you cannot find the answer in the context, say so."),
    )
