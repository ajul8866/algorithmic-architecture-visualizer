"""Factory for creating and managing graph renderer instances."""

from typing import Dict, Any, Type

from .base_renderer import BaseRenderer
from .renderers.cytoscape_renderer import CytoscapeRenderer

class RendererFactory:
    """Factory class for creating renderer instances."""

    _renderers: Dict[str, Type[BaseRenderer]] = {
        'cytoscape': CytoscapeRenderer,
    }

    @classmethod
    def create_renderer(
        cls,
        renderer_name: str,
        layout_config: Dict[str, Any] = None,
        style_config: Dict[str, Any] = None
    ) -> BaseRenderer:
        """Creates a renderer instance based on the provided name.

        Args:
            renderer_name: The name of the renderer to create (e.g., 'cytoscape').
            layout_config: Optional configuration for the graph layout.
            style_config: Optional configuration for node and edge styling.

        Returns:
            An instance of the specified renderer.

        Raises:
            ValueError: If the renderer_name is not registered.
        """
        renderer_name = renderer_name.lower()
        if renderer_name not in cls._renderers:
            available_renderers = ", ".join(cls._renderers.keys())
            raise ValueError(
                f"Unknown renderer '{renderer_name}'. "
                f"Available renderers are: {available_renderers}"
            )
        
        renderer_class = cls._renderers[renderer_name]
        return renderer_class(layout_config=layout_config, style_config=style_config)

    @classmethod
    def register_renderer(cls, name: str, renderer_class: Type[BaseRenderer]):
        """Registers a new renderer class.

        This allows for extending the visualizer with custom renderers
        without modifying the factory code.

        Args:
            name: The name to register the renderer under.
            renderer_class: The renderer class to register.
        """
        cls._renderers[name] = renderer_class

