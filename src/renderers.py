"""Renderers for visualizing code architecture and execution flow."""

import json
import logging
from typing import Dict, Any, List, Optional

from .data_models import ExecutionGraph, GraphNode

logger = logging.getLogger(__name__)


class GraphRenderer:
    """Base class for rendering execution graphs."""

    def render(self, graph: ExecutionGraph) -> str:
        """Render the graph to a specific format.
        
        Args:
            graph: The execution graph to render
            
        Returns:
            String representation of the rendered graph
        """
        raise NotImplementedError


class CytoscapeRenderer(GraphRenderer):
    """Renderer for Cytoscape.js format."""

    def render(self, graph: ExecutionGraph) -> str:
        """Render the graph to Cytoscape.js JSON format.
        
        Args:
            graph: The execution graph to render
            
        Returns:
            JSON string compatible with Cytoscape.js
        """
        logger.info("Rendering graph with %d nodes and %d edges",
                   len(graph.nodes), len(graph.edges))
        
        if not graph.nodes and not graph.edges:
            logger.warning("Attempted to render an empty graph")
            return json.dumps({"elements": {"nodes": [], "edges": []}})

        elements = {
            "nodes": [
                {
                    "data": {
                        "id": node.id,
                        "label": node.label,
                        "type": node.type,
                        "code": node.code or "",
                        "status": node.status,
                        "execution_count": node.execution_count,
                        "execution_time": node.execution_time
                    }
                }
                for node in graph.nodes
            ],
            "edges": [
                {
                    "data": {
                        "id": edge.id,
                        "source": edge.source,
                        "target": edge.target,
                        "label": edge.label,
                        "type": edge.type,
                        "call_count": edge.call_count
                    }
                }
                for edge in graph.edges
            ]
        }

        style = self._get_default_style()
        
        layout = self._get_layout()

        output = {
            "elements": elements,
            "style": style,
            "layout": layout
        }

        return json.dumps(output)

    def _get_default_style(self) -> List[Dict[str, Any]]:
        """Get default styling for the graph."""
        return [
            {
                "selector": "node",
                "style": {
                    "background-color": "#666",
                    "label": "data(label)",
                    "text-valign": "center",
                    "color": "white",
                    "width": "60px",
                    "height": "60px"
                }
            },
            {
                "selector": "edge",
                "style": {
                    "width": 3,
                    "line-color": "#ccc",
                    "target-arrow-color": "#ccc",
                    "curve-style": "bezier"
                }
            },
            {
                "selector": "node[type='function']",
                "style": {
                    "background-color": "#6fb1fc",
                    "shape": "rectangle"
                }
            },
            {
                "selector": "node[type='variable']",
                "style": {
                    "background-color": "#f5b461",
                    "shape": "ellipse"
                }
            },
            {
                "selector": "node[status='active']",
                "style": {
                    "background-color": "#ff6b6b",
                    "border-width": 3,
                    "border-color": "#333"
                }
            }
        ]

    def _get_layout(self) -> Dict[str, Any]:
        """Get default layout configuration."""
        return {
            "name": "dagre",
            "rankDir": "TB",
            "align": "UL",
            "fit": True,
            "padding": 30,
            "spacingFactor": 1.3,
            "nodeSep": 50,
            "edgeSep": 10
        }


class D3Renderer(GraphRenderer):
    """Renderer for D3.js force-directed graph format."""

    def render(self, graph: ExecutionGraph) -> str:
        """Render the graph to D3.js JSON format.
        
        Args:
            graph: The execution graph to render
            
        Returns:
            JSON string compatible with D3.js
        """
        logger.info("Rendering graph with %d nodes and %d edges",
                   len(graph.nodes), len(graph.edges))
        
        if not graph.nodes and not graph.edges:
            logger.warning("Attempted to render an empty graph")
            return json.dumps({"nodes": [], "links": []})

        nodes = [
            {
                "id": node.id,
                "label": node.label,
                "type": node.type,
                "code": node.code or "",
                "status": node.status,
                "execution_count": node.execution_count,
                "execution_time": node.execution_time
            }
            for node in graph.nodes
        ]

        links = [
            {
                "source": edge.source,
                "target": edge.target,
                "value": edge.call_count,
                "label": edge.label,
                "type": edge.type
            }
            for edge in graph.edges
        ]

        output = {
            "nodes": nodes,
            "links": links
        }

        return json.dumps(output)
