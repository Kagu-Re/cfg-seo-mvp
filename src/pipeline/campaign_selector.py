"""
Campaign winner selection logic.
Uses existing persona scoring to select shops/items for campaigns.
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from random import Random

from src.schema.models import Shop, MenuItem, Persona
from src.schema.campaign_models import CampaignConfig
from src.scoring.score import score_shop_for_persona


def select_shops_for_campaign(
    campaign: CampaignConfig,
    shops: List[Shop],
    persona: Persona,
    rng: Optional[Random] = None
) -> List[Tuple[Shop, float]]:
    """
    Select shops for a campaign based on selection criteria.
    
    Args:
        campaign: Campaign configuration
        shops: List of all available shops
        persona: Persona to score against
        rng: Optional random number generator for random_sample method
    
    Returns:
        List of tuples (Shop, score) sorted by score (descending)
    """
    # Apply hard filters first
    filtered_shops = _apply_shop_filters(shops, campaign.selection.filters)
    
    if not filtered_shops:
        return []
    
    # Score all filtered shops
    scored_shops: List[Tuple[Shop, float]] = []
    for shop in filtered_shops:
        score = score_shop_for_persona(persona, shop)
        
        # Apply min_score filter
        if score >= campaign.selection.min_score:
            scored_shops.append((shop, score))
    
    # Sort by score (descending)
    scored_shops.sort(key=lambda x: x[1], reverse=True)
    
    # Apply selection method
    if campaign.selection.method == "score_based":
        # Already sorted by score, just take top_n
        selected = scored_shops[:campaign.selection.top_n]
    
    elif campaign.selection.method == "top_k":
        # Same as score_based (alias)
        selected = scored_shops[:campaign.selection.top_n]
    
    elif campaign.selection.method == "random_sample":
        # Random sample from qualified shops
        if rng is None:
            rng = Random()
        
        if len(scored_shops) <= campaign.selection.top_n:
            selected = scored_shops
        else:
            selected = rng.sample(scored_shops, campaign.selection.top_n)
            # Re-sort by score after random selection
            selected.sort(key=lambda x: x[1], reverse=True)
    
    else:
        raise ValueError(f"Unknown selection method: {campaign.selection.method}")
    
    return selected


def _apply_shop_filters(shops: List[Shop], filters: Dict[str, Any]) -> List[Shop]:
    """
    Apply hard filters to shops.
    
    Args:
        shops: List of shops to filter
        filters: Filter dictionary (area, price_band, service_style, etc.)
    
    Returns:
        Filtered list of shops
    """
    filtered = shops
    
    # Filter by area
    if "area" in filters and filters["area"]:
        area_list = filters["area"]
        if isinstance(area_list, list) and len(area_list) > 0:
            filtered = [s for s in filtered if s.area in area_list]
    
    # Filter by price_band
    if "price_band" in filters and filters["price_band"]:
        price_list = filters["price_band"]
        if isinstance(price_list, list) and len(price_list) > 0:
            filtered = [s for s in filtered if s.price_band in price_list]
    
    # Filter by service_style
    if "service_style" in filters and filters["service_style"]:
        style_list = filters["service_style"]
        if isinstance(style_list, list) and len(style_list) > 0:
            filtered = [s for s in filtered if s.service_style in style_list]
    
    return filtered


def select_items_for_campaign(
    campaign: CampaignConfig,
    shops: List[Shop],
    selected_shops: Optional[List[Tuple[Shop, float]]] = None,
    persona: Persona = None,
    rng: Optional[Random] = None
) -> List[Tuple[MenuItem, Shop, float]]:
    """
    Select menu items for a campaign.
    
    For shop_promotion campaigns, returns signature dishes from selected shops.
    For item_promotion campaigns, scores items across all shops.
    For mixed campaigns, uses item_selection config.
    
    Args:
        campaign: Campaign configuration
        shops: List of all available shops
        selected_shops: Pre-selected shops (for mixed campaigns)
        persona: Persona to score against (optional for item scoring)
        rng: Optional random number generator
    
    Returns:
        List of tuples (MenuItem, Shop, score) sorted by score (descending)
    """
    if campaign.campaign_type == "shop_promotion":
        # For shop promotions, select signature dishes from selected shops
        if selected_shops is None:
            selected_shops = select_shops_for_campaign(campaign, shops, persona, rng)
        
        items: List[Tuple[MenuItem, Shop, float]] = []
        for shop, shop_score in selected_shops:
            # Find signature dish
            signature_name = shop.signature_dish
            if signature_name and shop.menu:
                for item in shop.menu:
                    if item.name == signature_name or item.id == signature_name:
                        # Use shop score as item score
                        items.append((item, shop, shop_score))
                        break
        
        return items
    
    elif campaign.campaign_type == "item_promotion":
        # Score items across all shops
        all_items: List[Tuple[MenuItem, Shop, float]] = []
        
        for shop in shops:
            # Apply shop filters first
            if not _shop_passes_filters(shop, campaign.selection.filters):
                continue
            
            for item in shop.menu:
                # Apply item filters
                if not _item_passes_filters(item, shop, campaign.selection.filters):
                    continue
                
                # Score item (use shop score as base)
                if persona:
                    item_score = score_shop_for_persona(persona, shop)
                else:
                    item_score = 50.0  # Default score
                
                # Boost for signature dishes
                if item.is_unique or (shop.signature_dish and item.name == shop.signature_dish):
                    item_score += 10.0
                
                all_items.append((item, shop, item_score))
        
        # Sort and select top_n
        all_items.sort(key=lambda x: x[2], reverse=True)
        return all_items[:campaign.selection.top_n]
    
    elif campaign.campaign_type == "mixed":
        # Use item_selection config
        if campaign.item_selection is None:
            return []
        
        if selected_shops is None:
            selected_shops = select_shops_for_campaign(campaign, shops, persona, rng)
        
        items: List[Tuple[MenuItem, Shop, float]] = []
        for shop, shop_score in selected_shops:
            shop_items = []
            
            for item in shop.menu:
                # Apply item filters
                if campaign.item_selection.prefer_signature:
                    if not (item.is_unique or (shop.signature_dish and item.name == shop.signature_dish)):
                        continue
                
                # Score item
                item_score = shop_score
                if item.is_unique or (shop.signature_dish and item.name == shop.signature_dish):
                    item_score += 10.0
                
                if item_score >= campaign.item_selection.min_item_score:
                    shop_items.append((item, shop, item_score))
            
            # Sort and take top items_per_shop
            shop_items.sort(key=lambda x: x[2], reverse=True)
            items.extend(shop_items[:campaign.item_selection.items_per_shop])
        
        # Sort all items by score
        items.sort(key=lambda x: x[2], reverse=True)
        return items
    
    else:
        raise ValueError(f"Unknown campaign_type: {campaign.campaign_type}")


def _shop_passes_filters(shop: Shop, filters: Dict[str, Any]) -> bool:
    """Check if shop passes filters."""
    if "area" in filters and filters["area"]:
        if shop.area not in filters["area"]:
            return False
    
    if "price_band" in filters and filters["price_band"]:
        if shop.price_band not in filters["price_band"]:
            return False
    
    if "service_style" in filters and filters["service_style"]:
        if shop.service_style not in filters["service_style"]:
            return False
    
    return True


def _item_passes_filters(item: MenuItem, shop: Shop, filters: Dict[str, Any]) -> bool:
    """Check if item passes filters."""
    # Filter by signature_dish_only
    if filters.get("signature_dish_only", False):
        if not (item.is_unique or (shop.signature_dish and item.name == shop.signature_dish)):
            return False
    
    # Filter by price_range
    if "price_range" in filters and filters["price_range"]:
        # Map price_range to price_band
        price_band_map = {"$": "$", "$$": "$$", "$$$": "$$$"}
        item_price_band = price_band_map.get(item.price_range, "")
        if item_price_band and item_price_band not in filters["price_range"]:
            return False
    
    return True
