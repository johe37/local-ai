"""Ollama HTTP wrappers for embedding and chat."""

import httpx
import json
from typing import Generator


class OllamaError(Exception):
    """Ollama API error."""

    pass


def embed(text: str, model: str, base_url: str) -> list[float]:
    """Embed text using Ollama embedding model.

    Args:
        text: Text to embed
        model: Model name (e.g., "nomic-embed-text")
        base_url: Ollama base URL (e.g., "http://localhost:11434")

    Returns:
        Embedding vector as list of floats

    Raises:
        OllamaError: If connection fails or model not found
    """
    url = f"{base_url}/api/embed"
    payload = {"model": model, "input": text}

    try:
        with httpx.Client(timeout=60) as client:
            response = client.post(url, json=payload)
    except httpx.ConnectError as e:
        raise OllamaError(
            f"Cannot connect to Ollama at {base_url}. "
            "Make sure 'ollama serve' is running."
        ) from e

    if response.status_code == 404:
        raise OllamaError(
            f"Model '{model}' not found. "
            f"Run: ollama pull {model}"
        )

    if response.status_code != 200:
        raise OllamaError(
            f"Ollama API error: {response.status_code} {response.text}"
        )

    data = response.json()
    return data.get("embeddings", [[]])[0]


def chat(
    messages: list[dict],
    model: str,
    base_url: str,
    stream: bool = True,
) -> Generator[str, None, None]:
    """Chat with Ollama LLM (streaming).

    Args:
        messages: List of messages with "role" and "content"
        model: Model name (e.g., "llama3.2")
        base_url: Ollama base URL
        stream: Whether to stream tokens (default True)

    Yields:
        Token strings

    Raises:
        OllamaError: If connection fails or model not found
    """
    url = f"{base_url}/api/chat"
    payload = {"model": model, "messages": messages, "stream": stream}

    try:
        with httpx.Client(timeout=None) as client:
            with client.stream("POST", url, json=payload) as response:
                if response.status_code == 404:
                    raise OllamaError(
                        f"Model '{model}' not found. "
                        f"Run: ollama pull {model}"
                    )

                if response.status_code != 200:
                    raise OllamaError(
                        f"Ollama API error: {response.status_code} {response.text}"
                    )

                if not stream:
                    data = response.json()
                    yield data.get("message", {}).get("content", "")
                    return

                # Stream tokens from response
                for line in response.iter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        token = data.get("message", {}).get("content", "")
                        if token:
                            yield token
                    except json.JSONDecodeError:
                        continue

    except httpx.ConnectError as e:
        raise OllamaError(
            f"Cannot connect to Ollama at {base_url}. "
            "Make sure 'ollama serve' is running."
        ) from e
