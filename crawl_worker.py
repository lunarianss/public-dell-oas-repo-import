#!/usr/bin/env python3
"""
Crawl worker - downloads OpenAPI specs from APIs.guru with progress tracking.
Run incrementally to resume from where it left off.
"""

import asyncio
import aiohttp
import json
import yaml
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
STORAGE_DIR = Path(__file__).parent
PROGRESS_FILE = STORAGE_DIR / "progress.json"
BATCH_SIZE = int(os.environ.get("CRAWL_BATCH_SIZE", "10"))  # APIs per run
CONCURRENT_REQUESTS = int(os.environ.get("CRAWL_CONCURRENT", "5"))

class ProgressTracker:
    """Track crawling progress"""
    
    def __init__(self, progress_file: Path):
        self.progress_file = progress_file
        self.data = self._load()
    
    def _load(self) -> Dict[str, Any]:
        if self.progress_file.exists():
            with open(self.progress_file) as f:
                return json.load(f)
        return {
            "started": None,
            "last_run": None,
            "total_apis": 0,
            "crawled": [],
            "failed": [],
            "skipped": [],
            "stats": {
                "total_runs": 0,
                "total_specs": 0,
                "total_errors": 0
            }
        }
    
    def save(self):
        self.data["last_run"] = datetime.now().isoformat()
        with open(self.progress_file, "w") as f:
            json.dump(self.data, f, indent=2)
    
    @property
    def crawled_set(self) -> set:
        return set(self.data["crawled"])
    
    @property
    def failed_set(self) -> set:
        return set(self.data["failed"])


class OpenAPICrawler:
    """Crawl OpenAPI specs from APIs.guru"""
    
    def __init__(self, storage_dir: Path, progress: ProgressTracker):
        self.storage_dir = storage_dir
        self.progress = progress
        self.session: Optional[aiohttp.ClientSession] = None
        self.semaphore = asyncio.Semaphore(CONCURRENT_REQUESTS)
    
    async def __aenter__(self):
        connector = aiohttp.TCPConnector(limit=CONCURRENT_REQUESTS)
        self.session = aiohttp.ClientSession(connector=connector, timeout=aiohttp.ClientTimeout(total=60))
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def fetch_json(self, url: str) -> Optional[Dict]:
        """Fetch JSON from URL"""
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.debug(f"Failed to fetch {url}: {e}")
        return None
    
    async def fetch_spec(self, api_name: str, version: str, spec_url: str) -> Optional[Dict]:
        """Fetch a single spec"""
        async with self.semaphore:
            try:
                async with self.session.get(spec_url) as response:
                    if response.status == 200:
                        content_type = response.headers.get('content-type', '')
                        if 'json' in content_type or spec_url.endswith('.json'):
                            return await response.json()
                        else:
                            text = await response.text()
                            return yaml.safe_load(text)
            except Exception as e:
                logger.debug(f"Failed to fetch {api_name}/{version}: {e}")
        return None
    
    def safe_filename(self, name: str) -> str:
        """Convert API name to safe filename"""
        return "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    
    async def crawl_batch(self, api_list: Dict[str, Any]) -> Dict[str, Any]:
        """Crawl a batch of APIs"""
        # Get list of APIs to crawl
        # APIs.guru returns APIs directly as dict keys, not under "apis"
        to_crawl = []
        crawled = self.progress.crawled_set
        failed = self.progress.failed_set
        
        # Handle both formats: direct dict or {"apis": {...}}
        apis_dict = api_list if "apis" not in api_list else api_list.get("apis", {})
        
        for api_name, api_info in apis_dict.items():
            # Skip if already crawled or failed 3+ times
            fail_count = self.progress.data["failed"].count(api_name)
            if api_name in crawled or fail_count >= 3:
                continue
            
            for version, version_info in api_info.get("versions", {}).items():
                spec_url = version_info.get("swaggerUrl") or version_info.get("openapiUrl")
                if spec_url:
                    to_crawl.append({
                        "name": api_name,
                        "version": version,
                        "url": spec_url,
                        "preferred": version_info.get("preferred", False)
                    })
                    break  # Only take one version per API
        
        # Limit to batch size
        to_crawl = to_crawl[:BATCH_SIZE]
        
        if not to_crawl:
            return {"crawled": 0, "failed": 0, "remaining": 0, "done": True}
        
        logger.info(f"Crawling batch of {len(to_crawl)} APIs...")
        
        results = {"crawled": 0, "failed": 0}
        
        for api in to_crawl:
            try:
                spec = await self.fetch_spec(api["name"], api["version"], api["url"])
                if spec:
                    # Save spec
                    safe_name = self.safe_filename(api["name"])
                    filename = f"{safe_name}.yaml"
                    filepath = self.storage_dir / filename
                    
                    with open(filepath, "w") as f:
                        yaml.dump(spec, f, default_flow_style=False, allow_unicode=True)
                    
                    self.progress.data["crawled"].append(api["name"])
                    results["crawled"] += 1
                    logger.info(f"✓ {api['name']} -> {filename}")
                else:
                    self.progress.data["failed"].append(api["name"])
                    results["failed"] += 1
                    logger.warning(f"✗ {api['name']} - no data")
            except Exception as e:
                self.progress.data["failed"].append(api["name"])
                results["failed"] += 1
                logger.error(f"✗ {api['name']} - {e}")
        
        # Calculate remaining
        remaining = self.progress.data["total_apis"] - len(self.progress.data["crawled"])
        
        return {
            "crawled": results["crawled"],
            "failed": results["failed"],
            "remaining": remaining,
            "done": remaining == 0
        }


async def main():
    """Main entry point"""
    logger.info("=" * 60)
    logger.info("OpenAPI Crawler - Starting batch")
    logger.info(f"Batch size: {BATCH_SIZE}, Concurrent: {CONCURRENT_REQUESTS}")
    
    progress = ProgressTracker(PROGRESS_FILE)
    
    # Initialize progress if first run
    if not progress.data["started"]:
        progress.data["started"] = datetime.now().isoformat()
    
    # Fetch API list
    logger.info("Fetching API list from APIs.guru...")
    async with OpenAPICrawler(STORAGE_DIR, progress) as crawler:
        api_list = await crawler.fetch_json("https://api.apis.guru/v2/list.json")
        
        if not api_list:
            logger.error("Failed to fetch API list!")
            return 1
        
        total_apis = len(api_list) if "apis" not in api_list else len(api_list.get("apis", {}))
        progress.data["total_apis"] = total_apis
        logger.info(f"Total APIs available: {total_apis}")
        
        # Crawl batch
        result = await crawler.crawl_batch(api_list)
        
        # Update stats
        progress.data["stats"]["total_runs"] += 1
        progress.data["stats"]["total_specs"] += result["crawled"]
        progress.data["stats"]["total_errors"] += result["failed"]
        
        progress.save()
        
        # Summary
        logger.info("=" * 60)
        logger.info(f"Batch complete:")
        logger.info(f"  Crawled: {result['crawled']}")
        logger.info(f"  Failed: {result['failed']}")
        logger.info(f"  Remaining: {result['remaining']}")
        logger.info(f"  Progress: {len(progress.data['crawled'])}/{total_apis} ({100*len(progress.data['crawled'])/max(total_apis, 1):.1f}%)")
        
        if result["done"]:
            logger.info("🎉 All APIs crawled!")
            return 0
        else:
            logger.info("Run again to continue crawling...")
            return 0  # Return 0 even if not done (for cron)
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))