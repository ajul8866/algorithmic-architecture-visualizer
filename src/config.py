# Configuration settings for the algorithmic-architecture-visualizer

import os
from typing import Dict, List, Optional


class Config:
    """Global configuration class for the application."""

    def __init__(self):
        """Initialize configuration with default and environment variable values."""
        # Server settings
        self.host = os.getenv('AAV_HOST', '127.0.0.1')
        self.port = int(os.getenv('AAV_PORT', 8080))
        self.debug = os.getenv('AAV_DEBUG', 'False').lower() == 'true'

        # Instrumentation settings
        self.max_stack_depth = int(os.getenv('AAV_MAX_STACK_DEPTH', 100))
        self.trace_libraries = os.getenv('AAV_TRACE_LIBRARIES', 'False').lower() == 'true'
        self.excluded_modules = os.getenv('AAV_EXCLUDED_MODULES', 'unittest,threading,multiprocessing').split(',')

        # Resource monitoring settings
        self.resource_monitoring_enabled = os.getenv('AAV_RESOURCE_MONITORING_ENABLED', 'True').lower() == 'true'
        self.cpu_usage_interval = float(os.getenv('AAV_CPU_USAGE_INTERVAL', 0.5))
        self.memory_usage_interval = float(os.getenv('AAV_MEMORY_USAGE_INTERVAL', 0.5))

        # Visualization settings
        self.animation_speed = float(os.getenv('AAV_ANIMATION_SPEED', 1.0))
        self.max_graph_nodes = int(os.getenv('AAV_MAX_GRAPH_NODES', 5000))

        # Storage settings
        self.cache_dir = os.getenv('AAV_CACHE_DIR', os.path.join(os.path.expanduser('~'), '.aav_cache'))

        # Initialize cache directory if it doesn't exist
        os.makedirs(self.cache_dir, exist_ok=True)

    def update(self, **kwargs) -> None:
        """Update configuration values.

        Args:
            **kwargs: Configuration keys and values to update.
        """
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
            else:
                raise ValueError(f"Unknown configuration key: {key}")

    def get(self, key: str, default=None):
        """Get a configuration value.

        Args:
            key: The configuration key to retrieve.
            default: The default value if the key is not found.

        Returns:
            The configuration value or default.
        """
        return getattr(self, key, default)

    def to_dict(self) -> Dict:
        """Return a dictionary representation of the configuration.

        Returns:
            A dictionary containing all configuration values.
        """
        return {
            'host': self.host,
            'port': self.port,
            'debug': self.debug,
            'max_stack_depth': self.max_stack_depth,
            'trace_libraries': self.trace_libraries,
            'excluded_modules': self.excluded_modules,
            'resource_monitoring_enabled': self.resource_monitoring_enabled,
            'cpu_usage_interval': self.cpu_usage_interval,
            'memory_usage_interval': self.memory_usage_interval,
            'animation_speed': self.animation_speed,
            'max_graph_nodes': self.max_graph_nodes,
            'cache_dir': self.cache_dir
        }


# Global configuration instance
config = Config()
