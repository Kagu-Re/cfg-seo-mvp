"""
Campaign archiving CLI command.
Allows archiving old campaigns for lineage tracking and audit purposes.
"""
from __future__ import annotations
from pathlib import Path
from typing import List, Optional
import typer
from datetime import datetime
import json

from src.pipeline.generate_campaigns import _load_previous_manifest
from src.schema.campaign_models import CampaignManifest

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
def archive(
    manifest: str = typer.Option(..., "--manifest", "-m", help="Path to campaign manifest JSON"),
    campaign_ids: Optional[str] = typer.Option(None, "--campaigns", "-c", help="Comma-separated campaign IDs to archive"),
    all_old: bool = typer.Option(False, "--all-old", help="Archive all campaigns that have been optimized (have children)"),
    reason: Optional[str] = typer.Option(None, "--reason", "-r", help="Reason for archiving"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show what would be archived without actually archiving"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode"),
):
    """
    Archive campaigns in the manifest.
    
    Examples:
        # Archive specific campaigns
        python -m src.pipeline.archive_campaigns --manifest output/campaigns/campaign_manifest.json --campaigns campaign1,campaign2
        
        # Archive all campaigns that have been optimized
        python -m src.pipeline.archive_campaigns --manifest output/campaigns/campaign_manifest.json --all-old
        
        # Archive with reason
        python -m src.pipeline.archive_campaigns --manifest output/campaigns/campaign_manifest.json --campaigns campaign1 --reason "Replaced by optimization"
    """
    manifest_path = Path(manifest)
    if not manifest_path.exists():
        if not quiet:
            print_error(f"Manifest file not found: {manifest}")
        raise typer.Exit(code=1)
    
    # Load manifest
    manifest_obj = _load_previous_manifest(manifest_path)
    if not manifest_obj:
        if not quiet:
            print_error(f"Could not load manifest from {manifest_path}")
        raise typer.Exit(code=1)
    
    # Determine which campaigns to archive
    campaigns_to_archive: List[str] = []
    
    if campaign_ids:
        # Archive specific campaigns
        campaigns_to_archive = [cid.strip() for cid in campaign_ids.split(",")]
    elif all_old:
        # Archive all campaigns that have been optimized (have children)
        for entry in manifest_obj.campaigns:
            if entry.is_archived:
                continue
            
            # Check if this campaign has children (other campaigns with this as parent)
            has_children = any(
                e.lineage and e.lineage.parent_campaign_id == entry.campaign_id
                for e in manifest_obj.campaigns
                if e.campaign_id != entry.campaign_id
            )
            
            if has_children:
                campaigns_to_archive.append(entry.campaign_id)
    else:
        if not quiet:
            print_error("Must specify either --campaigns or --all-old")
        raise typer.Exit(code=1)
    
    if not campaigns_to_archive:
        if not quiet:
            print_warning("No campaigns to archive")
        raise typer.Exit(code=0)
    
    # Validate campaigns exist and are not already archived
    archived_count = 0
    skipped_count = 0
    
    for campaign_id in campaigns_to_archive:
        entry = next((e for e in manifest_obj.campaigns if e.campaign_id == campaign_id), None)
        
        if not entry:
            if not quiet:
                print_warning(f"Campaign '{campaign_id}' not found in manifest")
            skipped_count += 1
            continue
        
        if entry.is_archived:
            if not quiet:
                print_warning(f"Campaign '{campaign_id}' is already archived")
            skipped_count += 1
            continue
        
        if not dry_run:
            entry.is_archived = True
            entry.archived_at = datetime.now().isoformat()
            entry.archive_reason = reason or "Manual archive"
        
        archived_count += 1
        
        if not quiet:
            status = "[DRY RUN] Would archive" if dry_run else "Archiving"
            print_info(f"{status}: {entry.campaign_name} ({campaign_id})")
    
    if dry_run:
        if not quiet:
            print_info(f"\n[DRY RUN] Would archive {archived_count} campaign(s), skipped {skipped_count}")
        raise typer.Exit(code=0)
    
    # Save updated manifest
    if archived_count > 0:
        manifest_path.write_text(
            json.dumps(manifest_obj.model_dump(mode="json"), indent=2),
            encoding="utf-8"
        )
        
        if not quiet:
            print_success(f"Archived {archived_count} campaign(s)")
            print_info(f"Manifest updated: {manifest_path}")
    
    if skipped_count > 0 and not quiet:
        print_warning(f"Skipped {skipped_count} campaign(s)")


