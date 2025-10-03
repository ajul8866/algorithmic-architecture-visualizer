"""
Configuration module for the algorithmic architecture visualizer.

This module handles configuration settings, defaults, and validation.
"""

import os
import json
import yaml
from pathlib import Path
from typing import Any, Dict, Optional

from .logger import get_logger

logger = get_logger(__name__)


class Config:
    """Configuration management class."""
    
    DEFAULT_CONFIG = {
        'visualization': {
            'layout_engine': 'cose',  # cytoscape layout algorithm
            'node_size': 30,
            'edge_width': 2,
            'animation_speed': 1.0,
            'max_nodes': 1000,
            'highlight_active_nodes': True,
            'show_variable_values': True,
            'collapse_subgraphs': False
        },
        'instrumentation': {
            'track_variables': True,
            'track_call_stack': True,
            'track_performance': True,
            'patch_builtins': False,
            'max_var_size': 10240,  # 10KB
            'sampling_interval': 0.1,
            'max_stack_depth': 50,
            'track_threads': True
        },
        'performance': {
            'memory_sampling_interval': 0.1,
            'cpu_sampling_interval': 0.5,
            'track_memory': True,
            'track_cpu': False,
            'gc_before_tracking': True
        },
        'web': {
            'host': 'localhost',
            'port': 8080,
            'debug': False,
            'auto_open_browser': True,
            'websocket_port': 8081,
            'static_files_dir': 'static',
            'template_dir': 'templates'
        },
        'logging': {
            'level': 'INFO',
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            'file': 'visualizer.log',
            'console': True
        },
        'ast_parsing': {
            'include_docstrings': False,
            'include_comments': False,
            'resolve_imports': True,
            'follow_symlinks': False,
            'exclude_patterns': [
                '*.pyc',
                '*_pb2.py',  # Protocol buffers
                'test_*.py',
                '*/test/*',
                '*/tests/*'
            ]
        }
    }
    
    def __init__(self, config_file: Optional[str] = None):
        """Initialize configuration.
        
        Args:
            config_file: Optional path to configuration file
        """
        self._config = self.DEFAULT_CONFIG.copy()
        self._config_file = config_file
        
        # Load configuration from file if provided
        if config_file:
            self.load_from_file(config_file)
        
        # Override with environment variables
        self._load_from_env()
    
    def _load_from_env(self) -> None:
        """Load configuration from environment variables."""
        env_prefix = 'VISUALIZER_'
        
        for key, value in os.environ.items():
            if key.startswith(env_prefix):
                config_key = key[len(env_prefix):].lower().replace('_', '.')
                self.set(config_key, value)
    
    def load_from_file(self, config_file: str) -> None:
        """Load configuration from a file.
        
        Args:
            config_file: Path to configuration file (JSON or YAML)
        """
        config_path = Path(config_file)
        
        if not config_path.exists():
            logger.warning(f"Configuration file not found: {config_file}")
            return
        
        try:
            with open(config_path, 'r') as f:
                if config_path.suffix.lower() in ('.yaml', '.yml'):
                    loaded_config = yaml.safe_load(f)
                elif config_path.suffix.lower() == '.json':
                    loaded_config = json.load(f)
                else:
                    raise ValueError(f"Unsupported config file format: {config_path.suffix}")
            
            # Merge with default configuration
            self._merge_config(loaded_config)
            logger.info(f"Loaded configuration from {config_file}")
            
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
    
    def _merge_config(self, loaded_config: Dict[str, Any]) -> None:
        """Merge loaded configuration with default configuration."""
        def merge_dict(base: Dict, update: Dict) -> None:
            for key, value in update.items():
                if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                    merge_dict(base[key], value)
                else:
                    base[key] = value
        
        merge_dict(self._config, loaded_config)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value.
        
        Args:
            key: Configuration key (supports dot notation, e.g., 'web.port')
            default: Default value if key not found
        
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any) -> None:
        """Set a configuration value.
        
        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        keys = key.split('.')
        config = self._config
        
        # Navigate to the parent of the target key
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # Convert string values to appropriate types
        if isinstance(value, str):
            value = self._convert_value(value)
        
        config[keys[-1]] = value
    
    def _convert_value(self, value: str) -> Any:
        """Convert string value to appropriate type."""
        # Boolean conversion
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        
        # Integer conversion
        try:
            return int(value)
        except ValueError:
            pass
        
        # Float conversion
        try:
            return float(value)
        except ValueError:
            pass
        
        # Return as string
        return value
    
    def to_dict(self) -> Dict[str, Any]:
        """Get configuration as dictionary."""
        return self._config.copy()
    
    def save_to_file(self, config_file: str) -> None:
        """Save current configuration to file.
        
        Args:
            config_file: Path to save configuration
        """
        config_path = Path(config_file)
        
        try:
            with open(config_path, 'w') as f:
                if config_path.suffix.lower() in ('.yaml', '.yml'):
                    yaml.dump(self._config, f, default_flow_style=False, indent=2)
                elif config_path.suffix.lower() == '.json':
                    json.dump(self._config, f, indent=2)
                else:
                    raise ValueError(f"Unsupported config file format: {config_path.suffix}")
            
            logger.info(f"Saved configuration to {config_file}")
            
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
    
    def validate(self) -> bool:
        """Validate configuration values.
        
        Returns:
            True if configuration is valid
        """
        valid = True
        
        # Validate web configuration
        web_port = self.get('web.port')
        if not isinstance(web_port, int) or web_port < 1 or web_port > 65535:
            logger.error("Invalid web port: must be an integer between 1 and 65535")
            valid = False
        
        # Validate instrumentation configuration
        max_var_size = self.get('instrumentation.max_var_size')
        if not isinstance(max_var_size, int) or max_var_size < 0:
            logger.error("Invalid max_var_size: must be a non-negative integer")
            valid = False
        
        # Validate performance sampling intervals
        memory_interval = self.get('performance.memory_sampling_interval')
        if memory_interval <= 0:
            logger.error("memory_sampling_interval must be positive")
            valid = False
        
        return valid


# Global configuration instance
config = Config(os.environ.get('VISUALIZER_CONFIG'))
