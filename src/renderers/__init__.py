"""
Renderers package for the Algorithmic Architecture Visualizer.

This package provides different rendering backends for visualizing
parsed code and instrumentation data.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

from .base_renderer import BaseRenderer
from .cytoscape_renderer import CytoscapeRenderer

# Registry for available renderers
RENDERERS: Dict[str, type] = {
    'cytoscape': CytoscapeRenderer,
}

def get_renderer(name: str, **config: Any) -> BaseRenderer:
    """
    Get a renderer instance by name.
    
    Args:
        name: The name of the renderer ('cytoscape').
        config: Configuration options to pass to the renderer.
        
    Returns:
        An instance of the requested renderer.
        
    Raises:
        ValueError: If the renderer name is not found.
    """
    if name not in RENDERERS:
        available = ', '.join(RENDERERS.keys())
        raise ValueError(f"Unknown renderer '{name}'. Available renderers: {available}")
    
    renderer_class = RENDERERS[name]
    return renderer_class(**config)

def list_available_renderers() -> List[str]:
    """
    Get a list of all available renderer names.
    
    Returns:
        A list of renderer names.
    """
    return list(RENDERERS.keys())
