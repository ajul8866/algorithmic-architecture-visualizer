"""
Configuration management for the Algorithmic Architecture Visualizer.

This module defines and manages global configuration settings for the
application, including renderer-specific options.
"""

import os
from typing import Dict, Any, Optional

# Default configuration settings
DEFAULT_CONFIG = {
    'renderer': {
        'name': 'cytoscape',
        'options': {
            'layout': {
                'name': 'dagre',
                'directed': True,
                'padding': 20
            },
            'style': [
                {
                    'selector': 'node',
                    'style': {
                        'background-color': '#66ccff',
                        'label': 'data(label)',
                        'text-valign': 'center',
                        'text-halign': 'center',
                        'color': 'white',
                        'text-outline-width': 2,
                        'text-outline-color': '#005580'
                    }
                },
                {
                    'selector': 'edge',
                    'style': {
                        'width': 2,
                        'line-color': '#ccc',
                        'target-arrow-color': '#ccc',
                        'target-arrow-shape': 'triangle'
                    }
                }
            ]
        }
    },
    'instrumentation': {
        'track_variables': True,
        'track_memory': True,
        'track_cpu': False,
    },
    'logging': {
        'level': 'INFO',
        'format': '[%(asctime)s] %(levelname)s: %(message)s'
    },
    'web': {
        'host': '127.0.0.1',
        'port': 8080,
        'debug': False
    }
}

class Config:
    """
    Manages application configuration.
    
    Configuration can be loaded from environment variables, 
    config files, or passed as a dictionary.
    """
    
    _instance: Optional['Config'] = None
    _config: Dict[str, Any]
    
    def __new__(cls) -> 'Config':
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._config = DEFAULT_CONFIG.copy()
            cls._instance._load_from_env()
        return cls._instance
    
    def _load_from_env(self) -> None:
        """Loads configuration from environment variables."""
        self.set('renderer.name', os.environ.get('AAV_RENDERER', DEFAULT_CONFIG['renderer']['name']))
        self.set('web.port', int(os.environ.get('AAV_PORT', DEFAULT_CONFIG['web']['port'])))
        self.set('web.host', os.environ.get('AAV_HOST', DEFAULT_CONFIG['web']['host']))
        self.set('web.debug', os.environ.get('AAV_DEBUG', str(DEFAULT_CONFIG['web']['debug'])).lower() == 'true')
        self.set('logging.level', os.environ.get('AAV_LOG_LEVEL', DEFAULT_CONFIG['logging']['level']))
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value using a dot-separated key.
        
        Args:
            key: The configuration key (e.g., 'renderer.options.style').
            default: The value to return if the key is not found.
            
        Returns:
            The configuration value.
        """
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any) -> None:
        """
        Set a configuration value using a dot-separated key.
        
        Args:
            key: The configuration key (e.g., 'renderer.options.style').
            value: The value to set.
        """
        keys = key.split('.')
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
    
    def update(self, updates: Dict[str, Any]) -> None:
        """
        Update configuration with a dictionary of values.
        
        Args:
            updates: A dictionary of configuration updates.
        """
        for key, value in updates.items():
            self.set(key, value)

# Global configuration instance
config = Config()
