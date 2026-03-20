# Testing the RAG System

This guide shows how to verify the RAG system is working correctly by comparing baseline model responses with RAG-augmented responses.

## 3-Step Testing Workflow

### Step 1: Verify Ollama Works Directly

Test the raw model without any RAG context:

```bash
chmod +x test_ollama_direct.sh
./test_ollama_direct.sh llama3.2 "What is async/await?"
```

This script:
- ✓ Checks Ollama connectivity
- ✓ Verifies models are pulled
- ✓ Tests embedding and chat endpoints
- ✓ Shows you raw model output (baseline)

**What to look for:**
- Does the model respond? (If not, Ollama isn't running)
- Is the response reasonable? (If gibberish, model isn't initialized)
- Does it answer your question? (Baseline behavior)

### Step 2: Ingest Your Test Documents

```bash
source .venv/bin/activate
rag ingest test_skills/
```

You should see a summary table:

```
              Ingestion Summary
┏━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ File        ┃ Chunks  ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━┩
│ jwt.md      │    5    │
│ oauth2.md   │    4    │
│ pods.md     │    6    │
│ deployments.md │   5  │
│ decorators.md  │    6  │
│ async.md       │    5  │
└─────────────┴─────────┘
✓ Ingested 6 file(s), 31 chunk(s)
```

Verify:
```bash
rag list
# Should show "default    31" (documents count)
```

### Step 3: Compare Baseline vs RAG

Run the comparison script:

```bash
python3 test_comparison.py "What is async/await in Python?"
```

This will:

1. **Show baseline response** - Model answering WITHOUT document context
2. **Show RAG response** - Model answering WITH retrieved document chunks
3. **Show sources** - What documents were used
4. **Compare** - Analysis of differences

**Example output:**

```
======================================================================
BASELINE: Model without RAG context
======================================================================
Async/await is a programming pattern that allows you to write
asynchronous code that looks synchronous. It uses the async and
await keywords to handle operations that take time, like network
requests or file I/O...

======================================================================
RAG-AUGMENTED: Model with document context
======================================================================
[Retrieved 2 relevant chunks]

Async/await is Python's native approach to writing asynchronous code.
A coroutine is a function defined with `async def`. It returns a
coroutine object when called and doesn't execute immediately.

You use the `await` keyword to pause execution until a coroutine
completes. For example:

    async def main():
        result = await fetch_data()
        print(result)

The event loop is the core of async execution and manages all
coroutines and I/O operations...

----------------------------------------------------------------------
Sources used:
  1. async.md > Basics (chunk 0)
  2. async.md > Running Multiple Coroutines (chunk 2)
```

## What Good RAG Looks Like

✅ **RAG response includes:**
- Specific code examples from your documents
- Exact terminology from your docs
- Multiple relevant chunks combined
- Cites the source documents

✅ **Comparison shows:**
- RAG answer is more detailed/specific
- RAG answer matches your document content
- Sources are accurate and relevant
- Baseline is more generic

❌ **Red flags:**
- RAG response ignores the context
- Sources don't match the answer
- No chunks retrieved (empty collection?)
- RAG answer is shorter/vaguer than baseline

## Test Questions

Try these with the test_skills corpus:

### Authentication questions
```bash
python3 test_comparison.py "How do JWT tokens work?"
python3 test_comparison.py "What is the difference between OAuth2 and JWT?"
python3 test_comparison.py "What are the security best practices for authentication?"
```

### Kubernetes questions
```bash
python3 test_comparison.py "What is a Kubernetes Pod?"
python3 test_comparison.py "How do Deployments differ from Pods?"
python3 test_comparison.py "Explain Pod networking"
```

### Python questions
```bash
python3 test_comparison.py "What are Python decorators and how do I use them?"
python3 test_comparison.py "Explain async/await in Python"
python3 test_comparison.py "What is functools.wraps?"
```

## Debugging: Why Might RAG Not Work?

### No chunks retrieved

**Problem:** `[Retrieved 0 relevant chunks]`

**Causes:**
- Documents not ingested: Run `rag ingest test_skills/`
- Question too different from document content: Try different wording
- Embedding model not working: Run `./test_ollama_direct.sh` to check

**Fix:** Check ChromaDB contents:
```bash
python3 << 'EOF'
import chromadb
db = chromadb.PersistentClient(path=".chroma")
col = db.get_collection("default")
print(f"Total documents: {col.count()}")
# Should be > 0
EOF
```

### Wrong documents retrieved

**Problem:** Sources don't match the question

**Causes:**
- Chunk size too small: Increase `chunk_size` in config.toml
- Top-k too low: Try `rag query "..." --top-k 8`
- Question is ambiguous: Be more specific

**Fix:** Try:
```bash
python3 test_comparison.py "your question"
# Then refine the question based on what was retrieved
```

### Response ignores context

**Problem:** RAG answer doesn't use the retrieved documents

**Causes:**
- Model too small: Try `llama3.2` or larger
- System prompt not working: Check chat.py
- Wrong model selected: Verify in config.toml

**Fix:** Try different models:
```bash
python3 test_comparison.py "your question"  # Uses llama3.2
rag query "your question" --model mistral   # Try mistral
```

## Advanced Testing

### Test with custom documents

Create your own markdown files:

```bash
mkdir -p my_docs
cat > my_docs/my_guide.md << 'EOF'
# My Custom Topic

Your custom documentation here...
EOF

rag ingest my_docs/
python3 test_comparison.py "question about your docs"
```

### Test different chunk sizes

Edit config.toml:
```toml
[rag]
chunk_size = 200      # Smaller chunks = more precision
chunk_overlap = 25

# or

chunk_size = 800      # Larger chunks = more context
chunk_overlap = 100
```

Re-ingest with `--clean`:
```bash
rag ingest test_skills/ --clean
python3 test_comparison.py "question"
```

### Test different models

Check available models:
```bash
curl http://localhost:11434/api/tags
```

Pull a different model:
```bash
ollama pull mistral
ollama pull neural-chat
```

Test with it:
```bash
python3 test_comparison.py "question" --model mistral
```

## Verification Checklist

- [ ] `./test_ollama_direct.sh` shows model responds
- [ ] `rag ingest test_skills/` succeeds
- [ ] `rag list` shows documents ingested
- [ ] `python3 test_comparison.py "test"` runs without errors
- [ ] RAG response includes document details
- [ ] Sources are cited and relevant
- [ ] Baseline vs RAG shows meaningful difference
- [ ] `rag chat` starts interactive session
- [ ] `rag query` returns contextual answers

## Next Steps

Once verified:
1. Ingest your own markdown files: `rag ingest ./my-docs/`
2. Use `rag chat` for interactive learning
3. Export questions as test cases: `python3 test_comparison.py "q" > results.txt`
4. Iterate on chunking strategy based on results
