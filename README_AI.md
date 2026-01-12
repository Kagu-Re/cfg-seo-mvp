# AI-Enhanced Descriptions with Ollama

The system now supports AI-enhanced, keyword-aware descriptions using Ollama!

## Quick Start

1. **Ensure Ollama is installed and running**
   ```bash
   # Check if Ollama is running
   curl http://localhost:11434/api/tags
   ```

2. **Pull a model** (if not already done):
   ```bash
   ollama pull llama3
   ```

3. **Enable AI in config** (`configs/site.yaml`):
   ```yaml
   ai:
     enabled: true
     model: "llama3"
     base_url: "http://localhost:11434"
   ```

4. **Generate pages**:
   ```bash
   python -m src.pipeline.generate_pages --config configs/site.yaml --out output
   ```

## What Gets Enhanced

- **Shop highlights on keyword pages**: AI generates stylized highlights that incorporate the page's primary keyword
- **Future**: Menu item descriptions, shop descriptions

## How It Works

When AI is enabled and Ollama is available:
- The system generates shop highlights using AI prompts that include:
  - Shop details (name, area, price, signature dish)
  - Persona information
  - The page's primary keyword
- Falls back gracefully to template-based descriptions if Ollama is unavailable

## Configuration

See `configs/site.yaml` for AI configuration options:
- `enabled`: Enable/disable AI enhancement
- `model`: Ollama model name (default: "llama3")
- `base_url`: Ollama API URL (default: "http://localhost:11434")

## Testing

Test if Ollama is available:
```python
from src.ai.ollama_client import is_ollama_available
print(is_ollama_available())  # True if running
```

## Files

- `src/ai/ollama_client.py`: Ollama API client
- `src/ai/description_enhancer.py`: Enhancement functions
- `docs/AI_DESCRIPTIONS.md`: Detailed documentation
