#!/usr/bin/env python3
"""Show crawler status"""

import json
from pathlib import Path
from datetime import datetime

STORAGE_DIR = Path(__file__).parent
PROGRESS_FILE = STORAGE_DIR / "progress.json"

def get_status():
    if not PROGRESS_FILE.exists():
        return {"status": "not_started", "message": "No progress file found. Run crawl_worker.py to start."}
    
    with open(PROGRESS_FILE) as f:
        data = json.load(f)
    
    total = data.get("total_apis", 0)
    crawled = len(data.get("crawled", []))
    failed = len(set(data.get("failed", [])))  # Unique failures
    remaining = total - crawled
    
    # Calculate ETA
    stats = data.get("stats", {})
    total_runs = stats.get("total_runs", 0)
    avg_per_run = stats.get("total_specs", 0) / max(total_runs, 1)
    
    # Count existing YAML files
    yaml_files = list(STORAGE_DIR.glob("*.yaml"))
    
    return {
        "status": "in_progress" if remaining > 0 else "complete",
        "started": data.get("started"),
        "last_run": data.get("last_run"),
        "total_apis": total,
        "crawled": crawled,
        "failed": failed,
        "remaining": remaining,
        "progress_pct": f"{100 * crawled / max(total, 1):.1f}%",
        "yaml_files": len(yaml_files),
        "stats": stats,
        "avg_per_run": avg_per_run,
        "eta_runs": int(remaining / max(avg_per_run, 1))
    }


if __name__ == "__main__":
    status = get_status()
    print("=" * 50)
    print("🦋 QuinlansClaw - Crawler Status")
    print("=" * 50)
    
    if status["status"] == "not_started":
        print(status["message"])
    else:
        print(f"Status: {status['status']}")
        print(f"Started: {status['started']}")
        print(f"Last run: {status['last_run']}")
        print(f"\nProgress: {status['crawled']}/{status['total_apis']} ({status['progress_pct']})")
        print(f"Remaining: {status['remaining']}")
        print(f"Failed: {status['failed']}")
        print(f"YAML files: {status['yaml_files']}")
        print(f"\nStats:")
        print(f"  Total runs: {status['stats'].get('total_runs', 0)}")
        print(f"  Total specs: {status['stats'].get('total_specs', 0)}")
        print(f"  Total errors: {status['stats'].get('total_errors', 0)}")
        print(f"\nETA: ~{status['eta_runs']} more runs needed")
    
    print("=" * 50)