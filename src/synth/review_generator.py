"""
Generate unique reviews for shops and menu items.
"""
from __future__ import annotations
from typing import List, Dict, Optional, Tuple, Any
from random import Random
from datetime import datetime, timedelta
from src.schema.models import Review, User, Shop, MenuItem


def generate_review_text(
    rng: Random,
    target_type: str,
    rating: int,
    shop: Optional[Shop] = None,
    menu_item: Optional[MenuItem] = None,
    user: Optional[User] = None
) -> Tuple[str, Optional[str]]:
    """
    Generate unique review text based on rating and context.
    
    Returns:
        Tuple of (review_text, review_title)
    """
    # Base templates by rating
    if rating == 5:
        templates = [
            "Absolutely fantastic! {detail} Highly recommend.",
            "Best {target} I've tried. {detail} Will definitely come back.",
            "Outstanding quality. {detail} Worth every baht.",
            "Perfect {target}. {detail} Exceeded all expectations.",
            "Exceptional experience. {detail} Can't wait to return.",
        ]
    elif rating == 4:
        templates = [
            "Really good {target}. {detail} Solid choice.",
            "Great experience overall. {detail} Minor issues but still excellent.",
            "Very satisfied. {detail} Would recommend.",
            "Good quality {target}. {detail} Worth trying.",
            "Enjoyed it. {detail} Good value for money.",
        ]
    elif rating == 3:
        templates = [
            "Decent {target}. {detail} Nothing special but okay.",
            "Average experience. {detail} Could be better.",
            "Okay, but not great. {detail} Might try again.",
            "Mediocre {target}. {detail} Room for improvement.",
            "It's fine. {detail} Not bad, not great.",
        ]
    elif rating == 2:
        templates = [
            "Disappointing. {detail} Expected better.",
            "Below average. {detail} Not worth the price.",
            "Not great. {detail} Wouldn't recommend.",
            "Poor quality. {detail} Needs improvement.",
            "Underwhelming. {detail} Left much to be desired.",
        ]
    else:  # rating == 1
        templates = [
            "Very poor experience. {detail} Would not return.",
            "Terrible quality. {detail} Complete waste of money.",
            "Awful. {detail} Avoid if possible.",
            "Extremely disappointing. {detail} Worst {target} I've had.",
            "Bad experience. {target} {detail} Not recommended.",
        ]
    
    # Generate detail based on target type
    if target_type == "shop":
        detail_templates = [
            f"The {shop.area} location is convenient.",
            f"Service was {_get_service_desc(rng, shop)}.",
            f"Atmosphere is {_get_atmosphere_desc(rng, shop)}.",
            f"Price point ({shop.price_band}) is reasonable.",
            f"The {shop.service_style} service style works well.",
        ]
        if shop.signature_dish:
            detail_templates.append(f"The {shop.signature_dish} is a standout.")
        detail = rng.choice(detail_templates)
        target = "noodle shop"
        
    else:  # menu_item
        detail_templates = [
            f"The {menu_item.protein.replace('_', ' ')} is well-prepared.",
            f"{menu_item.broth.replace('_', ' ').title()} broth is flavorful.",
            f"The {menu_item.noodle.replace('_', ' ')} texture is good.",
            f"Good balance of flavors.",
            f"Portion size is appropriate.",
        ]
        if menu_item.is_unique:
            detail_templates.append("Unique take on a classic dish.")
        detail = rng.choice(detail_templates)
        target = menu_item.name.lower()
    
    # Add user-specific detail if available
    if user and user.total_reviews > 10:
        detail += " As someone who's tried many places, this stands out."
    elif user and user.total_reviews < 3:
        detail += " First time trying this type, but I enjoyed it."
    
    # Select template and format
    template = rng.choice(templates)
    review_text = template.format(target=target, detail=detail)
    
    # Generate title (optional, shorter)
    title_templates = [
        f"{rating} stars - {detail.split('.')[0]}",
        f"Good {target}" if rating >= 4 else f"Okay {target}" if rating == 3 else f"Not great",
        f"Worth a try" if rating >= 4 else f"Skip it" if rating <= 2 else f"Average",
    ]
    title = rng.choice(title_templates) if rng.random() > 0.3 else None
    
    return review_text, title


