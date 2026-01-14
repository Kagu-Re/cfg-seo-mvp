"""
Structured data (JSON-LD) generator for SEO optimization.

Generates LocalBusiness, Restaurant, and other schema.org structured data
for shop detail pages with CRITICAL synthetic data indicators.
"""
from __future__ import annotations
from typing import Dict, Any, Optional, List
import json


def generate_localbusiness_schema(
    shop: Dict[str, Any],
    city: str,
    base_url: str,
    persona_id: Optional[str] = None,
    reviews: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Generate LocalBusiness JSON-LD schema for a shop.
    
    **CRITICAL**: Includes synthetic data indicator to prevent misleading search engines.
    
    Args:
        shop: Shop dictionary with name, area, price_band, etc.
        city: City name
        base_url: Base URL for the site
        persona_id: Persona ID for URL construction (optional)
        reviews: List of review dictionaries (optional)
    
    Returns:
        JSON-LD schema dictionary
    """
    shop_name = shop.get("name", "Noodle Shop")
    area = shop.get("area", "")
    price_band = shop.get("price_band", "")
    
    # Build address
    address_parts = []
    if area:
        address_parts.append(area)
    if city:
        address_parts.append(city)
    # Note: No real street address (synthetic data)
    
    # Build schema
    schema = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": shop_name,
        "description": f"Synthetic noodle shop data for testing. {shop_name} in {', '.join(address_parts) if address_parts else city}.",
        "demo": True,  # CRITICAL: Synthetic data indicator
        "syntheticContent": True,  # Additional indicator
        "note": "This is synthetic/demo content for testing purposes only. Not a real business.",
    }
    
    # Add address if we have location info
    if address_parts:
        schema["address"] = {
            "@type": "PostalAddress",
            "addressLocality": area if area else city,
            "addressRegion": city,  # Using city as region for synthetic data
            "addressCountry": "TH",  # Thailand
        }
    
    # Add price range if available
    if price_band:
        # Map price bands to schema.org price ranges
        price_mapping = {
            "Budget": "$",
            "Mid-range": "$$",
            "Premium": "$$$",
        }
        schema["priceRange"] = price_mapping.get(price_band, price_band)
    
    # Add aggregate rating if reviews exist
    if reviews and len(reviews) > 0:
        ratings = [r.get("rating", 0) for r in reviews if r.get("rating")]
        if ratings:
            avg_rating = sum(ratings) / len(ratings)
            review_count = len(reviews)
            schema["aggregateRating"] = {
                "@type": "AggregateRating",
                "ratingValue": round(avg_rating, 1),
                "reviewCount": review_count,
                "bestRating": 5,
                "worstRating": 1,
            }
    
    # Add URL if we can construct it
    if persona_id:
        from src.seo.urls import shop_detail_url
        shop_id = shop.get("place_id", "").lower()
        if shop_id:
            schema["url"] = f"{base_url.rstrip('/')}{shop_detail_url(persona_id, shop_id)}"
    
    # Add cuisine type (always "Noodle Shop" for this project)
    schema["servesCuisine"] = "Thai Noodles"
    
    return schema


def generate_restaurant_schema(
    shop: Dict[str, Any],
    city: str,
    base_url: str,
    menu_items: Optional[List[Dict[str, Any]]] = None,
    persona_id: Optional[str] = None,
    reviews: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Generate Restaurant/FoodEstablishment JSON-LD schema.
    
    **CRITICAL**: Includes synthetic data indicator.
    
    Args:
        shop: Shop dictionary
        city: City name
        base_url: Base URL
        menu_items: List of menu item dictionaries (optional)
        persona_id: Persona ID (optional)
        reviews: List of review dictionaries (optional)
    
    Returns:
        JSON-LD schema dictionary
    """
    # Start with LocalBusiness schema
    schema = generate_localbusiness_schema(shop, city, base_url, persona_id, reviews)
    
    # Change type to Restaurant
    schema["@type"] = "Restaurant"
    
    # Add menu items if available
    if menu_items:
        menu_schema_items = []
        for item in menu_items[:10]:  # Limit to 10 items
            item_name = item.get("name", "")
            item_desc = item.get("description", "")
            item_price = item.get("price", "")
            
            menu_item = {
                "@type": "MenuItem",
                "name": item_name,
            }
            
            if item_desc:
                menu_item["description"] = item_desc
            
            if item_price:
                # Try to extract numeric price
                try:
                    # Remove currency symbols and extract number
                    price_str = item_price.replace("฿", "").replace("$", "").strip()
                    price_num = float(price_str.split()[0]) if price_str.split() else None
                    if price_num:
                        menu_item["offers"] = {
                            "@type": "Offer",
                            "price": str(price_num),
                            "priceCurrency": "THB",
                        }
                except (ValueError, IndexError):
                    pass
            
            menu_schema_items.append(menu_item)
        
        if menu_schema_items:
            schema["hasMenu"] = {
                "@type": "Menu",
                "hasMenuItem": menu_schema_items,
            }
    
    # Add signature dish if available
    signature_dish = shop.get("signature_dish")
    if signature_dish:
        schema["signatureDish"] = {
            "@type": "MenuItem",
            "name": signature_dish,
        }
    
    return schema


def generate_breadcrumb_schema(
    breadcrumbs: List[Dict[str, str]],
    base_url: str,
) -> Dict[str, Any]:
    """
    Generate BreadcrumbList JSON-LD schema.
    
    Args:
        breadcrumbs: List of breadcrumb items, each with "name" and "url"
        base_url: Base URL for the site
    
    Returns:
        JSON-LD schema dictionary
    """
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [],
    }
    
    for idx, crumb in enumerate(breadcrumbs, start=1):
        item = {
            "@type": "ListItem",
            "position": idx,
            "name": crumb.get("name", ""),
        }
        
        url = crumb.get("url", "")
        if url:
            if not url.startswith("http"):
                url = f"{base_url.rstrip('/')}{url}"
            item["item"] = url
        
        schema["itemListElement"].append(item)
    
    return schema
