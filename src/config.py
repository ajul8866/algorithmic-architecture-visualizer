"""Configuration settings for the application."""

import os
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from functools import lru_cache

# A sentinel object for 'no value provided'
_NO_VALUE = object()


def _get_bool_env(var_name: str, default: bool = False) -> bool:
    """Retrieves a boolean value from environment variables."""
    val = os.environ.get(var_name)
    if not val:
        return default
    return val.lower() in ('1', 't', 'true', 'yes', 'y')


def _get_int_env(var_name: str, default: int) -> int:
    """Retrieves an integer value from environment variables."""
    val = os.environ.get(var_name)
    if val is None:
        return default
    try:
        return int(val)
    except ValueError:
        raise ValueError(f"Environment variable '{var_name}' must be an integer, but got '{val}'.")


def _get_str_env(var_name: str, default: str) -> str:
    """Retrieves a string value from environment variables."""
    val = os.environ.get(var_name)
    if val is None:
        return default
    return val.strip()


def _get_list_env(var_name: str, default: List[str]) -> List[str]:
    """Retrieves a comma-separated list from environment variables."""
    val = os.environ.get(var_name)
    if not val:
        return default
    return [item.strip() for item in val.split(',') if item.strip()]


@dataclass(frozen=True)
class AppConfig:
    """Centralized configuration for the application."""

    # --- Core Application ---
    APP_NAME: str = _get_str_env('AAV_APP_NAME', 'Algorithmic Architecture Visualizer')
    LOG_LEVEL: str = _get_str_env('AAV_LOG_LEVEL', 'INFO')
    DEBUG: bool = _get_bool_env('AAV_DEBUG', False)

    # --- Web Server ---
    WEB_HOST: str = _get_str_env('AAV_WEB_HOST', '0.0.0.0')
    WEB_PORT: int = _get_int_env('AAV_WEB_PORT', 5000)
    FLASK_DEBUG: bool = _get_bool_env('AAV_FLASK_DEBUG', False)
    
    # --- Data Storage ---
    UPLOAD_FOLDER: str = _get_str_env('AAV_UPLOAD_FOLDER', '/tmp/aav_uploads')
    DATA_RETENTION_HOURS: int = _get_int_env('AAV_DATA_RETENTION_HOURS', 2)
    
    # --- Instrumentation ---
    INSTRUMENT_MODULES: List[str] = _get_list_env(
        'AAV_INSTRUMENT_MODULES', ['src']
    )
    TRACE_MAX_LEN: int = _get_int_env('AAV_TRACE_MAX_LEN', 1000)

    def __post_init__(self) -> None:
        # --- Post-init validation ---
        valid_log_levels = ['CRITICAL', 'ERROR', 'WARNING', 'INFO', 'DEBUG']
        if self.LOG_LEVEL.upper() not in valid_log_levels:
            raise ValueError(
                f"Invalid LOG_LEVEL '{self.LOG_LEVEL}'. "
                f"Must be one of {valid_log_levels}"
            )

        if not (0 < self.WEB_PORT <= 65535):
            raise ValueError(f"WEB_PORT must be between 1 and 65535, got {self.WEB_PORT}")
            
        if self.TRACE_MAX_LEN <= 0:
            raise ValueError(f"TRACE_MAX_LEN must be a positive integer, got {self.TRACE_MAX_LEN}")
            
        if self.DATA_RETENTION_HOURS < 0:
            raise ValueError(f"DATA_RETENTION_HOURS cannot be negative, got {self.DATA_RETENTION_HOURS}")


@dataclass(frozen=True)
class RendererConfig:
    """Configuration for rendering backends."""
    CYTOSCAPE_JS_CDN: str = 'https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.21.0/cytoscape.min.js'
    CYTOSCAPE Dagre: str = 'https://cdn.jsdelivr.net/npm/cytoscape-dagre@2.5.0/cytoscape-dagre.min.js'
    D3_JS_CDN: str = 'https://d3js.org/d3.v7.min.js'


# --- Singleton instance for easy import ---
# We use a cached function to ensure it's only instantiated once.
@lru_cache(maxsize=None)
def get_app_config() -> AppConfig:
    """Returns the singleton AppConfig instance."""
    return AppConfig()


@lru_cache(maxsize=None)
def get_renderer_config() -> RendererConfig:
    """Returns the singleton RendererConfig instance."""
    return RendererConfig()


# A single, easy-to-use variable that acts as the global config object.
# For backward compatibility, if the codebase has direct imports.
app_config = get_app_config()
renderer_config = get_renderer_config()