@app.command()
def list_archived(
    manifest: str = typer.Option(..., "--manifest", "-m", help="Path to campaign manifest JSON"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode"),
):
    """
    List archived campaigns.
    
    Examples:
        python -m src.pipeline.archive_campaigns list-archived --manifest output/campaigns/campaign_manifest.json
    """
    manifest_path = Path(manifest)
    if not manifest_path.exists():
        if not quiet:
            print_error(f"Manifest file not found: {manifest}")
        raise typer.Exit(code=1)
    
    manifest_obj = _load_previous_manifest(manifest_path)
    if not manifest_obj:
        if not quiet:
            print_error(f"Could not load manifest from {manifest_path}")
        raise typer.Exit(code=1)
    
    archived = manifest_obj.get_archived_campaigns()
    
    if not archived:
        if not quiet:
            print_info("No archived campaigns found")
        raise typer.Exit(code=0)
    
    if not quiet:
        print_info(f"Found {len(archived)} archived campaign(s):\n")
        for entry in archived:
            print_info(f"  {entry.campaign_name} ({entry.campaign_id})")
            print_info(f"    Archived: {entry.archived_at}")
            if entry.archive_reason:
                print_info(f"    Reason: {entry.archive_reason}")
            print_info("")


@app.command()
def restore(
    manifest: str = typer.Option(..., "--manifest", "-m", help="Path to campaign manifest JSON"),
    campaign_ids: str = typer.Option(..., "--campaigns", "-c", help="Comma-separated campaign IDs to restore"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Quiet mode"),
):
    """
    Restore archived campaigns.
    
    Examples:
        python -m src.pipeline.archive_campaigns restore --manifest output/campaigns/campaign_manifest.json --campaigns campaign1,campaign2
    """
    manifest_path = Path(manifest)
    if not manifest_path.exists():
        if not quiet:
            print_error(f"Manifest file not found: {manifest}")
        raise typer.Exit(code=1)
    
    manifest_obj = _load_previous_manifest(manifest_path)
    if not manifest_obj:
        if not quiet:
            print_error(f"Could not load manifest from {manifest_path}")
        raise typer.Exit(code=1)
    
    campaigns_to_restore = [cid.strip() for cid in campaign_ids.split(",")]
    restored_count = 0
    
    for campaign_id in campaigns_to_restore:
        entry = next((e for e in manifest_obj.campaigns if e.campaign_id == campaign_id), None)
        
        if not entry:
            if not quiet:
                print_warning(f"Campaign '{campaign_id}' not found in manifest")
            continue
        
        if not entry.is_archived:
            if not quiet:
                print_warning(f"Campaign '{campaign_id}' is not archived")
            continue
        
        entry.is_archived = False
        entry.archived_at = None
        entry.archive_reason = None
        restored_count += 1
        
        if not quiet:
            print_info(f"Restored: {entry.campaign_name} ({campaign_id})")
    
    if restored_count > 0:
        manifest_path.write_text(
            json.dumps(manifest_obj.model_dump(mode="json"), indent=2),
            encoding="utf-8"
        )
        
        if not quiet:
            print_success(f"Restored {restored_count} campaign(s)")
            print_info(f"Manifest updated: {manifest_path}")


if __name__ == "__main__":
    app()
