"""
Optimization campaign generator.
Creates new campaigns based on winning keywords from traffic simulation results.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Any
from pathlib import Path
import typer
from datetime import datetime, timedelta

from src.config.loader import load_yaml
from src.config.campaign_loader import load_campaigns
from src.pipeline.generate_campaigns import _load_previous_manifest
from src.pipeline.traffic_simulator import extract_winning_keywords
from src.schema.campaign_models import (
    CampaignConfig, CampaignSelection, ABTestConfig,
    KeywordHistory, CampaignLineage
)

# Try to use enhanced CLI output
try:
    from src.cli.output import (
        print_success, print_error, print_warning, print_info,
        print_summary
    )
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False
    def print_success(msg): typer.echo(f"[OK] {msg}")
    def print_error(msg): typer.echo(f"[ERROR] {msg}")
    def print_warning(msg): typer.echo(f"[WARN] {msg}")
    def print_info(msg): typer.echo(f"[INFO] {msg}")
    def print_summary(stats): pass

app = typer.Typer(add_completion=False)


def generate_fuzzy_keyword_variations(
    winning_keywords: Dict[str, List[str]],
    keyword_map_path: str = "configs/keyword_map.yaml",
    max_variations_per_keyword: int = 5
) -> Dict[str, List[str]]:
    """
    Generate fuzzy keyword variations from winning keywords.
    
    Args:
        winning_keywords: Dict mapping persona_id -> [winning keywords]
        keyword_map_path: Path to keyword_map.yaml
        max_variations_per_keyword: Maximum variations to generate per keyword
    
    Returns:
        Dict mapping persona_id -> [optimized keywords with variations]
    """
    keyword_map = load_yaml(keyword_map_path)
    mods = keyword_map.get("keywords", {}).get("modifiers", {})
    rules = keyword_map.get("keywords", {}).get("expansion_rules", [])
    areas = mods.get("areas", [])
    time_of_day = mods.get("time_of_day", [])
    budget = mods.get("budget", [])
    constraints = mods.get("constraints", [])
    
    optimized_keywords: Dict[str, List[str]] = {}
    
    for persona_id, keywords in winning_keywords.items():
        optimized_list: List[str] = []
        
        # Include original winning keywords
        optimized_list.extend(keywords)
        
        # Generate fuzzy variations for each winning keyword
        for keyword in keywords:
            variations_generated = 0
            
            # Try to extract base keyword (remove area/time modifiers if present)
            base_keyword = keyword.lower()
            
            # Generate variations using expansion rules
            for rule in rules[:2]:  # Use first 2 rules to limit variations
                if variations_generated >= max_variations_per_keyword:
                    break
                
                # Try different area combinations
                for area in areas[:2]:  # Limit to 2 areas
                    if variations_generated >= max_variations_per_keyword:
                        break
                    
                    try:
                        variation = rule.format(
                            primary=base_keyword,
                            area=area,
                            time_of_day=(time_of_day[0] if time_of_day else ""),
                            budget=(budget[0] if budget else ""),
                            constraint=(constraints[0] if constraints else "")
                        )
                        variation = " ".join(variation.split()).strip(" ()")
                        if variation and variation not in optimized_list:
                            optimized_list.append(variation)
                            variations_generated += 1
                    except (KeyError, ValueError):
                        # Skip if rule doesn't match format
                        continue
                
                # Try time_of_day variations
                for tod in time_of_day[:2]:
                    if variations_generated >= max_variations_per_keyword:
                        break
                    
                    try:
                        variation = rule.format(
                            primary=base_keyword,
                            area=(areas[0] if areas else ""),
                            time_of_day=tod,
                            budget=(budget[0] if budget else ""),
                            constraint=(constraints[0] if constraints else "")
                        )
                        variation = " ".join(variation.split()).strip(" ()")
                        if variation and variation not in optimized_list:
                            optimized_list.append(variation)
                            variations_generated += 1
                    except (KeyError, ValueError):
                        continue
            
            # Add constraint-based variations
            for constraint in constraints[:2]:
                if variations_generated >= max_variations_per_keyword:
                    break
                
                constraint_variation = f"{base_keyword} ({constraint})"
                if constraint_variation not in optimized_list:
                    optimized_list.append(constraint_variation)
                    variations_generated += 1
        
        # De-duplicate and clean
        seen = set()
        unique_list = []
        for kw in optimized_list:
            kw_clean = " ".join(kw.split()).strip()
            kw_lower = kw_clean.lower()
            if kw_clean and kw_lower not in seen:
                seen.add(kw_lower)
                unique_list.append(kw_clean)
        
        optimized_keywords[persona_id] = unique_list
    
    return optimized_keywords


def create_optimization_campaigns(
    winning_keywords: Dict[str, List[str]],
    base_campaigns: List[CampaignConfig],
    campaigns_config_path: str = "configs/campaigns.yaml",
    manifest_path: Optional[Path] = None
) -> tuple[List[CampaignConfig], Dict[str, Dict[str, Any]]]:
    """
    Create optimization campaigns from winning keywords.
    
    Args:
        winning_keywords: Dict mapping persona_id -> [optimized keywords]
        base_campaigns: Original campaigns to use as templates
        campaigns_config_path: Path to campaigns config
        manifest_path: Optional path to manifest to extract base campaign info
    
    Returns:
        Tuple of (List of new optimization CampaignConfig objects, metadata dict with lineage info)
    """
    optimization_campaigns: List[CampaignConfig] = []
    metadata: Dict[str, Dict[str, Any]] = {}  # campaign_id -> {lineage, keyword_history}
    
    # Load manifest to get base campaign info
    base_manifest = None
    if manifest_path and manifest_path.exists():
        base_manifest = _load_previous_manifest(manifest_path)
    
    # Create a mapping of persona_id -> base campaign for reference
    persona_to_campaign: Dict[str, CampaignConfig] = {}
    persona_to_latest_entry: Dict[str, Any] = {}  # Most recent optimization entry for each persona
    
    for campaign in base_campaigns:
        if campaign.persona_id not in persona_to_campaign:
            persona_to_campaign[campaign.persona_id] = campaign
    
    # Find the most recent optimization campaign for each persona (not just base)
    if base_manifest:
        for entry in base_manifest.campaigns:
            persona_id = entry.persona_id
            # Get the most recent optimization (highest round) for this persona
            if persona_id not in persona_to_latest_entry:
                persona_to_latest_entry[persona_id] = entry
            else:
                current_entry = persona_to_latest_entry[persona_id]
                current_round = current_entry.lineage.optimization_round if current_entry.lineage else 0
                entry_round = entry.lineage.optimization_round if entry.lineage else 0
                # Keep the entry with the highest optimization round
                if entry_round > current_round:
                    persona_to_latest_entry[persona_id] = entry
    
    for persona_id, keywords in winning_keywords.items():
        if not keywords:
            continue
        
        # Get base campaign for this persona
        base_campaign = persona_to_campaign.get(persona_id)
        if not base_campaign:
            print_warning(f"No base campaign found for persona {persona_id}, skipping")
            continue
        
        # Extract original and winning keywords
        original_keyword = base_campaign.target_keyword
        winning_keyword = keywords[0] if keywords else original_keyword
        added_keywords = keywords[1:] if len(keywords) > 1 else []
        
        # Find the most recent optimization entry for this persona
        latest_entry = persona_to_latest_entry.get(persona_id)
        
        # Determine optimization round and parent
        if latest_entry and latest_entry.lineage:
            # Building on top of an existing optimization
            optimization_round = latest_entry.lineage.optimization_round + 1
            parent_campaign_id = latest_entry.campaign_id
            # Build lineage_path: use the existing path (which already includes the parent)
            # The new campaign ID will be added in generate_campaigns
            if latest_entry.lineage.lineage_path:
                # lineage_path already includes all ancestors including parent
                lineage_path = latest_entry.lineage.lineage_path.copy()
            else:
                # Fallback: construct from parent's lineage
                if latest_entry.lineage.parent_campaign_id:
                    # Walk back to build path
                    lineage_path = [latest_entry.lineage.parent_campaign_id, parent_campaign_id]
                else:
                    # Parent is base campaign
                    lineage_path = [base_campaign.id, parent_campaign_id]
        else:
            # First optimization (round 1) from base campaign
            optimization_round = 1
            parent_campaign_id = base_campaign.id
            lineage_path = [base_campaign.id]  # Will have new campaign ID added in generate_campaigns
        
        # Use the first optimized keyword as the target
        target_keyword = winning_keyword
        
        # Create optimization campaign ID
        opt_campaign_id = f"{base_campaign.id}_opt_r{optimization_round}"
        
        # Create new campaign config based on base campaign
        optimization_campaign = CampaignConfig(
            id=opt_campaign_id,
            name=f"{base_campaign.name} (Optimized R{optimization_round})",
            persona_id=persona_id,
            target_keyword=target_keyword,
            campaign_type=base_campaign.campaign_type,
            selection=CampaignSelection(
                method=base_campaign.selection.method,
                top_n=base_campaign.selection.top_n,
                min_score=base_campaign.selection.min_score,
                filters=base_campaign.selection.filters.copy()
            ),
            item_selection=base_campaign.item_selection,
            ab_test=ABTestConfig(
                enabled=True,
                variations_per_campaign=base_campaign.ab_test.variations_per_campaign + 1,
                variation_types=base_campaign.ab_test.variation_types + ["headline_focus"]
            ),
            ad_templates=base_campaign.ad_templates.copy(),
            landing_templates=base_campaign.landing_templates.copy(),
            start_date=(datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            end_date=(datetime.now() + timedelta(days=60)).strftime("%Y-%m-%d"),
            tracking_id=f"{base_campaign.tracking_id}_opt_r{optimization_round}",
            description=f"Optimization campaign based on winning keywords: {', '.join(keywords[:3])}"
        )
        
        optimization_campaigns.append(optimization_campaign)
        
        # Store metadata for lineage and keyword history
        # Note: lineage_path does NOT include the new campaign_id - get_campaign_lineage adds it automatically
        metadata[opt_campaign_id] = {
            "parent_campaign_id": parent_campaign_id,  # Use the most recent optimization as parent
            "optimization_round": optimization_round,
            "lineage_path": lineage_path,  # Path up to (but not including) the new campaign
            "original_keyword": original_keyword,
            "winning_keyword": winning_keyword,
            "added_keywords": added_keywords
        }
    
    return optimization_campaigns, metadata


@app.command()
def main(
    manifest: str = typer.Option(..., "--manifest", "-m", help="Path to campaign manifest JSON"),
    campaigns_config: str = typer.Option("configs/campaigns.yaml", "--config", "-c", help="Path to campaigns config"),
    keyword_map: str = typer.Option("configs/keyword_map.yaml", "--keyword-map", "-k", help="Path to keyword_map.yaml"),
    out: str = typer.Option("configs/campaigns_optimized.yaml", "--out", "-o", help="Output path for optimization campaigns"),
    max_variations: int = typer.Option(5, "--max-variations", help="Max fuzzy variations per keyword"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode"),
):
    """
    Generate optimization campaigns from winning keywords.
    
    This command:
    1. Loads winning keywords from traffic simulation results
    2. Generates fuzzy keyword variations
    3. Creates new optimization campaigns
    4. Saves them to a new config file
    
    Examples:
        # Generate optimization campaigns
        python -m src.pipeline.optimize_campaigns --manifest output/campaigns/campaign_manifest.json
        
        # Custom output path
        python -m src.pipeline.optimize_campaigns --manifest output/campaigns/campaign_manifest.json --out configs/optimized.yaml
    """
    manifest_path = Path(manifest)
    if not manifest_path.exists():
        if not quiet:
            print_error(f"Manifest file not found: {manifest}")
        raise typer.Exit(code=1)
    
    # Load manifest
    if not quiet:
        print_info(f"Loading manifest: {manifest_path}")
    
    campaign_manifest = _load_previous_manifest(manifest_path)
    if not campaign_manifest:
        if not quiet:
            print_error(f"Could not load manifest from {manifest_path}")
        raise typer.Exit(code=1)
    
    # Extract winners (use ad-landing pair if available, fallback to legacy winner_variation_id)
    winners: Dict[str, Dict[str, str]] = {}
    for entry in campaign_manifest.campaigns:
        if entry.winner_ad_variation_id and entry.winner_landing_variation_id:
            winners[entry.campaign_id] = {
                'ad_variation_id': entry.winner_ad_variation_id,
                'landing_variation_id': entry.winner_landing_variation_id
            }
        elif entry.winner_variation_id:
            # Legacy: single winner ID (treat as landing page)
            winners[entry.campaign_id] = {
                'ad_variation_id': entry.winner_variation_id.replace('landing_', 'ad_') if entry.winner_variation_id.startswith('landing_') else entry.winner_variation_id,
                'landing_variation_id': entry.winner_variation_id
            }
    
    if not winners:
        if not quiet:
            print_warning("No winners found in manifest. Run traffic simulation first.")
        raise typer.Exit(code=0)
    
    # Extract winning keywords
    if not quiet:
        print_info("Extracting winning keywords...")
    
    winning_keywords = extract_winning_keywords(campaign_manifest, winners, campaigns_config)
    
    if not winning_keywords:
        if not quiet:
            print_warning("No winning keywords extracted")
        raise typer.Exit(code=0)
    
    if not quiet:
        total_keywords = sum(len(kw) for kw in winning_keywords.values())
        print_success(f"Extracted {total_keywords} winning keywords for {len(winning_keywords)} personas")
        for persona_id, keywords in winning_keywords.items():
            print_info(f"  {persona_id}: {keywords}")
    
    # Generate fuzzy variations
    if not quiet:
        print_info("Generating fuzzy keyword variations...")
    
    optimized_keywords = generate_fuzzy_keyword_variations(
        winning_keywords,
        keyword_map,
        max_variations_per_keyword=max_variations
    )
    
    if not quiet:
        total_optimized = sum(len(kw) for kw in optimized_keywords.values())
        print_success(f"Generated {total_optimized} optimized keywords")
        for persona_id, keywords in optimized_keywords.items():
            print_info(f"  {persona_id}: {len(keywords)} keywords (showing first 3: {keywords[:3]})")
    
    # Load base campaigns
    if not quiet:
        print_info(f"Loading base campaigns from {campaigns_config}")
    
    base_campaigns = load_campaigns(campaigns_config)
    
    # Create optimization campaigns
    if not quiet:
        print_info("Creating optimization campaigns...")
    
    opt_campaigns, opt_metadata = create_optimization_campaigns(
        optimized_keywords,
        base_campaigns,
        campaigns_config,
        manifest_path
    )
    
    if not opt_campaigns:
        if not quiet:
            print_warning("No optimization campaigns created")
        raise typer.Exit(code=0)
    
    if not quiet:
        print_success(f"Created {len(opt_campaigns)} optimization campaigns")
        for campaign in opt_campaigns:
            print_info(f"  {campaign.id}: {campaign.name} (keyword: {campaign.target_keyword})")
    
    # Save to YAML
    output_path = Path(out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Convert to dict for YAML output
    campaigns_dict = {
        "campaigns": [campaign.model_dump(mode="json") for campaign in opt_campaigns],
        "_metadata": {
            "optimization_metadata": opt_metadata,
            "generated_at": datetime.now().isoformat(),
            "source_manifest": str(manifest_path)
        }
    }
    
    import yaml
    with output_path.open('w', encoding='utf-8') as f:
        yaml.dump(campaigns_dict, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    
    if not quiet:
        print_success(f"Optimization campaigns saved to: {output_path}")
        print_info(f"Next step: Generate campaigns using: python -m src.pipeline.generate_campaigns --config {out} --out output")
    
    if not quiet and CLI_ENHANCED:
        print_summary({
            "winning_keywords": sum(len(kw) for kw in winning_keywords.values()),
            "optimized_keywords": sum(len(kw) for kw in optimized_keywords.values()),
            "optimization_campaigns": len(opt_campaigns)
        })


if __name__ == "__main__":
    app()
