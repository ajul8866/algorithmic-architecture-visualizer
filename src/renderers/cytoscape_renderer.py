"""Concrete renderer implementation for the Cytoscape.js library."""

import os
from typing import Dict, Any, List
from jinja2 import Environment, FileSystemLoader, Template

from ..base_renderer import BaseRenderer
from ..data_models import Graph


class CytoscapeRenderer(BaseRenderer):
    """Renders graphs using the Cytoscape.js library.

    This renderer takes a Graph object and formats it into the JSON
    structure expected by Cytoscape.js. It then embeds this data into an
    HTML template that includes the Cytoscape.js library and code to
    render the graph.
    """

    def __init__(self, layout_config: Dict[str, Any] = None, style_config: Dict[str, Any] = None):
        """Initializes the CytoscapeRenderer."""
        super().__init__(layout_config, style_config)
        self.layout_name = self.layout_config.get('name', 'breadthfirst')
        self.template_vars: Dict[str, Any] = {}

    def render_data(self, graph: Graph) -> Dict[str, Any]:
        """Converts a Graph object to a Cytoscape.js elements dictionary.

        Args:
            graph: The Graph object containing nodes and edges.

        Returns:
            A dictionary with 'elements' and 'layout' keys for Cytoscape.js.
        """
        elements: List[Dict[str, Any]] = []

        # Process nodes
        for node in graph.nodes:
            node_style = self._get_node_style(node)
            
            elements.append({
                'data': {
                    'id': node.id,
                    'label': node.label,
                    'type': node.type,
                    'state': node.state,
                    **node.metadata
                },
                'style': node_style
            })

        # Process edges
        for edge in graph.edges:
            edge_style = self._get_edge_style(edge.type)
            elements.append({
                'data': {
                    'id': edge.id,
                    'source': edge.source,
                    'target': edge.target,
                    'label': edge.label,
                    'type': edge.type,
                    **edge.metadata
                },
                'style': edge_style
            })

        return {
            'elements': elements,
            'layout': {
                'name': self.layout_name,
                **{k: v for k, v in self.layout_config.items() if k != 'name'}
            },
            'style': self.style_config
        }

    def generate_html(self, data: Dict[str, Any], template_vars: Dict[str, Any] = None) -> str:
        """Generates an HTML page containing the Cytoscape.js visualization.

        Args:
            data: The formatted data dictionary from `render_data`.
            template_vars: Additional variables for the Jinja2 template.

        Returns:
            A string containing the full HTML.
        """
        template_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir))
        
        try:
            template = env.get_template('visualize.html')
        except Exception:
            # Fallback to a very simple inline template if file not found
            template = Template("""
<!DOCTYPE html>
<html>
<head>
    <title>Architecture Visualization</title>
    <script src="https://unpkg.com/cytoscape@3.21.0/dist/cytoscape.min.js"></script>
    <style>
        #cy { width: 100%; height: 100%; position: absolute; left: 0; top: 0; }
    </style>
</head>
<body>
    <div id="cy"></div>
    <script>
      var cy = cytoscape({
        container: document.getElementById('cy'),
        elements: {{ elements | safe }},
        layout: {{ layout | tojson }},
        style: {{ style | tojson }}
      });
    </script>
</body>
</html>
            """)

        # Prepare variables for template rendering
        final_vars = {
            'elements': data['elements'],
            'layout': data['layout'],
            'style': data.get('style', [])
        }
        if template_vars:
            final_vars.update(template_vars)
            
        return template.render(**final_vars)
