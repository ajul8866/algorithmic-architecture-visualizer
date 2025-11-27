"""Provides the abstract base class for all graph renderers."""

import abc
from typing import Dict, List, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .data_models import Graph, Node


class BaseRenderer(abc.ABC):
    """Abstract base class for rendering system architecture graphs.

    This class defines the common interface that all concrete renderer
    implementations must follow. It handles the generation of a data
    structure suitable for a visualization library, as well as the
    final rendering of that data into a specific output format.

    Attributes:
        layout_config (dict): Configuration for the graph layout.
        style_config (dict): Configuration for node and edge styling.
    """

    def __init__(self, layout_config: Dict[str, Any] = None, style_config: Dict[str, Any] = None):
        """Initializes the BaseRenderer.

        Args:
            layout_config: Optional dictionary for layout options.
            style_config: Optional dictionary for style options.
        """
        self.layout_config = layout_config or {}
        self.style_config = style_config or {}

    @abc.abstractmethod
    def render_data(self, graph: 'Graph') -> Dict[str, Any]:
        """Transforms the internal graph model into a library-specific format.

        Args:
            graph: The Graph object containing nodes and edges to visualize.

        Returns:
            A dictionary containing the data formatted for the target
            visualization library (e.g., Cytoscape.js, D3.js).
        """
        pass

    @abc.abstractmethod
    def generate_html(self, data: Dict[str, Any], template_vars: Dict[str, Any] = None) -> str:
        """Generates a complete, self-contained HTML page for the visualization.

        This method takes the formatted data and embeds it into an HTML
        template, ready to be served or saved as a file.

        Args:
            data: The formatted data dictionary from `render_data`.
            template_vars: Additional variables to pass to the HTML template.

        Returns:
            A string containing the full HTML for the visualization page.
        """
        pass

    def visualize(self, graph: 'Graph', template_vars: Dict[str, Any] = None) -> str:
        """Convenience method to perform the full rendering pipeline.

        This method calls `render_data` and then `generate_html` in sequence
        to produce the final HTML output.

        Args:
            graph: The Graph object to visualize.
            template_vars: Additional variables for the HTML template.

        Returns:
            A string containing the full HTML for the visualization.
        """
        if not graph or not graph.nodes:
            return "<html><body><h1>No graph data to visualize.</h1></body></html>"
            
        formatted_data = self.render_data(graph)
        html_output = self.generate_html(formatted_data, template_vars)
        return html_output

    def _get_node_style(self, node: 'Node') -> Dict[str, Any]:
        """Helper to get the style for a node based on its type and state."""
        base_style = self.style_config.get('default_node_style', {})
        type_style = self.style_config.get(f'{node.type}_style', {})
        state_style = {}
        if node.state:
            state_style = self.style_config.get(f'state_{node.state}_style', {})
        
        # Merge styles, with later styles overriding earlier ones
        return {**base_style, **type_style, **state_style}

    def _get_edge_style(self, edge_type: str) -> Dict[str, Any]:
        """Helper to get the style for an edge based on its type."""
        base_style = self.style_config.get('default_edge_style', {})
        type_style = self.style_config.get(f'edge_{edge_type}_style', {})
        
        return {**base_style, **type_style}
