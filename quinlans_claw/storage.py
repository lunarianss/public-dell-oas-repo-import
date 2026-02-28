"""Storage utilities for OpenAPI specifications"""

import os
import json
import yaml
from typing import Dict, Any, List
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class SpecStorage:
    """Store and manage collected OpenAPI specifications"""
    
    def __init__(self, storage_path: str = "./specs"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def save_spec(self, name: str, spec: Dict[str, Any], format: str = "yaml") -> str:
        """Save an OpenAPI spec to disk"""
        # Clean name for filesystem
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
        
        if format == "yaml":
            file_path = self.storage_path / f"{safe_name}.yaml"
            with open(file_path, "w") as f:
                yaml.dump(spec, f, default_flow_style=False)
        else:
            file_path = self.storage_path / f"{safe_name}.json"
            with open(file_path, "w") as f:
                json.dump(spec, f, indent=2)
        
        logger.info(f"Saved spec to {file_path}")
        return str(file_path)
    
    def save_index(self, specs: List[Dict[str, Any]]) -> str:
        """Save an index of all collected specs"""
        index_path = self.storage_path / "index.json"
        with open(index_path, "w") as f:
            json.dump(specs, f, indent=2)
        return str(index_path)
    
    def load_spec(self, name: str) -> Dict[str, Any]:
        """Load an OpenAPI spec from disk"""
        yaml_path = self.storage_path / f"{name}.yaml"
        json_path = self.storage_path / f"{name}.json"
        
        if yaml_path.exists():
            with open(yaml_path) as f:
                return yaml.safe_load(f)
        elif json_path.exists():
            with open(json_path) as f:
                return json.load(f)
        
        raise FileNotFoundError(f"Spec {name} not found")