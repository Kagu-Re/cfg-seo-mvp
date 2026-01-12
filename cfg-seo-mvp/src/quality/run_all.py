from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, Any, List
import typer

from src.quality.keywords import keyword_density, has_keyword_in_title_and_h1
from src.quality.dedupe import shingles, jaccard

app = typer.Typer(add_completion=False)

@app.command()
def main(in_dir: str = typer.Option(..., "--in"), manifest: str = typer.Option(..., "--manifest")):
    in_path = Path(in_dir)
    man_path = Path(manifest)
    if not man_path.exists():
        raise typer.Exit(code=2)

    manifest_data = json.loads(man_path.read_text(encoding="utf-8"))
    pages = manifest_data.get("pages", [])
    max_density = manifest_data.get("quality", {}).get("max_keyword_density", 0.02)
    max_dup = manifest_data.get("quality", {}).get("max_near_duplicate_ratio", 0.05)
    sim_threshold = manifest_data.get("quality", {}).get("near_duplicate_similarity_threshold", 0.985)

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
    for i in range(1, len(texts)):
        a_rel, a_html = texts[i-1]
        b_rel, b_html = texts[i]
        sim = jaccard(shingles(a_html), shingles(b_html))
        if sim > sim_threshold:
            failures.append({"page_a": a_rel, "page_b": b_rel, "error": "near-duplicate", "similarity": sim})

    report_path = in_path / "quality_report.json"
    report = {"failures": failures, "failed_count": len(failures), "page_count": len(pages)}
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if failures:
        typer.echo(f"Quality gates failed: {len(failures)} issues. See {report_path}")
        raise typer.Exit(code=1)
    typer.echo(f"Quality gates passed. Report: {report_path}")

if __name__ == "__main__":
    app()
