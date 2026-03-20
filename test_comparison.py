#!/usr/bin/env python3
"""
Test script to compare RAG vs non-RAG responses.

This helps verify that the RAG system is actually retrieving and using
document context to improve answers.

Usage:
    python3 test_comparison.py "your question here"
    python3 test_comparison.py "What is async/await?"
"""

import sys
import httpx
from pathlib import Path

from rag.config import load_config
from rag.llm import chat as ollama_chat, OllamaError
from rag.retriever import retrieve


def test_baseline(question: str, config) -> str:
    """Query the model with NO RAG context (baseline)."""
    print("\n" + "=" * 70)
    print("BASELINE: Model without RAG context")
    print("=" * 70)

    messages = [
        {
            "role": "system",
            "content": "You are a helpful assistant. Answer questions concisely.",
        },
        {"role": "user", "content": question},
    ]

    response_text = ""
    for token in ollama_chat(
        messages,
        config.chat_model,
        config.ollama_base_url,
        stream=True,
    ):
        response_text += token
        print(token, end="", flush=True)

    print("\n")
    return response_text


def test_rag(question: str, config) -> tuple[str, list[dict]]:
    """Query the model WITH RAG context (augmented)."""
    print("\n" + "=" * 70)
    print("RAG-AUGMENTED: Model with document context")
    print("=" * 70)

    # Retrieve relevant chunks
    chunks, metadatas = retrieve(question, config)

    if not chunks:
        print("[⚠️  No relevant documents found!]\n")
        context = ""
        metadatas = []
    else:
        print(f"[Retrieved {len(chunks)} relevant chunks]\n")
        context = "\n\n".join(chunks)

    # Build system prompt with context
    system_prompt = (
        "You are a helpful assistant. Answer based on the provided context. "
        "If the answer is not in the context, say so.\n\n"
        "Context:\n"
    )

    if context:
        system_prompt += context
    else:
        system_prompt += "(No context available)"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": question},
    ]

    response_text = ""
    for token in ollama_chat(
        messages,
        config.chat_model,
        config.ollama_base_url,
        stream=True,
    ):
        response_text += token
        print(token, end="", flush=True)

    print("\n")
    return response_text, metadatas


def print_sources(metadatas: list[dict]) -> None:
    """Print source document citations."""
    if not metadatas:
        return

    print("\n" + "-" * 70)
    print("Sources used:")
    for i, metadata in enumerate(metadatas[:3], 1):
        source = Path(metadata.get("source_file", "unknown")).name
        heading = metadata.get("heading", "")
        chunk_idx = metadata.get("chunk_index", "?")

        if heading:
            print(f"  {i}. {source} > {heading} (chunk {chunk_idx})")
        else:
            print(f"  {i}. {source} (chunk {chunk_idx})")


def print_comparison(baseline: str, rag: str) -> None:
    """Print analysis of differences."""
    print("\n" + "=" * 70)
    print("ANALYSIS")
    print("=" * 70)

    baseline_len = len(baseline)
    rag_len = len(rag)

    print(f"Baseline response length: {baseline_len} chars")
    print(f"RAG response length:      {rag_len} chars")

    if rag_len > baseline_len * 1.5:
        print("✓ RAG response is significantly more detailed")
    elif rag_len < baseline_len * 0.8:
        print("⚠ RAG response is shorter (may indicate less context)")
    else:
        print("~ Similar length responses")

    # Check for specific indicators
    print("\nLook for:")
    print("  - Does RAG answer cite specific details from docs?")
    print("  - Is RAG answer more accurate/relevant?")
    print("  - Does RAG answer mention things in your documents?")
    print("  - Is the baseline answer generic?")


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 test_comparison.py 'your question here'")
        print("\nExamples:")
        print("  python3 test_comparison.py 'What is async/await?'")
        print("  python3 test_comparison.py 'How do JWT tokens work?'")
        print("  python3 test_comparison.py 'Explain Kubernetes pods'")
        sys.exit(1)

    question = " ".join(sys.argv[1:])
    config = load_config()

    print(f"\n📝 Question: {question}")

    try:
        # Test baseline (no RAG)
        baseline_response = test_baseline(question, config)

        # Test with RAG
        rag_response, metadatas = test_rag(question, config)

        # Show sources
        if metadatas:
            print_sources(metadatas)

        # Compare
        print_comparison(baseline_response, rag_response)

        print("\n" + "=" * 70)
        print("✓ Test complete!")
        print("=" * 70)
        print("\n💡 Tips:")
        print("  - Run multiple times with different questions")
        print("  - Compare specificity of answers")
        print("  - Check if RAG answer references your documents")
        print("  - Verify sources are correct")

    except OllamaError as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
