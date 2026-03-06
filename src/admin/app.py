"""
Flask admin application for campaign management dashboard.
"""
from __future__ import annotations
from flask import Flask, render_template, jsonify, request, send_from_directory
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

from src.admin.audit import AuditLogger, get_audit_logs
from src.admin.data_loader import (
    load_campaign_data,
    load_traffic_metrics,
    load_winning_keywords,
    get_campaign_statistics,
    get_traffic_statistics,
    get_optimization_proof
)

# Get the admin module directory
from pathlib import Path
admin_dir = Path(__file__).parent

app = Flask(__name__, 
            template_folder=str(admin_dir / 'templates'),
            static_folder=str(admin_dir / 'static'))
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'  # TODO: Use env var

# Serve campaign output files as static content
workspace_root = Path(__file__).parent.parent.parent
output_dir = workspace_root / 'output'

@app.route('/campaign-files/<path:filename>')
def serve_campaign_file(filename):
    """Serve campaign HTML files from output directory."""
    try:
        # Normalize path: convert backslashes to forward slashes for cross-platform compatibility
        normalized_filename = filename.replace('\\', '/')
        
        # Resolve path relative to output directory
        file_path = output_dir / normalized_filename
        
        if file_path.exists() and file_path.is_file():
            return send_from_directory(str(output_dir), normalized_filename)
        
        return f"File not found: {normalized_filename}", 404
    except Exception as e:
        return f"Error serving file: {str(e)}", 500


@app.route('/')
def dashboard():
    """Main dashboard view."""
    return render_template('admin/dashboard.html')


