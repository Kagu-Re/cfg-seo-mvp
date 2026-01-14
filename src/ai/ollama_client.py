"""
Ollama client for AI-enhanced description generation.
"""
from __future__ import annotations
from typing import Optional, Dict, Any
import requests
import json


class OllamaClient:
    """Client for interacting with Ollama API."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3", timeout: int = 60):
        """
        Initialize Ollama client.
        
        Args:
            base_url: Base URL for Ollama API (default: http://localhost:11434)
            model: Model name to use (default: llama3)
            timeout: Timeout in seconds for API requests (default: 60)
        """
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.api_url = f"{self.base_url}/api/generate"
    
    def is_available(self) -> bool:
        """Check if Ollama is available and responding."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except (requests.exceptions.RequestException, requests.exceptions.Timeout):
            return False
    
    def generate(self, prompt: str, model: Optional[str] = None, stream: bool = False) -> str:
        """
        Generate text using Ollama.
        
        Args:
            prompt: The prompt to send to the model
            model: Model name (overrides default)
            stream: Whether to stream the response (default: False)
        
        Returns:
            Generated text
        """
        model = model or self.model
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": stream
        }
        
        try:
            response = requests.post(
                self.api_url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            return result.get("response", "").strip()
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Ollama API error: {e}") from e
    
    def generate_description(
        self,
        description_type: str,
        context: Dict[str, Any],
        keyword: Optional[str] = None
    ) -> str:
        """
        Generate a stylized description based on context and keyword.
        
        Args:
            description_type: Type of description (e.g., "menu_item", "shop_highlight")
            context: Context dictionary with shop/item details
            keyword: Primary keyword for the page (optional)
        
        Returns:
            Generated description
        """
        prompt = self._build_prompt(description_type, context, keyword)
        return self.generate(prompt)
    
    def _build_prompt(self, description_type: str, context: Dict[str, Any], keyword: Optional[str] = None) -> str:
        """Build a prompt for description generation."""
        if description_type == "menu_item":
            return self._build_menu_item_prompt(context, keyword)
        elif description_type == "shop_highlight":
            return self._build_shop_highlight_prompt(context, keyword)
        elif description_type == "shop_description":
            return self._build_shop_description_prompt(context, keyword)
        elif description_type == "review":
            return self._build_review_prompt(context, keyword)
        else:
            raise ValueError(f"Unknown description type: {description_type}")
    
    def _get_persona_context(self, persona_id: Optional[str], persona_title: Optional[str]) -> str:
        """Get persona-specific context for prompts."""
        if not persona_id or not persona_title:
            return ""
        from src.ai.persona_prompts import build_persona_context
        return build_persona_context(persona_id, persona_title)
    
    def _build_menu_item_prompt(self, context: Dict[str, Any], keyword: Optional[str] = None) -> str:
        """Build prompt for menu item description with persona perspective."""
        item_name = context.get("name", "")
        protein = context.get("protein", "").replace("_", " ")
        noodle = context.get("noodle", "").replace("_", " ")
        broth = context.get("broth", "").replace("_", " ")
        is_unique = context.get("is_unique", False)
        persona_id = context.get("persona_id", "")
        persona_title = context.get("persona", "")
        
        keyword_context = f" The page is about: {keyword}." if keyword else ""
        uniqueness = " This is a signature/specialty dish." if is_unique else ""
        
        # Get persona-specific context
        persona_perspective = self._get_persona_context(persona_id, persona_title)
        from src.ai.persona_prompts import get_persona_specific_instructions
        persona_instructions = get_persona_specific_instructions(persona_id, "menu_item") if persona_id else ""
        
        prompt = f"""Write a brief menu item description (1-2 sentences, 60-150 characters) for a noodle soup dish. Do not use quotes.

{persona_perspective}

Dish: {item_name}
Protein: {protein}
Noodle type: {noodle}
Broth: {broth}{uniqueness}{keyword_context}

{persona_instructions}
Do not repeat the dish name. Write from the persona's perspective, as if you are that persona describing this dish.

Description:"""
        return prompt
    
    def _build_shop_highlight_prompt(self, context: Dict[str, Any], keyword: Optional[str] = None) -> str:
        """Build prompt for shop highlight description with persona perspective."""
        shop_name = context.get("name", "")
        area = context.get("area", "")
        price_band = context.get("price_band", "")
        signature_dish = context.get("signature_dish", "")
        service_style = context.get("service_style", "")
        persona_id = context.get("persona_id", "")
        persona_title = context.get("persona", "")
        
        keyword_context = f" The page is about: {keyword}." if keyword else ""
        
        # Get persona-specific context
        persona_perspective = self._get_persona_context(persona_id, persona_title)
        from src.ai.persona_prompts import get_persona_specific_instructions
        persona_instructions = get_persona_specific_instructions(persona_id, "shop_highlight") if persona_id else ""
        
        prompt = f"""Write a brief highlight sentence (60-90 characters) for a noodle shop. Do not use quotes.

{persona_perspective}

Shop: {shop_name}
Area: {area}
Price: {price_band}
Service: {service_style}
Signature dish: {signature_dish}{keyword_context}

{persona_instructions}
Write from the persona's perspective, as if you are that persona recommending this shop. No quotes, no extra punctuation.

Highlight:"""
        return prompt
    
    def _build_shop_description_prompt(self, context: Dict[str, Any], keyword: Optional[str] = None) -> str:
        """Build prompt for shop description section with persona perspective."""
        section = context.get("section", "front")  # front, interior, kitchen, ingredients
        shop_name = context.get("name", "")
        area = context.get("area", "")
        persona_id = context.get("persona_id", "")
        persona_title = context.get("persona", "")
        
        keyword_context = f" The page is about: {keyword}." if keyword else ""
        
        section_descriptions = {
            "front": "storefront/exterior appearance",
            "interior": "interior space and atmosphere",
            "kitchen": "kitchen and preparation area",
            "ingredients": "ingredients and sourcing"
        }
        section_desc = section_descriptions.get(section, section)
        
        # Get persona-specific context
        persona_perspective = self._get_persona_context(persona_id, persona_title)
        from src.ai.persona_prompts import get_persona_specific_instructions
        persona_instructions = get_persona_specific_instructions(persona_id, "shop_description") if persona_id else ""
        
        prompt = f"""Write a brief descriptive phrase or sentence (30-80 characters) about the {section_desc} of a noodle shop. Do not use quotes.

{persona_perspective}

Shop: {shop_name}
Area: {area}{keyword_context}

{persona_instructions}
Write from the persona's perspective, as if you are that persona describing this {section}. Keep it concise and natural.

Description:"""
        return prompt
    
    def _build_review_prompt(self, context: Dict[str, Any], keyword: Optional[str] = None) -> str:
        """Build prompt for review generation."""
        target_type = context.get("target_type", "shop")
        rating = context.get("rating", 3)
        shop_name = context.get("shop_name", "")
        area = context.get("area", "")
        price_band = context.get("price_band", "")
        menu_item_name = context.get("menu_item_name", "")
        persona_id = context.get("persona_id", "")
        persona_title = context.get("persona", "")
        
        keyword_context = f" The page is about: {keyword}." if keyword else ""
        
        # Get persona context
        persona_perspective = self._get_persona_context(persona_id, persona_title) if persona_id else ""
        
        if target_type == "shop":
            prompt = f"""Write a brief, authentic customer review (2-3 sentences, 80-150 characters) for a noodle shop. Do not use quotes.

{persona_perspective}

Shop: {shop_name}
Area: {area}
Price: {price_band}
Rating: {rating} out of 5 stars{keyword_context}

Write naturally in the persona's voice. The review should reflect a {rating}-star experience. Be specific about what you liked or didn't like. Keep it authentic and conversational.

Review:"""
        else:  # menu_item
            prompt = f"""Write a brief, authentic customer review (1-2 sentences, 60-120 characters) for a menu item. Do not use quotes.

{persona_perspective}

Dish: {menu_item_name}
Shop: {shop_name}
Rating: {rating} out of 5 stars{keyword_context}

Write naturally in the persona's voice. The review should reflect a {rating}-star experience. Focus on the dish itself - taste, texture, value. Keep it authentic and conversational.

Review:"""
        
        return prompt


# Global client instance (lazy initialization)
_client: Optional[OllamaClient] = None


def get_client(model: str = "llama3") -> OllamaClient:
    """Get or create global Ollama client instance."""
    global _client
    if _client is None:
        _client = OllamaClient(model=model)
    return _client


def is_ollama_available() -> bool:
    """Check if Ollama is available."""
    try:
        client = get_client()
        return client.is_available()
    except Exception:
        return False
