"""Renderers for converting processed data into visualization formats."""

import uuid
from typing import List, Dict, Any

from .logger import get_logger
from .data_models import VisualizationData, ASTNode, PerformanceSnapshot


class CytoscapeRenderer:
    """Renders visualization data into the Cytoscape.js JSON format.

    This class takes a VisualizationData object, which contains AST nodes,
    runtime data, and performance data, and transforms it into a list of
    elements (nodes and edges) compatible with Cytoscape.js for rendering.
    """

    def __init__(self, data: VisualizationData):
        """Initializes the renderer with processed data.
        
        Args:
            data (VisualizationData): The complete data model to render.
        """
        if not isinstance(data, VisualizationData):
            raise TypeError("CytoscapeRenderer requires a VisualizationData instance.")
        self.data = data
        self.logger = get_logger(self.__class__.__name__)
        self.elements = {}

    def render_graph(self) -> List[Dict[str, Any]]:
        """Generates the full graph as a list of Cytoscape elements.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries, where each dictionary
            represents a node or an edge for Cytoscape.js.
        """
        self.logger.info("Rendering graph for Cytoscape.js...")
        self._render_nodes()
        self._render_edges()
        # Return the values of the dictionary as the final list
        return list(self.elements.values())

    def _render_nodes(self):
        """Creates Cytoscape node elements from AST and runtime data."""
        # Map AST nodes to Cytoscape nodes
        for node in self.data.ast_nodes:
            if not isinstance(node, ASTNode):
                self.logger.warning(f"Skipping invalid AST node: {node}")
                continue
            
            cytoscape_node = {
                'group': 'nodes',
                'data': {
                    'id': node.id,
                    'label': node.name,
                    'type': node.node_type,
                    'sourceFile': node.file_path,
                    # Store additional data for UI tooltips or panels
                    'ast': node.to_dict()
                }
            }
            self.elements[node.id] = cytoscape_node

        # TODO: In a future commit, we will add nodes for variable states,
        # function calls, etc., from the runtime_data list.

    def _render_edges(self):
        """Creates Cytoscape edge elements from control flow information."""
        for edge in self.data.ast_edges:
            if not isinstance(edge, tuple) or len(edge) != 3:
                self.logger.warning(f"Skipping invalid AST edge: {edge}")
                continue

            source_id, target_id, edge_type = edge
            edge_id = str(uuid.uuid4())  # Generate a unique ID for the edge

            # Basic edge structure
            cytoscape_edge = {
                'group': 'edges',
                'data': {
                    'id': edge_id,
                    'source': source_id,
                    'target': target_id,
                    'type': edge_type
                }
            }

            # Add styling hints based on the type of relationship
            if edge_type == 'child':
                cytoscape_edge['data']['class'] = 'child-edge'
            elif edge_type == 'next':
                cytoscape_edge['data']['class'] = 'next-edge'
            elif edge_type == 'call':
                cytoscape_edge['data']['class'] = 'call-edge'
            
            # Use a compound key to avoid overwriting edges with the same source/target but different types
            edge_key = f"{source_id}-{target_id}-{edge_type}"
            self.elements[edge_key] = cytoscape_edge

        # TODO: In a future commit, we will add edges based on runtime data,
        # such as the actual sequence of function calls.