@app.route('/api/campaigns')
def api_campaigns():
    """API endpoint for campaign data."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        data = load_campaign_data(manifest_path)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/statistics')
def api_statistics():
    """API endpoint for dashboard statistics."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        campaign_stats = get_campaign_statistics(manifest_path)
        traffic_stats = get_traffic_statistics(manifest_path)
        
        return jsonify({
            'campaigns': campaign_stats,
            'traffic': traffic_stats
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/traffic')
def api_traffic():
    """API endpoint for traffic simulation metrics."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        data = load_traffic_metrics(manifest_path)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/winners')
def api_winners():
    """API endpoint for winning variations and keywords."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        keywords = load_winning_keywords(manifest_path)
        
        # Also get winner variations
        from src.pipeline.generate_campaigns import _load_previous_manifest
        manifest = _load_previous_manifest(Path(manifest_path))
        
        winners = {}
        if manifest:
            for entry in manifest.campaigns:
                # Only include winners from active (non-archived) campaigns
                if entry.is_archived:
                    continue
                # Check for ad-landing pair winners (new format)
                if entry.winner_ad_variation_id and entry.winner_landing_variation_id:
                    winner_ad = next(
                        (v for v in entry.variations if v.variation_id == entry.winner_ad_variation_id),
                        None
                    )
                    winner_landing = next(
                        (v for v in entry.variations if v.variation_id == entry.winner_landing_variation_id),
                        None
                    )
                    if winner_ad and winner_landing:
                        # Combine metrics from both ad and landing
                        ad_metrics = winner_ad.metrics or {}
                        landing_metrics = winner_landing.metrics or {}
                        combined_metrics = {
                            **ad_metrics,
                            **{f'landing_{k}': v for k, v in landing_metrics.items()},
                            'total_funnel_clicks': ad_metrics.get('ad_clicks', 0) + landing_metrics.get('cta_clicks', 0),
                            'total_funnel_conversions': landing_metrics.get('conversions', 0)
                        }
                        winners[entry.campaign_id] = {
                            'ad_variation_id': entry.winner_ad_variation_id,
                            'landing_variation_id': entry.winner_landing_variation_id,
                            'ad_headline': getattr(winner_ad, 'headline', None),
                            'ad_cta': getattr(winner_ad, 'cta_text', None),
                            'landing_headline': getattr(winner_landing, 'headline', None),
                            'landing_cta': getattr(winner_landing, 'cta_text', None),
                            'metrics': combined_metrics
                        }
                # Fallback to legacy single winner format
                elif entry.winner_variation_id:
                    winner_var = next(
                        (v for v in entry.variations if v.variation_id == entry.winner_variation_id),
                        None
                    )
                    if winner_var:
                        winners[entry.campaign_id] = {
                            'variation_id': entry.winner_variation_id,
                            'metrics': winner_var.metrics or {},
                            'headline': getattr(winner_var, 'headline', None),
                            'cta': getattr(winner_var, 'cta_text', None)
                        }
        
        return jsonify({
            'winners': winners,
            'promoted_keywords': keywords
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/audit')
def api_audit():
    """API endpoint for audit logs."""
    try:
        limit = int(request.args.get('limit', 100))
        log_type = request.args.get('type', None)  # 'generation', 'simulation', 'config', 'all'
        
        logs = get_audit_logs(limit=limit, log_type=log_type)
        return jsonify({'logs': logs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/lineage')
def api_lineage():
    """API endpoint for campaign lineage."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        campaign_id = request.args.get('campaign_id', None)
        
        from src.pipeline.generate_campaigns import _load_previous_manifest
        from pathlib import Path
        
        manifest = _load_previous_manifest(Path(manifest_path))
        if not manifest:
            return jsonify({'error': 'Could not load manifest'}), 500
        
        if campaign_id:
            # Get lineage for specific campaign
            lineage_path = manifest.get_campaign_lineage(campaign_id)
            if not lineage_path:
                return jsonify({
                    'campaign_id': campaign_id,
                    'lineage': [],
                    'error': 'Campaign not found'
                }), 404
            
            return jsonify({
                'campaign_id': campaign_id,
                'lineage': [
                    {
                        'campaign_id': e.campaign_id,
                        'campaign_name': e.campaign_name,
                        'generation_date': e.generation_date,
                        'optimization_round': e.lineage.optimization_round if e.lineage else 0,
                        'is_archived': e.is_archived
                    }
                    for e in lineage_path
                ]
            })
        else:
            # Get all lineages
            lineages = {}
            for entry in manifest.campaigns:
                if entry.lineage:
                    lineage_path = manifest.get_campaign_lineage(entry.campaign_id)
                    lineages[entry.campaign_id] = [
                        {
                            'campaign_id': e.campaign_id,
                            'campaign_name': e.campaign_name,
                            'generation_date': e.generation_date,
                            'optimization_round': e.lineage.optimization_round if e.lineage else 0,
                            'is_archived': e.is_archived
                        }
                        for e in lineage_path
                    ]
            
            return jsonify({'lineages': lineages})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/warnings')
def api_warnings():
    """API endpoint for harness warnings (Phase 3)."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        data = load_campaign_data(manifest_path)
        
        # Extract warning data from campaigns
        warnings_data = []
        total_warnings = 0
        warnings_by_family: Dict[str, int] = {}
        warnings_by_severity: Dict[str, int] = {}
        
        for campaign in data.get('campaigns', []):
            warning_count = campaign.get('warning_count', 0)
            warning_score = campaign.get('warning_score', 1.0)
            family_counts = campaign.get('warnings_by_family', {})
            severity_counts = campaign.get('warnings_by_severity', {})
            
            if warning_count > 0:
                warnings_data.append({
                    'campaign_id': campaign.get('campaign_id'),
                    'campaign_name': campaign.get('campaign_name'),
                    'persona_id': campaign.get('persona_id'),
                    'warning_count': warning_count,
                    'warning_score': warning_score,
                    'warnings_by_family': family_counts,
                    'warnings_by_severity': severity_counts
                })
                
                total_warnings += warning_count
                
                # Aggregate by family
                for family, count in family_counts.items():
                    warnings_by_family[family] = warnings_by_family.get(family, 0) + count
                
                # Aggregate by severity
                for severity, count in severity_counts.items():
                    warnings_by_severity[severity] = warnings_by_severity.get(severity, 0) + count
        
        # Get warning logs from audit
        warning_logs = get_audit_logs(limit=100, log_type='harness_warning')
        
        return jsonify({
            'warnings': warnings_data,
            'statistics': {
                'total_warnings': total_warnings,
                'campaigns_with_warnings': len(warnings_data),
                'warnings_by_family': warnings_by_family,
                'warnings_by_severity': warnings_by_severity
            },
            'recent_logs': warning_logs[:20]  # Last 20 warning logs
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/keyword-history')
def api_keyword_history():
    """API endpoint for keyword history."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        campaign_id = request.args.get('campaign_id', None)
        
        from src.pipeline.generate_campaigns import _load_previous_manifest
        from pathlib import Path
        
        manifest = _load_previous_manifest(Path(manifest_path))
        if not manifest:
            return jsonify({'error': 'Could not load manifest'}), 500
        
        if campaign_id:
            # Get keyword history for specific campaign
            entry = next((e for e in manifest.campaigns if e.campaign_id == campaign_id), None)
            if not entry:
                return jsonify({'error': 'Campaign not found'}), 404
            
            keyword_history = None
            if entry.keyword_history:
                keyword_history = {
                    'original_keyword': entry.keyword_history.original_keyword,
                    'winning_keyword': entry.keyword_history.winning_keyword,
                    'added_keywords': entry.keyword_history.added_keywords,
                    'optimization_round': entry.keyword_history.optimization_round,
                    'all_keywords': entry.keyword_history.get_all_keywords()
                }
            
            return jsonify({
                'campaign_id': campaign_id,
                'keyword_history': keyword_history
            })
        else:
            # Get all keyword histories
            histories = {}
            for entry in manifest.campaigns:
                if entry.keyword_history:
                    histories[entry.campaign_id] = {
                        'original_keyword': entry.keyword_history.original_keyword,
                        'winning_keyword': entry.keyword_history.winning_keyword,
                        'added_keywords': entry.keyword_history.added_keywords,
                        'optimization_round': entry.keyword_history.optimization_round,
                        'all_keywords': entry.keyword_history.get_all_keywords()
                    }
            
            return jsonify({'keyword_histories': histories})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/archive', methods=['POST'])
def api_archive():
    """API endpoint to archive campaigns."""
    try:
        from pathlib import Path
        from datetime import datetime
        import json
        
        data = request.get_json()
        manifest_path = data.get('manifest', 'output/campaigns/campaign_manifest.json')
        campaign_ids = data.get('campaign_ids', [])
        reason = data.get('reason', 'Manual archive via admin interface')
        
        from src.pipeline.generate_campaigns import _load_previous_manifest
        
        manifest = _load_previous_manifest(Path(manifest_path))
        if not manifest:
            return jsonify({'error': 'Could not load manifest'}), 500
        
        archived = []
        for campaign_id in campaign_ids:
            entry = next((e for e in manifest.campaigns if e.campaign_id == campaign_id), None)
            if entry and not entry.is_archived:
                entry.is_archived = True
                entry.archived_at = datetime.now().isoformat()
                entry.archive_reason = reason
                archived.append(campaign_id)
        
        if archived:
            Path(manifest_path).write_text(
                json.dumps(manifest.model_dump(mode="json"), indent=2),
                encoding="utf-8"
            )
        
        return jsonify({
            'archived': archived,
            'count': len(archived)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/archived')
def api_archived():
    """API endpoint to list archived campaigns."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        
        from src.pipeline.generate_campaigns import _load_previous_manifest
        from pathlib import Path
        
        manifest = _load_previous_manifest(Path(manifest_path))
        if not manifest:
            return jsonify({'error': 'Could not load manifest'}), 500
        
        archived = manifest.get_archived_campaigns()
        
        return jsonify({
            'archived': [
                {
                    'campaign_id': e.campaign_id,
                    'campaign_name': e.campaign_name,
                    'archived_at': e.archived_at,
                    'archive_reason': e.archive_reason,
                    'persona_id': e.persona_id,
                    'campaign_type': e.campaign_type
                }
                for e in archived
            ],
            'count': len(archived)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/campaigns')
def campaigns_view():
    """Campaigns list view."""
    return render_template('admin/campaigns.html')


@app.route('/traffic')
def traffic_view():
    """Traffic simulation view."""
    return render_template('admin/traffic.html')


@app.route('/winners')
def winners_view():
    """Winners and keyword promotion view."""
    return render_template('admin/winners.html')


@app.route('/audit')
def audit_view():
    """Audit log view."""
    return render_template('admin/audit.html')


@app.route('/warnings')
def warnings_view():
    """Warning dashboard view (Phase 3)."""
    return render_template('admin/warnings.html')


@app.route('/optimization-proof')
def optimization_proof_view():
    """Optimization proof view showing effectiveness across rounds."""
    return render_template('admin/optimization_proof.html')


@app.route('/api/archive-all', methods=['POST'])
def api_archive_all():
    """API endpoint to archive all campaigns."""
    try:
        from pathlib import Path
        from datetime import datetime
        import json
        import os
        
        data = request.get_json() or {}
        manifest_path_str = data.get('manifest', 'output/campaigns/campaign_manifest.json')
        reason = data.get('reason', 'Archived via admin interface')
        
        # Resolve path relative to workspace root
        workspace_root = Path(__file__).parent.parent.parent
        manifest_path = workspace_root / manifest_path_str
        
        from src.pipeline.generate_campaigns import _load_previous_manifest
        
        manifest = _load_previous_manifest(manifest_path)
        if not manifest:
            return jsonify({'error': 'Could not load manifest'}), 500
        
        archived_count = 0
        for entry in manifest.campaigns:
            if not entry.is_archived:
                entry.is_archived = True
                entry.archived_at = datetime.now().isoformat()
                entry.archive_reason = reason
                archived_count += 1
        
        if archived_count > 0:
            # Ensure parent directory exists
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            
            try:
                manifest_json = json.dumps(manifest.model_dump(mode="json"), indent=2)
                manifest_path.write_text(manifest_json, encoding="utf-8")
            except Exception as save_error:
                return jsonify({'error': f'Failed to save manifest: {str(save_error)}'}), 500
        
        return jsonify({
            'archived': archived_count,
            'message': f'Archived {archived_count} campaign(s)'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/generate-campaigns', methods=['POST'])
def api_generate_campaigns():
    """API endpoint to generate new campaigns."""
    try:
        import subprocess
        import sys
        import json
        
        data = request.get_json() or {}
        campaigns_config = data.get('campaigns_config', 'configs/campaigns.yaml')
        output_dir = data.get('output_dir', 'output')
        
        # Run campaign generation
        result = subprocess.run(
            [sys.executable, '-m', 'src.pipeline.generate_campaigns', 
             '--campaigns', campaigns_config, 
             '--out', output_dir],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode != 0:
            return jsonify({
                'error': 'Campaign generation failed',
                'stderr': result.stderr,
                'stdout': result.stdout
            }), 500
        
        return jsonify({
            'success': True,
            'message': 'Campaigns generated successfully',
            'stdout': result.stdout
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Campaign generation timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/run-traffic', methods=['POST'])
def api_run_traffic():
    """API endpoint to run traffic simulation."""
    try:
        import subprocess
        import sys
        import json
        
        data = request.get_json() or {}
        manifest_path = data.get('manifest', 'output/campaigns/campaign_manifest.json')
        config_path = data.get('config', 'configs/site.yaml')
        
        # Run traffic simulation
        result = subprocess.run(
            [sys.executable, '-m', 'src.pipeline.simulate_traffic',
             '--manifest', manifest_path,
             '--config', config_path],
            capture_output=True,
            text=True,
            timeout=120  # 2 minute timeout
        )
        
        if result.returncode != 0:
            return jsonify({
                'error': 'Traffic simulation failed',
                'stderr': result.stderr,
                'stdout': result.stdout
            }), 500
        
        return jsonify({
            'success': True,
            'message': 'Traffic simulation completed successfully',
            'stdout': result.stdout
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Traffic simulation timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/optimization-proof')
def api_optimization_proof():
    """API endpoint for optimization proof analysis."""
    try:
        manifest_path = request.args.get('manifest', 'output/campaigns/campaign_manifest.json')
        data = get_optimization_proof(manifest_path)
        response = jsonify(data)
        # Prevent caching - ensure fresh data on each request
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/run-optimization', methods=['POST'])
def api_run_optimization():
    """API endpoint to run optimization campaign generation."""
    try:
        import subprocess
        import sys
        import json
        
        data = request.get_json() or {}
        manifest_path = data.get('manifest', 'output/campaigns/campaign_manifest.json')
        campaigns_config = data.get('campaigns_config', 'configs/campaigns.yaml')
        output_config = data.get('output_config', 'configs/campaigns_optimized.yaml')
        output_dir = data.get('output_dir', 'output')
        
        # Step 1: Generate optimization campaigns config
        result1 = subprocess.run(
            [sys.executable, '-m', 'src.pipeline.optimize_campaigns',
             '--manifest', manifest_path,
             '--config', campaigns_config,
             '--out', output_config],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result1.returncode != 0:
            return jsonify({
                'error': 'Optimization config generation failed',
                'stderr': result1.stderr,
                'stdout': result1.stdout
            }), 500
        
        # Step 2: Generate campaigns from optimization config
        result2 = subprocess.run(
            [sys.executable, '-m', 'src.pipeline.generate_campaigns',
             '--campaigns', output_config,
             '--out', output_dir],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result2.returncode != 0:
            return jsonify({
                'error': 'Optimization campaign generation failed',
                'stderr': result2.stderr,
                'stdout': result2.stdout
            }), 500
        
        return jsonify({
            'success': True,
            'message': 'Optimization campaigns generated successfully',
            'stdout': result1.stdout + '\n\n' + result2.stdout
        })
    except subprocess.TimeoutExpired:
        return jsonify({'error': 'Optimization timed out'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
