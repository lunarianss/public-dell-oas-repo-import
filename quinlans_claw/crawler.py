"""Crawler for finding and fetching public OpenAPI specifications"""

import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class OpenAPICrawler:
    """Crawl and collect public OpenAPI specifications"""
    
    def __init__(self, storage_path: str = "./specs"):
        self.storage_path = storage_path
        self.session: Optional[aiohttp.ClientSession] = None
        self.collected_specs: List[Dict[str, Any]] = []
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def fetch_spec(self, url: str) -> Optional[Dict[str, Any]]:
        """Fetch an OpenAPI spec from a URL"""
        if not self.session:
            raise RuntimeError("Use async context manager")
        
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.json()
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
        return None
    
    async def crawl_apis_guru(self) -> List[Dict[str, Any]]:
        """Crawl APIs.guru for OpenAPI specifications"""
        # APIs.guru maintains a directory of public APIs
        api_list_url = "https://api.apis.guru/v2/list.json"
        
        spec_data = await self.fetch_spec(api_list_url)
        if not spec_data:
            return []
        
        specs = []
        for api_name, api_info in spec_data.get("apis", {}).items():
            for version, version_info in api_info.get("versions", {}).items():
                swagger_url = version_info.get("swaggerUrl") or version_info.get("openapiUrl")
                if swagger_url:
                    specs.append({
                        "name": api_name,
                        "version": version,
                        "url": swagger_url,
                        "provider": "apis.guru"
                    })
        
        return specs
    
    async def crawl_all(self) -> List[Dict[str, Any]]:
        """Crawl all sources for OpenAPI specs"""
        all_specs = []
        
        # Crawl APIs.guru
        logger.info("Crawling APIs.guru...")
        specs = await self.crawl_apis_guru()
        all_specs.extend(specs)
        logger.info(f"Found {len(specs)} specs from APIs.guru")
        
        self.collected_specs = all_specs
        return all_specs
    
    def get_specs(self) -> List[Dict[str, Any]]:
        """Get collected specifications"""
        return self.collected_specs


async def main():
    """Main entry point"""
    logging.basicConfig(level=logging.INFO)
    
    async with OpenAPICrawler() as crawler:
        specs = await crawler.crawl_all()
        print(f"Collected {len(specs)} OpenAPI specifications")
        
        for spec in specs[:5]:
            print(f"  - {spec['name']} ({spec['version']})")


if __name__ == "__main__":
    asyncio.run(main())