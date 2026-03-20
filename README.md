# Local RAG CLI

A fully offline RAG (Retrieval-Augmented Generation) CLI application that ingests markdown files and answers questions using a local LLM.

## Quick Start

### 1. Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. Pull Required Ollama Models

Make sure Ollama is running (`ollama serve`), then:

```bash
ollama pull nomic-embed-text    # For embeddings (~274MB)
ollama pull llama3.2            # For chat (~2GB)
```

### 3. Ingest Your Markdown Files

```bash
rag ingest ./test_skills/           # Ingest a directory
# or
rag ingest ./test_skills/python/async.md  # Ingest a single file
```

### 4. Query Your Knowledge Base

One-shot Q&A:
```bash
rag query "What is async/await in Python?"
rag query "How do JWT tokens work?" --show-sources
```

Interactive REPL:
```bash
rag chat
```

## Commands

### `rag ingest PATH`
Ingest markdown files from a directory or single file.

**Options:**
- `--collection NAME` - Use a specific collection (default: "default")
- `--clean` - Delete old docs before re-indexing (handles file deletions)

**Examples:**
```bash
rag ingest ./docs/
rag ingest ./notes/example.md --clean
```

### `rag query QUERY`
Run a one-shot question-answer query.

**Options:**
- `--collection NAME` - Query a specific collection
- `--model NAME` - Use a different chat model
- `--top-k N` - Retrieve N chunks (default: 4)
- `--show-sources` - Display source document citations

**Examples:**
```bash
rag query "How does authentication work?"
rag query "Explain Kubernetes" --show-sources --top-k 5
```

### `rag chat`
Start an interactive multi-turn REPL with conversation history.

**Options:**
- `--collection NAME` - Chat with a specific collection

Context is refreshed for each turn with RAG retrieval. Last 10 turns are kept in history to maintain conversation coherence.

### `rag list`
List all collections and document counts.

```bash
rag list
```

### `rag clear`
Delete a collection and all its documents.

```bash
rag clear --collection default
rag clear --confirm  # Skip confirmation
```

## Configuration

Edit `config.toml` to customize defaults:

```toml
[models]
chat = "llama3.2"
embed = "nomic-embed-text"

[rag]
collection = "default"
chunk_size = 400          # Characters per chunk
chunk_overlap = 50        # Overlap between chunks
top_k = 4                 # Chunks to retrieve per query

[storage]
chroma_dir = ".chroma"    # Vector DB location

[ollama]
base_url = "http://localhost:11434"
```

CLI flags override config file values.

## How It Works

### Ingestion
1. **Parse**: Read markdown files and split on headings
2. **Chunk**: Apply sliding-window chunking (with overlap)
3. **Embed**: Use Ollama's `nomic-embed-text` to create embeddings
4. **Store**: Upsert chunks into ChromaDB (idempotent by file+index ID)

### Query/Chat
1. **Embed**: Embed the user's question
2. **Retrieve**: Similarity search in ChromaDB for top-k chunks
3. **Prompt**: Build a system prompt: "Answer using only: {chunks}"
4. **Generate**: Stream response from Ollama's chat model
5. **Display**: Show answer with source citations

## Architecture

- **LLM**: Ollama (local inference)
- **Embeddings**: nomic-embed-text via Ollama
- **Vector DB**: ChromaDB (embedded, SQLite-backed, no server)
- **CLI**: Click (simple, composable commands)
- **UI**: Rich (spinners, tables, streaming output)

## Test Skills

The repository includes sample markdown files in `test_skills/`:

- `authentication/` - JWT and OAuth2 documentation
- `kubernetes/` - Pods and Deployments guides
- `python/` - Decorators and async/await tutorials

Try:
```bash
rag ingest test_skills/
rag query "What are Kubernetes pods?"
rag chat
```

## Troubleshooting

**"Cannot connect to Ollama"**
- Make sure Ollama is running: `ollama serve`
- Check the base URL in config.toml (default: http://localhost:11434)

**"Model 'X' not found"**
- Pull the model: `ollama pull llama3.2`
- Or configure a different model in config.toml

**"No relevant documents found"**
- Ingest documents first: `rag ingest ./docs/`
- Try a more specific query
- Increase `top_k` in config.toml

**Duplicate documents after re-ingesting**
- Use `--clean` flag: `rag ingest ./docs/ --clean`

## Performance Tips

- Larger `chunk_size` = fewer chunks but more context per chunk
- Larger `chunk_overlap` = more redundancy but slower ingestion
- Smaller `top_k` = faster queries with less context
- Use `--model` to switch to a faster model for chat (e.g., `mistral` instead of `llama3.2`)

## License

MIT
