# AI-Enhanced Descriptions using Ollama

This document describes the AI-enhanced description generation feature using Ollama.

## Overview

The system can use Ollama (local LLM) to generate stylized, keyword-aware descriptions for:
- **Shop highlights** on keyword pages (feed pages)
- **Menu item descriptions** on shop detail pages
- **Shop description sections** (front, interior, kitchen, ingredients) on shop detail pages

## Configuration

Add to `configs/site.yaml`:

```yaml
ai:
  enabled: true   # Enable AI-enhanced descriptions
  model: "llama3"  # Ollama model to use
  base_url: "http://localhost:11434"  # Ollama API base URL
```

## Requirements

1. **Ollama installed and running**: The Ollama service must be running locally
2. **Model downloaded**: The specified model (e.g., `llama3`) must be pulled:
   ```bash
   ollama pull llama3
   ```
3. **Python dependency**: `requests` package (already in requirements.txt)

## How It Works

### Shop Highlights Enhancement

On keyword pages (feed pages), shop highlights are enhanced using AI:
- **Input**: Shop details, persona, and the page's primary keyword
- **Output**: 2-3 stylized highlight sentences that incorporate the keyword context
- **Fallback**: If Ollama is unavailable or errors occur, falls back to template-based highlights

### Menu Item Description Enhancement

On shop detail pages, menu item descriptions are enhanced using AI:
- **Input**: Menu item details (name, protein, noodle, broth), persona, and optional keyword
- **Output**: Stylized, appetizing descriptions that highlight the dish's appeal
- **Fallback**: If Ollama is unavailable or errors occur, falls back to template-based descriptions

### Shop Description Section Enhancement

On shop detail pages, shop description sections (FRONT, INTERIOR, KITCHEN, INGREDIENTS) are enhanced using AI:
- **Input**: Shop details, section type, persona, and optional keyword
- **Output**: Enhanced descriptive text for each section that's more natural and engaging
- **Fallback**: If Ollama is unavailable or errors occur, falls back to template-based descriptions

### Integration Points

1. **`src/ai/ollama_client.py`**: Core Ollama API client
2. **`src/ai/description_enhancer.py`**: Enhancement functions that wrap the client
3. **`src/render/helpers.py`**: `build_shop_view()` function with optional AI enhancement
4. **`src/pipeline/generate_pages.py`**: Main pipeline that enables AI when configured

## Usage

The AI enhancement is **automatically enabled** when:
- `ai.enabled` is `true` in config
- Ollama is available and responding
- Keywords are available (for keyword pages)

The system gracefully falls back to template-based descriptions if:
- Ollama is not running
- The specified model is not available
- API errors occur
- AI is disabled in config

## Testing

To test if Ollama is available:
```python
from src.ai.ollama_client import is_ollama_available
print(is_ollama_available())  # True if Ollama is running
```

## Implementation Status

✅ **Implemented:**
- Shop highlights enhancement (keyword pages)
- Menu item description enhancement (shop detail pages)
- Shop description section enhancement (shop detail pages)

## Persona-Specific Narration

All AI-generated descriptions are written **from each persona's perspective**, using persona-specific voice and tone:

- **Budget Survival Mode**: Practical, value-focused, no-nonsense. Emphasizes price, portion size, and efficiency.
- **Athlete Recovery Mode**: Health-conscious, performance-oriented. Emphasizes protein content, digestibility, and nutritional quality.
- **Nomad Focus Mode**: Efficient, work-focused, practical. Emphasizes quiet atmosphere, fast service, and low friction.
- **Local Explorer Mode**: Adventurous, culturally aware. Emphasizes authentic flavors, local character, and bold tastes.

Each description type (menu items, shop highlights, shop descriptions) uses persona-specific instructions to ensure the narration matches the persona's perspective and priorities.

## Keyword-Aware Enhancement

All AI enhancements (menu items, shop descriptions, shop highlights) now use keyword context when available:

- **Keyword pages**: Use the page's primary keyword directly
- **Shop detail pages**: Use the best matching keyword from the persona's keyword manifest (matched by area, price band, or default to first keyword)

This ensures descriptions are contextually relevant to the search intent and keyword focus.

## Future Enhancements

- Caching of AI-generated content for reproducibility
- Batch processing for performance
