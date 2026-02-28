"""Parsers for OpenAPI specifications"""

from typing import Dict, Any, Optional
import yaml
import json
import logging

logger = logging.getLogger(__name__)


def parse_spec(content: str, format: str = "yaml") -> Optional[Dict[str, Any]]:
    """Parse OpenAPI spec from content"""
    try:
        if format == "yaml":
            return yaml.safe_load(content)
        elif format == "json":
            return json.loads(content)
    except Exception as e:
        logger.error(f"Failed to parse spec: {e}")
    return None


def validate_spec(spec: Dict[str, Any]) -> bool:
    """Validate OpenAPI specification"""
    # Basic validation - check for required fields
    if "openapi" in spec:
        return True  # OpenAPI 3.x
    elif "swagger" in spec:
        return True  # OpenAPI 2.x
    return False


def extract_info(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Extract basic info from OpenAPI spec"""
    info = spec.get("info", {})
    return {
        "title": info.get("title", "Unknown"),
        "version": info.get("version", "Unknown"),
        "description": info.get("description", ""),
    }