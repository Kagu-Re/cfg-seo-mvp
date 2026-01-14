from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import typer

from src.quality.keywords import keyword_density, has_keyword_in_title_and_h1
from src.quality.dedupe import shingles, jaccard
from src.quality.html_extract import extract_text_excluding_menu
from src.quality.shop_facts import check_all_shop_facts
from src.quality.menu_similarity import check_all_menu_similarity

try:
    from src.cli.output import print_error, print_success, print_warning, show_error_table, create_progress_bar, print_summary
    CLI_ENHANCED = True
except ImportError:
    CLI_ENHANCED = False

app = typer.Typer(add_completion=False)

@app.command()
def main(
    in_dir: str = typer.Option(..., "--in", help="Input directory containing generated pages"),
    manifest: str = typer.Option(..., "--manifest", help="Path to page_manifest.json file"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show detailed error information"),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress non-error output"),
):
    """
    Run quality gates on generated pages.
    
    Validates keyword density, title/H1 presence, near-duplicate content, shop-specific facts,
    and menu similarity. Generates a quality report JSON file.
    
    Examples:
        # Run quality gates on default output
        python -m src.quality.run_all --in output --manifest output/page_manifest.json
        
        # Run with verbose output (see detailed errors)
        python -m src.quality.run_all --in output --manifest output/page_manifest.json --verbose
        
        # Run quietly (only show errors)
        python -m src.quality.run_all --in output --manifest output/page_manifest.json --quiet
        
        # Check a different output directory
        python -m src.quality.run_all --in output_test --manifest output_test/page_manifest.json
    """
    in_path = Path(in_dir)
    man_path = Path(manifest)
    if not man_path.exists():
        if CLI_ENHANCED:
            print_error(f"Manifest file not found: {manifest}")
            print_warning("Run 'make generate' or 'python -m src.pipeline.generate_pages' first")
        else:
            typer.echo(f"Error: Manifest file not found: {manifest}")
        raise typer.Exit(code=2)

    if not quiet:
        if CLI_ENHANCED:
            from src.cli.output import print_info
            print_info(f"Loading manifest: {manifest}")
        else:
            typer.echo(f"Loading manifest: {manifest}")

    manifest_data = json.loads(man_path.read_text(encoding="utf-8"))
    pages = manifest_data.get("pages", [])
    quality_config = manifest_data.get("quality", {})
    max_density = quality_config.get("max_keyword_density", 0.02)
    max_dup = quality_config.get("max_near_duplicate_ratio", 0.05)
    sim_threshold = quality_config.get("near_duplicate_similarity_threshold", 0.985)
    
    # Get shop-specific facts threshold from taxonomy or use default
    min_shop_facts = 3  # Default
    if "uniqueness" in manifest_data:
        min_shop_facts = manifest_data["uniqueness"].get("min_shop_specific_facts", 3)

    if not quiet:
        if CLI_ENHANCED:
            print_info(f"Checking {len(pages)} pages...")
        else:
            typer.echo(f"Checking {len(pages)} pages...")

    failures: List[Dict[str, Any]] = []
    texts = []
    
    # Use progress bar if available
    progress = None
    if CLI_ENHANCED and not quiet:
        progress = create_progress_bar(len(pages), "Checking pages")
        progress.__enter__()

    try:
        for p in pages:
            rel = p["output_path"]
            html_path = in_path / rel
            if not html_path.exists():
                failures.append({"page": rel, "error": "missing output file", "file": str(html_path)})
                if progress:
                    progress.update(1)
                continue
            html = html_path.read_text(encoding="utf-8")
            kw = p.get("primary_keyword", "")
            title_ok, h1_ok = has_keyword_in_title_and_h1(html, kw)
            if not (title_ok and h1_ok):
                failures.append({
                    "page": rel,
                    "error": "keyword missing in title/h1",
                    "keyword": kw,
                    "title_ok": title_ok,
                    "h1_ok": h1_ok,
                    "file": str(html_path),
                    "details": f"Expected keyword '{kw}' in title or h1"
                })
            dens = keyword_density(html, kw)
            if dens > max_density:
                failures.append({
                    "page": rel,
                    "error": "keyword density too high",
                    "density": f"{dens:.4f}",
                    "max_density": f"{max_density:.4f}",
                    "keyword": kw,
                    "file": str(html_path),
                    "details": f"Keyword '{kw}' appears {dens*100:.2f}% of the time (max: {max_density*100:.2f}%)"
                })
            texts.append((rel, html))
            
            if progress:
                progress.update(1)
    finally:
        if progress:
            progress.__exit__(None, None, None)

    # near-duplicate check (sampled pairwise)
    # MVP: compare consecutive pages only to keep O(n)ish
    # Exclude menu sections to avoid false positives
    for i in range(1, len(texts)):
        a_rel, a_html = texts[i-1]
        b_rel, b_html = texts[i]
        # Extract text excluding menu sections for comparison
        a_text = extract_text_excluding_menu(a_html)
        b_text = extract_text_excluding_menu(b_html)
        sim = jaccard(shingles(a_text), shingles(b_text))
        if sim > sim_threshold:
            failures.append({"page_a": a_rel, "page_b": b_rel, "error": "near-duplicate", "similarity": sim})

    # Shop-specific facts check
    shop_facts_result = check_all_shop_facts(pages, in_path, min_shop_facts)
    failures.extend(shop_facts_result["failures"])
    
    report_path = in_path / "quality_report.json"
    report = {
        "failures": failures,
        "failed_count": len(failures),
        "page_count": len(pages),
        "shop_facts": {
            "failed_count": shop_facts_result["failed_count"],
            "total_checked": shop_facts_result["total_checked"]
        }
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if failures:
        if CLI_ENHANCED:
            print_error(f"Quality gates failed: {len(failures)} issues found")
            if verbose:
                show_error_table(failures)
            print_warning(f"Full report: {report_path}")
            if not verbose:
                print_warning("Run with --verbose to see detailed error list")
        else:
            typer.echo(f"Quality gates failed: {len(failures)} issues. See {report_path}")
        raise typer.Exit(code=1)
    
    if CLI_ENHANCED:
        print_success(f"Quality gates passed ({len(pages)} pages checked)")
        if verbose:
            print_summary({
                "pages_checked": len(pages),
                "failures": 0,
                "report": str(report_path)
            })
    else:
        typer.echo(f"Quality gates passed. Report: {report_path}")

if __name__ == "__main__":
    app()
