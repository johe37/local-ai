"""Markdown ingestion, chunking, and ChromaDB storage."""

import re
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.config import Settings

from .config import Config
from .llm import embed


def chunk_markdown(text: str, chunk_size: int = 400, chunk_overlap: int = 50) -> list[dict]:
    """Chunk markdown text on headings with sliding window overlap.

    Args:
        text: Markdown content
        chunk_size: Target chunk size in characters
        chunk_overlap: Overlap between chunks

    Returns:
        List of dicts with "content", "heading" keys
    """
    chunks = []
    current_heading = ""
    current_section = ""

    # Split on markdown headings (^#{1,6} )
    lines = text.split("\n")

    for line in lines:
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)

        if heading_match:
            # Process accumulated section before new heading
            if current_section.strip():
                section_chunks = _sliding_window_chunks(
                    current_section,
                    chunk_size,
                    chunk_overlap,
                )
                for chunk_text in section_chunks:
                    chunks.append({
                        "content": chunk_text,
                        "heading": current_heading,
                    })

            current_heading = heading_match.group(2).strip()
            current_section = ""
        else:
            current_section += line + "\n"

    # Process final section
    if current_section.strip():
        section_chunks = _sliding_window_chunks(
            current_section,
            chunk_size,
            chunk_overlap,
        )
        for chunk_text in section_chunks:
            chunks.append({
                "content": chunk_text,
                "heading": current_heading,
            })

    return chunks


def _sliding_window_chunks(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """Apply sliding window chunking to text.

    Args:
        text: Text to chunk
        chunk_size: Target chunk size
        chunk_overlap: Character overlap between chunks

    Returns:
        List of chunk strings
    """
    if len(text) <= chunk_size:
        return [text.strip()]

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - chunk_overlap

    return chunks


def ingest_directory(
    directory: str,
    config: Config,
    clean: bool = False,
) -> dict:
    """Ingest all markdown files from a directory.

    Args:
        directory: Directory path
        config: Config object
        clean: If True, delete source docs before re-indexing

    Returns:
        Summary dict with file and chunk counts
    """
    path = Path(directory).expanduser().resolve()

    if not path.is_dir():
        raise ValueError(f"Not a directory: {path}")

    md_files = sorted(path.glob("**/*.md"))

    if not md_files:
        return {"files": 0, "chunks": 0, "details": []}

    summary = []

    for md_file in md_files:
        result = ingest_file(
            str(md_file),
            config,
            clean=clean,
        )
        summary.append(result)

    total_files = len(summary)
    total_chunks = sum(r["chunks"] for r in summary)

    return {
        "files": total_files,
        "chunks": total_chunks,
        "details": summary,
    }


def ingest_file(
    filepath: str,
    config: Config,
    clean: bool = False,
) -> dict:
    """Ingest a single markdown file.

    Args:
        filepath: Path to markdown file
        config: Config object
        clean: If True, delete source docs before re-indexing

    Returns:
        Summary dict with file path and chunk count
    """
    filepath = Path(filepath).expanduser().resolve()

    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    if not filepath.suffix == ".md":
        raise ValueError(f"Not a markdown file: {filepath}")

    # Read and chunk markdown
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()

    chunks = chunk_markdown(text, config.chunk_size, config.chunk_overlap)

    if not chunks:
        return {
            "filepath": str(filepath),
            "chunks": 0,
        }

    # Initialize ChromaDB
    db = chromadb.PersistentClient(path=str(config.chroma_path()))
    collection = db.get_or_create_collection(
        name=config.collection,
        metadata={"hnsw:space": "cosine"},
    )

    # Clean old docs if requested
    if clean:
        existing = collection.get(
            where={"source_file": str(filepath)}
        )
        if existing.get("ids"):
            collection.delete(ids=existing["ids"])

    # Embed and upsert chunks
    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for idx, chunk_data in enumerate(chunks):
        chunk_text = chunk_data["content"]
        heading = chunk_data["heading"]

        # Embed chunk
        embedding = embed(
            chunk_text,
            config.embed_model,
            config.ollama_base_url,
        )

        chunk_id = f"{filepath.name}::{idx}"
        ids.append(chunk_id)
        documents.append(chunk_text)
        embeddings.append(embedding)
        metadatas.append({
            "source_file": str(filepath),
            "heading": heading,
            "chunk_index": idx,
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    return {
        "filepath": str(filepath),
        "chunks": len(chunks),
    }
