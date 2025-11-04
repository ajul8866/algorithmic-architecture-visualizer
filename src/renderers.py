"""Renderer module for generating visualizations."""

import json
import logging
from typing import Dict, Any, List
from src.data_models import GraphNode, GraphEdge

logger = logging.getLogger(__name__)


class CytoscapeRenderer:
    """Renders the architecture graph using Cytoscape.js data format."""

    def render(self, nodes: List[GraphNode], edges: List[GraphEdge]) -> Dict[str, Any]:
        """Renders the graph data into a Cytoscape-compatible JSON format.
        
        Args:
            nodes: A list of graph nodes from the parsed AST.
            edges: A list of graph edges representing control flow.
            
        Returns:
            A dictionary formatted for Cytoscape.js initialization.
        """
        if not isinstance(nodes, list) or not isinstance(edges, list):
            raise TypeError("Nodes and edges must be provided as lists.")

        logger.info("Rendering %d nodes and %d edges for Cytoscape.js", len(nodes), len(edges))

        cytoscape_nodes = self._format_nodes(nodes)
        cytoscape_edges = self._format_edges(edges)
        
        style = self._generate_style()
        layout = self._generate_layout()
        
        return {
            "elements": cytoscape_nodes + cytoscape_edges,
            "style": style,
            "layout": layout
        }

    def _format_nodes(self, nodes: List[GraphNode]) -> List[Dict[str, Any]]:
        """Converts GraphNode objects to Cytoscape element format."""
        formatted_nodes = []
        for node in nodes:
            if not isinstance(node, GraphNode):
                logger.warning("Skipping invalid node item: %s", node)
                continue
            formatted_nodes.append({
                "data": {
                    "id": node.id,
                    "label": node.label,
                    "type": node.type,
                    "details": node.metadata
                }
            })
        return formatted_nodes

    def _format_edges(self, edges: List[GraphEdge]) -> List[Dict[str, Any]]:
        """Converts GraphEdge objects to Cytoscape element format."""
        formatted_edges = []
        for edge in edges:
            if not isinstance(edge, GraphEdge):
                logger.warning("Skipping invalid edge item: %s", edge)
                continue
            formatted_edges.append({
                "data": {
                    "id": edge.id,
                    "source": edge.source,
                    "target": edge.target,
                    "label": edge.label,
                    "type": edge.type
                }
            })
        return formatted_edges

    def _generate_style(self) -> List[Dict[str, Any]]:
        """Generates the default style for the graph visualization."""
        return [
            {
                "selector": "node",
                "style": {
                    "background-color": "#666",
                    "label": "data(label)",
                    "text-valign": "center",
                    "text-halign": "center",
                    "color": "white",
                    "width": 60,
                    "height": 60,
                    "font-size": "12px"
                }
            },
            {
                "selector": "edge",
                "style": {
                    "width": 2,
                    "line-color": "#ccc",
                    "target-arrow-color": "#ccc",
                    "target-arrow-shape": "triangle",
                    "curve-style": "bezier",
                    "label": "data(label)",
                    "font-size": "10px",
                    "color": "black"
                }
            },
            {
                "selector": "node[type='function']",
                "style": {
                    "background-color": "#0074D9"
                }
            },
            {
                "selector": "node[type='class']",
                "style": {
                    "background-color": "#2ECC40"
                }
            },
            {
                "selector": "node[type='variable']",
                "style": {
                    "background-color": "#FF851B"
                }
            }
        ]

    def _generate_layout(self) -> Dict[str, Any]:
        """Generates the default layout configuration."""
        return {
            "name": "dagre",
            "rankDir": "TB",
            "align": "UL",
            "fit": True,
            "padding": 30,
            "spacingFactor": 1.05,
            "nodeRepulsion": 100000
        }

    def render_to_json(self, nodes: List[GraphNode], edges: List[GraphEdge]) -> str:
        """Renders the graph and returns it as a JSON string."""
        graph_data = self.render(nodes, edges)
        return json.dumps(graph_data, indent=2)
