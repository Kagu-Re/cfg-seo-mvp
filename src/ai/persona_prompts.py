"""
Persona-specific prompt templates for AI description generation.
Each persona has a distinct voice and perspective.
"""
from __future__ import annotations
from typing import Dict, Optional


def get_persona_voice(persona_id: str) -> Dict[str, str]:
    """
    Get persona-specific voice characteristics for prompts.
    
    Returns:
        Dict with 'perspective', 'tone', 'focus', and 'style' keys
    """
    voices = {
        "budget_survival": {
            "perspective": "a budget-conscious diner looking for maximum value",
            "tone": "practical, value-focused, no-nonsense",
            "focus": "price, portion size, filling meals, quick service",
            "style": "direct and straightforward, emphasizing value and efficiency",
            "voice_example": "This place delivers solid value without the fuss."
        },
        "athlete_recovery": {
            "perspective": "someone focused on post-workout nutrition and recovery",
            "tone": "health-conscious, performance-oriented, detail-focused",
            "focus": "protein content, digestion, light broths, nutritional quality",
            "style": "informative and precise, emphasizing protein and digestibility",
            "voice_example": "High protein density with clean, digestible ingredients."
        },
        "nomad_focus": {
            "perspective": "a remote worker or digital nomad needing a quiet workspace",
            "tone": "efficient, practical, work-focused",
            "focus": "quiet atmosphere, fast service, predictable experience, low friction",
            "style": "concise and practical, emphasizing efficiency and minimal disruption",
            "voice_example": "Quick, quiet service perfect for focused work sessions."
        },
        "local_explorer": {
            "perspective": "someone seeking authentic local experiences",
            "tone": "adventurous, appreciative, culturally aware",
            "focus": "authentic flavors, local character, bold tastes, hidden gems",
            "style": "enthusiastic and descriptive, emphasizing authenticity and flavor",
            "voice_example": "Authentic local spot with bold, street-level flavors."
        }
    }
    return voices.get(persona_id, {
        "perspective": "a diner",
        "tone": "neutral",
        "focus": "general appeal",
        "style": "clear and informative",
        "voice_example": "A good option for noodle soup."
    })


def build_persona_context(persona_id: str, persona_title: str) -> str:
    """
    Build persona context string for prompts.
    
    Args:
        persona_id: Persona ID (e.g., "budget_survival")
        persona_title: Persona title (e.g., "Budget Survival Mode")
    
    Returns:
        Formatted context string
    """
    voice = get_persona_voice(persona_id)
    return f"""Write from the perspective of {voice['perspective']}.
Tone: {voice['tone']}
Focus on: {voice['focus']}
Writing style: {voice['style']}
Example voice: "{voice['voice_example']}"
Write naturally in this persona's voice. Do not explicitly mention the persona type (e.g., don't say "as a digital nomad"). Just write in that voice naturally."""


def get_persona_specific_instructions(persona_id: str, description_type: str) -> str:
    """
    Get persona-specific instructions for different description types.
    
    Args:
        persona_id: Persona ID
        description_type: Type of description (menu_item, shop_highlight, shop_description)
    
    Returns:
        Persona-specific instruction string
    """
    base_instructions = {
        "budget_survival": {
            "menu_item": "Emphasize value, portion size, and filling qualities. Mention if it's a good deal.",
            "shop_highlight": "Focus on price, value, and efficiency. Keep it practical and no-nonsense.",
            "shop_description": "Highlight practical aspects: cleanliness, speed, value. Keep descriptions brief and functional."
        },
        "athlete_recovery": {
            "menu_item": "Emphasize protein content, digestibility, and nutritional benefits. Mention if it's light or recovery-friendly.",
            "shop_highlight": "Focus on protein density, clean preparation, and digestive safety. Keep it informative and health-focused.",
            "shop_description": "Highlight quality, cleanliness, and preparation methods. Focus on ingredients and nutritional aspects."
        },
        "nomad_focus": {
            "menu_item": "Emphasize speed, predictability, and ease. Mention if it's a reliable, quick option.",
            "shop_highlight": "Focus on quiet atmosphere, fast service, and low-friction experience. Keep it concise and practical.",
            "shop_description": "Highlight quiet spaces, efficient service, and work-friendly environment. Keep descriptions brief and functional."
        },
        "local_explorer": {
            "menu_item": "Emphasize authentic flavors, bold tastes, and local character. Make it sound exciting and culturally rich.",
            "shop_highlight": "Focus on authenticity, local vibe, and unique flavors. Keep it enthusiastic and descriptive.",
            "shop_description": "Highlight local character, authentic atmosphere, and cultural authenticity. Make descriptions vivid and engaging."
        }
    }
    
    persona_instructions = base_instructions.get(persona_id, {})
    return persona_instructions.get(description_type, "Write in a clear, appealing style.")
