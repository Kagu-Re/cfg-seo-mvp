from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List
import typer

from src.quality.keywords import keyword_density, has_keyword_in_title_and_h1
from src.quality.dedupe import shingles, jaccard
from src.quality.html_extract import extract_text_excluding_menu
from src.quality.shop_facts import check_all_shop_facts
from src.quality.menu_similarity import check_all_menu_similarities

app = typer.Typer(add_completion=False)

@app.command()
def main(in_dir: str = typer.Option(..., "--in"), manifest: str = typer.Option(..., "--manifest")):
    in_path = Path(in_dir)
    man_path = Path(manifest)
    if not man_path.exists():
        raise typer.Exit(code=2)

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

    failures: List[Dict[str, Any]] = []
    texts = []

    for p in pages:
        rel = p["output_path"]
        html_path = in_path / rel
        if not html_path.exists():
            failures.append({"page": rel, "error": "missing output file"})
            continue
        html = html_path.read_text(encoding="utf-8")
        kw = p.get("primary_keyword", "")
        title_ok, h1_ok = has_keyword_in_title_and_h1(html, kw)
        if not (title_ok and h1_ok):
            failures.append({"page": rel, "error": "keyword missing in title/h1", "keyword": kw, "title_ok": title_ok, "h1_ok": h1_ok})
        dens = keyword_density(html, kw)
        if dens > max_density:
            failures.append({"page": rel, "error": "keyword density too high", "density": dens, "keyword": kw})
        texts.append((rel, html))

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
        typer.echo(f"Quality gates failed: {len(failures)} issues. See {report_path}")
        raise typer.Exit(code=1)
    typer.echo(f"Quality gates passed. Report: {report_path}")

if __name__ == "__main__":
    app()
