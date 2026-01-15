"""
CLI command for running traffic simulation on campaigns.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Optional
import typer

from src.config.loader import load_yaml
from src.pipeline.traffic_simulator import (
    simulate_traffic,
    determine_winners,
    extract_winning_keywords,
    update_manifest_with_winners
)
from src.pipeline.generate_campaigns import _load_previous_manifest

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


@app.command()
def main(
    manifest: str = typer.Option(..., "--manifest", "-m", help="Path to campaign manifest JSON"),
    config: str = typer.Option("configs/site.yaml", "--config", "-c", help="Path to site config file"),
    out: Optional[str] = typer.Option(None, "--out", "-o", help="Output directory (default: same as manifest)"),
    seed: Optional[int] = typer.Option(None, "--seed", "-s", help="Random seed (default: from config)"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode (suppress non-error output)"),
):
    """
    Simulate traffic for campaign variations and determine winners.
    
    This command:
    1. Loads campaign manifest
    2. Simulates traffic (impressions, clicks, conversions)
    3. Determines winners based on total_clicks (ad_clicks + cta_clicks)
    4. Updates manifest with metrics and winner flags
    5. Extracts winning keywords for next generation
    
    Examples:
        # Run simulation on default manifest
        python -m src.pipeline.simulate_traffic --manifest output/campaigns/campaign_manifest.json
        
        # Run with custom config
        python -m src.pipeline.simulate_traffic --manifest output/campaigns/campaign_manifest.json --config configs/site.yaml
        
        # Run with custom seed
        python -m src.pipeline.simulate_traffic --manifest output/campaigns/campaign_manifest.json --seed 42
    """
    manifest_path = Path(manifest)
    if not manifest_path.exists():
        if not quiet:
            print_error(f"Manifest file not found: {manifest}")
        raise typer.Exit(code=1)
    
    # Load site config
    site_cfg = load_yaml(config)
    traffic_config = site_cfg.get("traffic_simulation", {})
    
    if not traffic_config.get("enabled", True):
        if not quiet:
            print_warning("Traffic simulation is disabled in config")
        raise typer.Exit(code=0)
    
    # Get seed
    if seed is None:
        seed = site_cfg.get("site", {}).get("seed", 1337)
    
    # Load manifest
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Loading manifest: {manifest_path}")
        else:
            typer.echo(f"Loading manifest: {manifest_path}")
    
    campaign_manifest = _load_previous_manifest(manifest_path)
    if not campaign_manifest:
        if not quiet:
            print_error(f"Could not load manifest from {manifest_path}")
        raise typer.Exit(code=1)
    
    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Loaded {len(campaign_manifest.campaigns)} campaigns")
        else:
            typer.echo(f"Loaded {len(campaign_manifest.campaigns)} campaigns")
    
    # Run traffic simulation
    if not quiet:
        if CLI_ENHANCED:
            print_info("Running traffic simulation...")
        else:
            typer.echo("Running traffic simulation...")
    
    metrics = simulate_traffic(campaign_manifest, traffic_config, seed=seed)
    
    if not quiet:
        total_variations = len(metrics)
        total_impressions = sum(m.get("impressions", 0) for m in metrics.values())
        total_clicks = sum(m.get("total_clicks", 0) for m in metrics.values())
        if CLI_ENHANCED:
            print_success(f"Simulated traffic for {total_variations} variations")
            print_info(f"Total impressions: {total_impressions:,.0f}")
            print_info(f"Total clicks: {total_clicks:,.0f}")
        else:
            typer.echo(f"Simulated traffic for {total_variations} variations")
            typer.echo(f"Total impressions: {total_impressions:,.0f}, Total clicks: {total_clicks:,.0f}")
    
    # Determine winners
    if not quiet:
        if CLI_ENHANCED:
            print_info("Determining winners...")
        else:
            typer.echo("Determining winners...")
    
    winners = determine_winners(metrics, campaign_manifest, traffic_config)
    
    if not quiet:
        if CLI_ENHANCED:
            print_success(f"Determined {len(winners)} winning ad-landing pairs")
            for campaign_id, winner_info in winners.items():
                ad_id = winner_info.get('ad_variation_id', 'N/A')
                landing_id = winner_info.get('landing_variation_id', 'N/A')
                score = winner_info.get('combined_score', 0)
                ad_metrics = metrics.get(ad_id, {})
                landing_metrics = metrics.get(landing_id, {})
                total_clicks = ad_metrics.get("ad_clicks", 0) + landing_metrics.get("cta_clicks", 0)
                print_info(f"  {campaign_id}: Ad={ad_id}, Landing={landing_id} (Score: {score:.2f}, Clicks: {total_clicks:.0f})")
        else:
            typer.echo(f"Determined {len(winners)} winning ad-landing pairs")
            for campaign_id, winner_info in winners.items():
                ad_id = winner_info.get('ad_variation_id', 'N/A')
                landing_id = winner_info.get('landing_variation_id', 'N/A')
                score = winner_info.get('combined_score', 0)
                ad_metrics = metrics.get(ad_id, {})
                landing_metrics = metrics.get(landing_id, {})
                total_clicks = ad_metrics.get("ad_clicks", 0) + landing_metrics.get("cta_clicks", 0)
                typer.echo(f"  {campaign_id}: Ad={ad_id}, Landing={landing_id} (Score: {score:.2f}, Clicks: {total_clicks:.0f})")
    
    # Extract winning keywords
    if not quiet:
        if CLI_ENHANCED:
            print_info("Extracting winning keywords...")
        else:
            typer.echo("Extracting winning keywords...")
    
    campaigns_config_path = "configs/campaigns.yaml"  # Could be made configurable
    winning_keywords = extract_winning_keywords(campaign_manifest, winners, campaigns_config_path)
    
    if not quiet:
        total_keywords = sum(len(kw) for kw in winning_keywords.values())
        if CLI_ENHANCED:
            print_success(f"Extracted {total_keywords} winning keywords for {len(winning_keywords)} personas")
            for persona_id, keywords in winning_keywords.items():
                print_info(f"  {persona_id}: {len(keywords)} keywords")
        else:
            typer.echo(f"Extracted {total_keywords} winning keywords for {len(winning_keywords)} personas")
    
    # Update manifest with winners
    if not quiet:
        if CLI_ENHANCED:
            print_info("Updating manifest with winners...")
        else:
            typer.echo("Updating manifest with winners...")
    
    # Determine output path
    if out:
        out_path = Path(out) / "campaigns" / "campaign_manifest.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        out_path = manifest_path
    
    updated_manifest = update_manifest_with_winners(
        campaign_manifest,
        metrics,
        winners,
        out_path
    )
    
    # Log traffic simulation and winners to audit log
    try:
        from src.admin.audit import get_audit_logger
        audit_logger = get_audit_logger()
        audit_logger.log_traffic_simulation(
            manifest_path=str(manifest_path),
            winners_count=len(winners),
            total_variations=len(metrics),
            metadata={
                'total_impressions': sum(m.get("impressions", 0) for m in metrics.values()),
                'total_clicks': sum(m.get("total_clicks", 0) for m in metrics.values())
            }
        )
        
        # Log each winner determination
        for campaign_id, winner_info in winners.items():
            ad_id = winner_info.get('ad_variation_id')
            landing_id = winner_info.get('landing_variation_id')
            ad_metrics = metrics.get(ad_id, {}) if ad_id else {}
            landing_metrics = metrics.get(landing_id, {}) if landing_id else {}
            combined_metrics = {
                **ad_metrics,
                **{f'landing_{k}': v for k, v in landing_metrics.items()},
                'combined_score': winner_info.get('combined_score', 0)
            }
            audit_logger.log_winner_determination(
                campaign_id=campaign_id,
                winner_variation_id=f"{ad_id}+{landing_id}",  # Combined ID for logging
                metrics=combined_metrics
            )
        
        # Log keyword promotion
        for persona_id, keywords in winning_keywords.items():
            if keywords:
                audit_logger.log_keyword_promotion(
                    persona_id=persona_id,
                    keywords=keywords
                )
    except Exception:
        pass  # Don't fail if audit logging fails
    
    if not quiet:
        if CLI_ENHANCED:
            print_success(f"Manifest updated: {out_path}")
        else:
            typer.echo(f"Manifest updated: {out_path}")
    
    # Print summary
    if not quiet:
        if CLI_ENHANCED:
            print_summary({
                "campaigns": len(campaign_manifest.campaigns),
                "variations": len(metrics),
                "winners": len(winners),
                "winning_keywords": total_keywords,
            })
        else:
            typer.echo("\n=== Simulation Summary ===")
            typer.echo(f"Campaigns: {len(campaign_manifest.campaigns)}")
            typer.echo(f"Variations: {len(metrics)}")
            typer.echo(f"Winners: {len(winners)}")
            typer.echo(f"Winning keywords: {total_keywords}")


if __name__ == "__main__":
    app()
