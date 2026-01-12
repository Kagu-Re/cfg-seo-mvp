"""
AI-enhanced description generation using Ollama.
Falls back to template-based generation if Ollama is unavailable.
"""
from __future__ import annotations
from typing import Optional, Dict, Any, List
from src.ai.ollama_client import get_client, is_ollama_available
from src.schema.models import Shop, MenuItem, Persona, ShopDescriptions, DescriptionBlock


def enhance_menu_item_description_ai(
    item: MenuItem,
    keyword: Optional[str] = None,
    persona: Optional[Persona] = None,
    fallback_description: Optional[str] = None
) -> str:
    """
    Generate AI-enhanced menu item description using Ollama.
    
    Args:
        item: MenuItem object
        keyword: Primary keyword for the page (optional)
        persona: Persona object (optional, for tone)
        fallback_description: Fallback description if AI unavailable
    
    Returns:
        Generated description
    """
    if not is_ollama_available():
        return fallback_description or item.description
    
    try:
        client = get_client()
        context = {
            "name": item.name,
            "protein": item.protein,
            "noodle": item.noodle,
            "broth": item.broth,
            "is_unique": item.is_unique,
        }
        if persona:
            context["persona"] = persona.title
            context["persona_id"] = persona.id
        
        description = client.generate_description(
            "menu_item",
            context,
            keyword
        )
        
        # Ensure description is reasonable length (fallback if too long/short)
        if len(description) < 20 or len(description) > 200:
            return fallback_description or item.description
        
        return description
    except Exception:
        # Fall back to template-based description on any error
        return fallback_description or item.description


def enhance_shop_highlights_ai(
    shop: Shop,
    persona: Persona,
    keyword: Optional[str] = None,
    fallback_highlights: Optional[List[str]] = None
) -> List[str]:
    """
    Generate AI-enhanced shop highlights using Ollama.
    
    Args:
        shop: Shop object
        persona: Persona object
        keyword: Primary keyword for the page (optional)
        fallback_highlights: Fallback highlights if AI unavailable
    
    Returns:
        List of highlight strings (2-3 items)
    """
    if not is_ollama_available():
        return fallback_highlights or []
    
    try:
        client = get_client()
        highlights = []
        
        # Generate 2-3 highlights
        context = {
            "name": shop.name,
            "area": shop.area,
            "price_band": shop.price_band,
            "service_style": shop.service_style,
            "signature_dish": shop.signature_dish or "",
            "persona": persona.title,
            "persona_id": persona.id,  # Already included
        }
        
        # Generate highlights one by one
        for i in range(3):
            highlight = client.generate_description(
                "shop_highlight",
                {**context, "highlight_index": i},
                keyword
            )
            
            # Clean and validate - remove quotes, extra punctuation
            highlight = highlight.strip().strip('"').strip("'").strip('.').strip()
            # Remove any leading/trailing quotes that might be in the response
            if highlight.startswith('"') and highlight.endswith('"'):
                highlight = highlight[1:-1].strip()
            if 30 <= len(highlight) <= 100:  # Reasonable length
                highlights.append(highlight)
            elif len(highlights) < 2 and len(highlight) >= 20:  # Allow slightly shorter if we need more
                highlights.append(highlight)
            if len(highlights) >= 3:
                break
        
        # Ensure we have at least 2 highlights
        if len(highlights) < 2:
            return fallback_highlights or []
        
        return highlights[:3]  # Max 3 highlights
    except Exception:
        # Fall back to template-based highlights on any error
        return fallback_highlights or []


def enhance_shop_descriptions_ai(
    shop: Shop,
    persona: Persona,
    keyword: Optional[str] = None,
    fallback_descriptions: Optional[ShopDescriptions] = None
) -> ShopDescriptions:
    """
    Generate AI-enhanced shop description sections using Ollama.
    
    Args:
        shop: Shop object
        persona: Persona object
        keyword: Primary keyword for the page (optional)
        fallback_descriptions: Fallback descriptions if AI unavailable
    
    Returns:
        ShopDescriptions with enhanced text in DescriptionBlocks
    """
    if not is_ollama_available():
        return fallback_descriptions or shop.descriptions
    
    try:
        client = get_client()
        enhanced = ShopDescriptions()
        
        # Enhance each section if it exists
        sections = [
            ("front", shop.descriptions.front if shop.descriptions else []),
            ("interior", shop.descriptions.interior if shop.descriptions else []),
            ("kitchen", shop.descriptions.kitchen if shop.descriptions else []),
            ("ingredients", shop.descriptions.ingredients if shop.descriptions else []),
        ]
        
        for section_name, blocks in sections:
            enhanced_blocks = []
            for block in blocks:
                # Enhance the text of each description block
                context = {
                    "section": section_name,
                    "name": shop.name,
                    "area": shop.area,
                    "persona": persona.title,
                    "persona_id": persona.id,
                }
                
                enhanced_text = client.generate_description(
                    "shop_description",
                    context,
                    keyword
                )
                
                # Clean and validate
                enhanced_text = enhanced_text.strip().strip('"').strip("'").strip('.').strip()
                if 20 <= len(enhanced_text) <= 150:  # Reasonable length
                    enhanced_blocks.append(DescriptionBlock(
                        category=block.category,
                        text=enhanced_text,
                        confidence=block.confidence
                    ))
                else:
                    # Keep original if enhancement is invalid
                    enhanced_blocks.append(block)
            
            # Set the enhanced blocks
            if section_name == "front":
                enhanced.front = enhanced_blocks
            elif section_name == "interior":
                enhanced.interior = enhanced_blocks
            elif section_name == "kitchen":
                enhanced.kitchen = enhanced_blocks
            elif section_name == "ingredients":
                enhanced.ingredients = enhanced_blocks
        
        return enhanced
    except Exception:
        # Fall back to original descriptions on any error
        return fallback_descriptions or shop.descriptions
