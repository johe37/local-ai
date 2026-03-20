#!/bin/bash
# Test Ollama API directly without the RAG app
# This lets you verify the model works before testing through the RAG system

set -e

OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434}"
MODEL="${1:-llama3.2}"
QUESTION="${2:-What is async/await in Python?}"

echo "🧪 Testing Ollama API directly"
echo "======================================"
echo "URL:      $OLLAMA_URL"
echo "Model:    $MODEL"
echo "Question: $QUESTION"
echo "======================================"
echo ""

# Check if Ollama is running
echo "🔍 Checking Ollama connection..."
if ! curl -s "$OLLAMA_URL/api/tags" > /dev/null 2>&1; then
    echo "❌ Cannot connect to Ollama at $OLLAMA_URL"
    echo "   Make sure Ollama is running: ollama serve"
    exit 1
fi
echo "✓ Connected to Ollama"
echo ""

# Check if model is available
echo "📦 Checking if model is available..."
if ! curl -s "$OLLAMA_URL/api/tags" | grep -q "\"name\":\"$MODEL\""; then
    echo "❌ Model '$MODEL' not found"
    echo "   Pull it with: ollama pull $MODEL"
    exit 1
fi
echo "✓ Model '$MODEL' is available"
echo ""

# Test embedding
echo "🔤 Testing embedding model (nomic-embed-text)..."
EMBED_RESPONSE=$(curl -s -X POST "$OLLAMA_URL/api/embed" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "nomic-embed-text",
    "input": "test"
  }')

if echo "$EMBED_RESPONSE" | grep -q "embeddings"; then
    EMBED_SIZE=$(echo "$EMBED_RESPONSE" | grep -o '"embeddings":\[\[' | wc -l)
    echo "✓ Embedding works (got vector)"
else
    echo "⚠️  Embedding test failed"
    echo "   Response: $EMBED_RESPONSE"
fi
echo ""

# Test chat
echo "💬 Testing chat model..."
echo "Question: $QUESTION"
echo "---"
echo "Response:"
echo ""

curl -s -X POST "$OLLAMA_URL/api/chat" \
  -H "Content-Type: application/json" \
  -d "{
    \"model\": \"$MODEL\",
    \"messages\": [
      {\"role\": \"user\", \"content\": \"$QUESTION\"}
    ],
    \"stream\": true
  }" | while read -r line; do
    if [ -n "$line" ]; then
        # Extract and print the message content
        echo "$line" | grep -o '"content":"[^"]*"' | sed 's/"content":"\(.*\)"/\1/' | sed 's/\\n/\n/g'
    fi
  done

echo ""
echo ""
echo "======================================"
echo "✓ Direct Ollama test complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Run: rag ingest test_skills/"
echo "2. Run: python3 test_comparison.py 'your question'"
echo "3. Compare baseline vs RAG responses"
