#!/usr/bin/env python3
"""Test Flask API endpoint."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.admin.app import app

with app.test_client() as client:
    r = client.get('/api/optimization-proof')
    print(f"Status: {r.status_code}")
    data = r.get_json()
    if data:
        print(f"Has error: {'error' in data}")
        if 'error' in data:
            print(f"Error: {data['error']}")
        else:
            print(f"Lineages: {len(data.get('lineages', []))}")
            print(f"Has overall_stats: {'overall_stats' in data}")
            if 'overall_stats' in data:
                stats = data['overall_stats']
                print(f"  Average improvement: {stats.get('average_improvement_pct', 0):.2f}%")
                print(f"  Improvement rate: {stats.get('improvement_rate', 0):.2f}%")
    else:
        print("No data returned")