def _get_service_desc(rng: Random, shop: Shop) -> str:
    """Get service description based on shop traits."""
    if shop.service_style == "counter":
        return rng.choice(["fast", "efficient", "quick", "streamlined"])
    else:
        return rng.choice(["attentive", "friendly", "professional", "helpful"])


def _get_atmosphere_desc(rng: Random, shop: Shop) -> str:
    """Get atmosphere description based on shop traits."""
    return rng.choice(["cozy", "casual", "authentic", "welcoming", "relaxed"])


def generate_rating(
    rng: Random,
    shop: Optional[Shop] = None,
    menu_item: Optional[MenuItem] = None,
    base_quality: float = 0.5
) -> int:
    """
    Generate a rating (1-5) based on shop/menu item quality.
    
    Args:
        rng: Random generator
        shop: Shop object (optional)
        menu_item: MenuItem object (optional)
        base_quality: Base quality score (0.0-1.0)
    
    Returns:
        Rating from 1 to 5
    """
    # Adjust base quality based on shop traits
    if shop:
        # Higher price bands tend to have higher ratings
        price_multiplier = {"$": 0.85, "$$": 1.0, "$$$": 1.15}.get(shop.price_band, 1.0)
        base_quality *= price_multiplier
    
    # Add some randomness
    quality = base_quality + rng.uniform(-0.2, 0.2)
    quality = max(0.0, min(1.0, quality))
    
    # Convert to rating (1-5)
    if quality >= 0.9:
        rating = 5
    elif quality >= 0.7:
        rating = 4
    elif quality >= 0.5:
        rating = 3
    elif quality >= 0.3:
        rating = 2
    else:
        rating = 1
    
    return rating


def generate_review_date(rng: Random, base_date: str = "2026-01-12", days_back: int = 90) -> str:
    """Generate a review date within the last N days."""
    base = datetime.strptime(base_date, "%Y-%m-%d")
    days_ago = rng.randint(0, days_back)
    review_date = base - timedelta(days=days_ago)
    return review_date.strftime("%Y-%m-%d")


def generate_reviews_for_shop(
    rng: Random,
    shop: Shop,
    users: List[User],
    num_reviews: int = 5,
    base_date: str = "2026-01-12",
    use_ai: bool = False,
    persona: Optional[Any] = None,
    keyword: Optional[str] = None
) -> List[Review]:
    """
    Generate reviews for a shop.
    
    Args:
        rng: Random generator
        shop: Shop to generate reviews for
        users: List of User objects
        num_reviews: Number of reviews to generate
        base_date: Base date for review dates
    
    Returns:
        List of Review objects
    """
    reviews = []
    
    # Select users who have visited this shop (or random users)
    eligible_users = [
        u for u in users
        if shop.place_id in u.visited_shop_ids or rng.random() > 0.7
    ]
    
    if not eligible_users:
        eligible_users = users[:min(num_reviews, len(users))]
    
    selected_users = rng.sample(eligible_users, min(num_reviews, len(eligible_users)))
    
    for i, user in enumerate(selected_users):
        review_id = f"review_{shop.place_id}_{i:03d}"
        
        # Generate rating
        rating = generate_rating(rng, shop=shop)
        
        # Generate review text
        review_text, title = generate_review_text(
            rng, "shop", rating, shop=shop, user=user
        )
        
        # Generate date
        review_date = generate_review_date(rng, base_date)
        
        # Generate aspects
        aspects = {
            "taste": max(1, min(5, rating + rng.randint(-1, 1))),
            "value": max(1, min(5, rating + rng.randint(-1, 1))),
            "service": max(1, min(5, rating + rng.randint(-1, 1))),
        }
        
        # Enhance review text with AI if enabled
        if use_ai:
            try:
                from src.ai.description_enhancer import enhance_review_text_ai
                enhanced_text = enhance_review_text_ai(
                    Review(
                        review_id=review_id,
                        user_id=user.user_id,
                        username=user.username,
                        target_type="shop",
                        target_id=shop.place_id,
                        rating=rating,
                        title=title,
                        text=review_text,
                        date=review_date,
                        aspects=aspects,
                        verified=shop.place_id in user.visited_shop_ids,
                    ),
                    shop=shop,
                    persona=persona,
                    keyword=keyword,
                    fallback_text=review_text
                )
                review_text = enhanced_text
            except Exception:
                # Fall back to template text on error
                pass
        
        review = Review(
            review_id=review_id,
            user_id=user.user_id,
            username=user.username,
            target_type="shop",
            target_id=shop.place_id,
            rating=rating,
            title=title,
            text=review_text,
            date=review_date,
            aspects=aspects,
            verified=shop.place_id in user.visited_shop_ids,
        )
        
        reviews.append(review)
    
    return reviews


