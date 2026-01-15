# Admin Interface & Dashboard

## Overview

The admin interface provides a web-based dashboard for managing campaigns, viewing traffic simulation results, monitoring winners, and auditing system activity.

## Features

### Dashboard
- **Campaign Statistics**: Total campaigns, variations, winners
- **Traffic Metrics**: Impressions, clicks, CTR, conversion rates
- **Recent Activity**: Latest audit log entries
- **Real-time Updates**: Auto-refreshes every 30 seconds

### Campaigns View
- List all campaigns with details
- View variations per campaign
- See winner status for each campaign
- Filter and search capabilities

### Traffic Simulation View
- Detailed metrics table for all variations
- Impressions, clicks, conversions per variation
- CTR and conversion rate calculations
- Winner highlighting

### Winners & Keywords View
- Winning variations with full metrics
- Promoted keywords per persona
- Keyword promotion status
- Performance comparison

### Audit Log
- Complete activity history
- Filter by log type (generation, simulation, winner, keyword, config)
- Timestamp tracking
- User action logging

## Getting Started

### Installation

Flask is automatically installed via `requirements.txt`. If needed:

```bash
pip install flask>=3.0.0
```

### Starting the Server

```bash
# Default (localhost:5000)
python -m src.admin.cli

# Custom port
python -m src.admin.cli --port 8080

# Debug mode
python -m src.admin.cli --debug
```

Then open your browser to `http://localhost:5000`

## API Endpoints

### `/api/campaigns`
Get campaign data from manifest.

**Query Parameters:**
- `manifest` (optional): Path to campaign manifest (default: `output/campaigns/campaign_manifest.json`)

**Response:**
```json
{
  "campaigns": [...],
  "generated_at": "2026-01-14T...",
  "version": "1.0"
}
```

### `/api/statistics`
Get dashboard statistics.

**Response:**
```json
{
  "campaigns": {
    "total_campaigns": 5,
    "total_variations": 30,
    "winners_count": 3,
    "personas": ["local_explorer", ...]
  },
  "traffic": {
    "total_impressions": 5000,
    "total_clicks": 250,
    "avg_ctr": 5.0,
    ...
  }
}
```

### `/api/traffic`
Get traffic simulation metrics.

**Response:**
```json
{
  "metrics": [
    {
      "campaign_id": "...",
      "variation_id": "...",
      "impressions": 1000,
      "total_clicks": 50,
      ...
    }
  ]
}
```

### `/api/winners`
Get winning variations and promoted keywords.

**Response:**
```json
{
  "winners": {
    "campaign_id": {
      "variation_id": "...",
      "metrics": {...},
      "headline": "...",
      "cta": "..."
    }
  },
  "promoted_keywords": {
    "persona_id": ["keyword1", "keyword2", ...]
  }
}
```

### `/api/audit`
Get audit logs.

**Query Parameters:**
- `limit` (optional): Max logs to return (default: 100)
- `type` (optional): Filter by log type (generation, simulation, winner, keyword, config, all)

**Response:**
```json
{
  "logs": [
    {
      "timestamp": "2026-01-14T...",
      "type": "generation",
      "action": "Campaign generation completed",
      "user": "system",
      "details": {...}
    }
  ]
}
```

## Auditing System

The audit system automatically tracks:

1. **Campaign Generation**: Logs when campaigns are generated with counts and metadata
2. **Traffic Simulation**: Logs simulation runs with winners and metrics
3. **Winner Determination**: Logs each winner selection with performance data
4. **Keyword Promotion**: Logs when keywords are promoted for personas
5. **Configuration Changes**: (Future) Track config file modifications

### Audit Log Location

Audit logs are stored in `data/audit/audit.log` (JSONL format).

### Log Types

- `generation`: Campaign generation events
- `simulation`: Traffic simulation runs
- `winner`: Winner determination events
- `keyword`: Keyword promotion events
- `config`: Configuration changes
- `manifest`: Manifest updates
- `admin`: Admin actions

## Integration

The audit system is automatically integrated into:

- `src/pipeline/generate_campaigns.py` - Logs campaign generation
- `src/pipeline/simulate_traffic.py` - Logs simulation, winners, and keyword promotion

No additional configuration needed - audit logging happens automatically.

## File Structure

```
src/admin/
├── __init__.py
├── app.py              # Flask application
├── cli.py              # CLI command to start server
├── audit.py            # Audit logging system
├── data_loader.py      # Data loading utilities
├── templates/
│   └── admin/
│       ├── base.html
│       ├── dashboard.html
│       ├── campaigns.html
│       ├── traffic.html
│       ├── winners.html
│       └── audit.html
└── static/
    ├── css/
    │   └── admin.css
    └── js/
        └── admin.js
```

## Customization

### Changing Default Manifest Path

Edit the API endpoints in `src/admin/app.py` to change the default manifest path.

### Adding New Views

1. Add route in `src/admin/app.py`
2. Create template in `src/admin/templates/admin/`
3. Add navigation link in `base.html`

### Styling

Modify `src/admin/static/css/admin.css` to customize the appearance.

## Security Notes

⚠️ **Important**: The current implementation is for development use only.

For production:
- Change `SECRET_KEY` in `app.py` (use environment variable)
- Add authentication/authorization
- Use HTTPS
- Restrict access to admin interface
- Validate all inputs
- Sanitize outputs

## Troubleshooting

### "Manifest not found" Error

Ensure campaigns have been generated:
```bash
python -m src.pipeline.generate_campaigns --out output
```

### "No audit logs" Message

Audit logs are created automatically when:
- Campaigns are generated
- Traffic simulation is run

If no logs appear, check that these commands have been run at least once.

### Port Already in Use

Use a different port:
```bash
python -m src.admin.cli --port 8080
```

## Future Enhancements

- [ ] User authentication
- [ ] Role-based access control
- [ ] Export functionality (CSV, JSON)
- [ ] Charts and visualizations
- [ ] Real-time updates via WebSockets
- [ ] Configuration management UI
- [ ] Campaign editing interface
- [ ] Bulk operations