def generate_reviews_for_menu_item(
    rng: Random,
    menu_item: MenuItem,
    shop: Shop,
    users: List[User],
    num_reviews: int = 3,
    base_date: str = "2026-01-12",
    use_ai: bool = False,
    persona: Optional[Any] = None,
    keyword: Optional[str] = None
) -> List[Review]:
    """
    Generate reviews for a menu item.
    
    Args:
        rng: Random generator
        menu_item: MenuItem to generate reviews for
        shop: Shop that serves this menu item
        users: List of User objects
        num_reviews: Number of reviews to generate
        base_date: Base date for review dates
    
    Returns:
        List of Review objects
    """
    reviews = []
    
    # Select users who have tried this menu item (or random users)
    eligible_users = [
        u for u in users
        if menu_item.id in u.tried_menu_item_ids or rng.random() > 0.8
    ]
    
    if not eligible_users:
        eligible_users = users[:min(num_reviews, len(users))]
    
    selected_users = rng.sample(eligible_users, min(num_reviews, len(eligible_users)))
    
    for i, user in enumerate(selected_users):
        review_id = f"review_{menu_item.id}_{i:03d}"
        
        # Generate rating
        rating = generate_rating(rng, shop=shop, menu_item=menu_item)
        
        # Generate review text
        review_text, title = generate_review_text(
            rng, "menu_item", rating, shop=shop, menu_item=menu_item, user=user
        )
        
        # Generate date
        review_date = generate_review_date(rng, base_date)
        
        # Generate aspects
        aspects = {
            "taste": max(1, min(5, rating + rng.randint(-1, 1))),
            "value": max(1, min(5, rating + rng.randint(-1, 1))),
            "portion": max(1, min(5, rating + rng.randint(-1, 1))),
        }
        
        # Enhance review text with AI if enabled
        if use_ai:
            try:
                from src.ai.description_enhancer import enhance_review_text_ai
                enhanced_text = enhance_review_text_ai(
                    Review(
                        review_id=review_id,
                        user_id=user.user_id,
                        username=user.username,
                        target_type="menu_item",
                        target_id=menu_item.id,
                        rating=rating,
                        title=title,
                        text=review_text,
                        date=review_date,
                        aspects=aspects,
                        verified=menu_item.id in user.tried_menu_item_ids,
                    ),
                    shop=shop,
                    menu_item=menu_item,
                    persona=persona,
                    keyword=keyword,
                    fallback_text=review_text
                )
                review_text = enhanced_text
            except Exception:
                # Fall back to template text on error
                pass
        
        review = Review(
            review_id=review_id,
            user_id=user.user_id,
            username=user.username,
            target_type="menu_item",
            target_id=menu_item.id,
            rating=rating,
            title=title,
            text=review_text,
            date=review_date,
            aspects=aspects,
            verified=menu_item.id in user.tried_menu_item_ids,
        )
        
        reviews.append(review)
    
    return reviews
