"""
Cytoscape.js renderer for visualizing architecture and execution flow.

This module provides a concrete implementation of the BaseRenderer for generating
Cytoscape.js compatible JSON data structures for graph visualization.
"""

import json
import uuid
from typing import Dict, Any, List, Set, Optional

from src.base_renderer import BaseRenderer
from src.data_models import FunctionNode, CallNode, ExecutionSnapshot
from src.logger import get_logger

logger = get_logger(__name__)


class CytoscapeRenderer(BaseRenderer):
    """
    Renders code architecture and execution data using the Cytoscape.js format.

    The output is a dictionary matching Cytoscape.js 'elements' specification,
    which includes nodes and edges with data for positioning, styling, and interaction.
    """

    def __init__(self, layout_name: str = 'dagre'):
        """
        Initializes the renderer with a specified layout.

        Args:
            layout_name (str): The name of the Cytoscape.js layout to use.
                                Defaults to 'dagre' for directed graphs.
        """
        super().__init__()
        self.layout_name = layout_name
        self.node_id_map: Dict[str, str] = {}  # Maps unique identifiers to Cytoscape node IDs
        self.edge_id_map: Dict[str, str] = {}  # Maps unique identifiers to Cytoscape edge IDs

    def _generate_cytoscape_id(self, prefix: str, identifier: str) -> str:
        """Generates a unique ID for Cytoscape elements."""
        return f"{prefix}-{identifier}-{uuid.uuid4()}"

    def render_architecture(self, functions: List[FunctionNode]) -> Dict[str, Any]:
        """
        Renders the static code architecture as a Cytoscape elements object.

        Args:
            functions (List[FunctionNode]): A list of function data models.

        Returns:
            Dict[str, Any]: A dictionary formatted for Cytoscape.js initialization.
        """
        logger.info(f"Rendering architecture with {len(functions)} functions.")
        self._clear_maps()
        
        elements: List[Dict[str, Any]] = []
        processed_calls: Set[str] = set()

        for func in functions:
            # Create a node for each function
            node_id = self._generate_cytoscape_id('func', func.id)
            self.node_id_map[func.id] = node_id
            
            node_data = {
                'id': node_id,
                'label': func.name,
                'type': 'function',
                'source_file': func.source_file,
                'start_line': func.start_line,
                'end_line': func.end_line,
                'complexity': func.complexity,
                'docstring': func.docstring,
                'args': func.args,
                'returns': func.returns,
                'classes': 'function-node',
                'data': func.__dict__ # Store full data model for popups
            }
            elements.append({'data': node_data})

            # Create edges for function calls
            for call_target_id in func.calls:
                edge_key = f"{func.id}-{call_target_id}"
                if edge_key not in processed_calls:
                    source_id = self.node_id_map.get(func.id)
                    target_id = self.node_id_map.get(call_target_id)
                    if target_id:
                        # If target hasn't been processed yet, create a placeholder ID
                        # to be replaced when its node is created.
                        if not target_id:
                            target_id = self._generate_cytoscape_id('func', call_target_id)
                            self.node_id_map[call_target_id] = target_id
                        
                        edge_id = self._generate_cytoscape_id('edge', edge_key)
                        self.edge_id_map[edge_key] = edge_id
                        
                        edge_data = {
                            'id': edge_id,
                            'source': source_id,
                            'target': target_id,
                            'label': 'calls',
                            'type': 'static-call',
                            'classes': 'static-call-edge'
                        }
                        elements.append({'data': edge_data})
                        processed_calls.add(edge_key)

        return self._build_cytoscape_graph(elements)

    def render_execution(self, snapshots: List[ExecutionSnapshot]) -> Dict[str, Any]:
        """
        Renders a sequence of execution snapshots as an animated graph.

        Args:
            snapshots (List[ExecutionSnapshot]): A list of execution data models.

        Returns:
            Dict[str, Any]: A dictionary with elements and timeline data for animation.
        """
        logger.info(f"Rendering execution with {len(snapshots)} snapshots.")
        self._clear_maps()
        
        # For execution rendering, nodes represent calls and edges represent the stack.
        elements: List[Dict[str, Any]] = []
        timeline: List[Dict[str, Any]] = []
        processed_nodes: Set[str] = set()
        processed_edges: Set[str] = set()

        for i, snapshot in enumerate(snapshots):
            timeline_event = {'step': i, 'elements': {'add': [], 'remove': [], 'update': []}}

            active_stack_node_ids = []
            for call_node in snapshot.call_stack:
                call_id = self._generate_cytoscape_id('call', call_node.id)
                func_id = call_node.function_id
                func_node_id = self._generate_cytoscape_id('func', func_id)

                # If the function node doesn't exist, create it first
                if func_node_id not in self.node_id_map and func_id not in processed_nodes:
                    self.node_id_map[func_id] = func_node_id
                    func_node_data = {
                        'id': func_node_id,
                        'label': call_node.function_name,
                        'type': 'function',
                        'classes': 'function-node-in-execution'
                    }
                    # Add to the main elements list, not just the timeline
                    elements.append({'data': func_node_data})
                    processed_nodes.add(func_id)

                # Create node for the specific call instance
                if call_id not in self.node_id_map:
                    self.node_id_map[call_node.id] = call_id
                    node_data = {
                        'id': call_id,
                        'label': f"Call {call_node.id[:8]}...\n{call_node.function_name}",
                        'parent': self.node_id_map[func_id],
                        'type': 'call-instance',
                        'timestamp': call_node.timestamp,
                        'classes': 'call-node'
                    }
                    elements.append({'data': node_data})
                    timeline_event['elements']['add'].append({'data': node_data})

                active_stack_node_ids.append(call_id)

            # Create edges to represent the call stack hierarchy for this step
            for j in range(len(active_stack_node_ids) - 1):
                source_id = active_stack_node_ids[j]
                target_id = active_stack_node_ids[j+1]
                edge_key = f"{source_id}-{target_id}"
                if edge_key not in self.edge_id_map:
                    edge_id = self._generate_cytoscape_id('edge', edge_key)
                    self.edge_id_map[edge_key] = edge_id
                    edge_data = {
                        'id': edge_id,
                        'source': source_id,
                        'target': target_id,
                        'type': 'stack-call',
                        'classes': 'stack-call-edge'
                    }
                    elements.append({'data': edge_data})
                    timeline_event['elements']['add'].append({'data': edge_data})

            # Mark the top of the call stack as 'active'
            if active_stack_node_ids:
                active_node_id = active_stack_node_ids[-1]
                timeline_event['elements']['update'].append({
                    'selector': f'node[id="{active_node_id}"]',
                    'data': {'active': True}
                })

            timeline.append(timeline_event)

        return self._build_cytoscape_graph(elements, timeline=timeline)

    def render_performance(self, performance_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Renders performance data as metadata to be correlated with nodes.

        Args:
            performance_data (Dict[str, Any]): Performance metrics.

        Returns:
            Dict[str, Any]: A dictionary containing the performance data.
        """
        # This renderer doesn't directly create visual elements for performance.
        # Instead, it structures the data to be easily accessible by the front-end.
        logger.info("Preparing performance data for visualization.")
        return {'performance_metrics': performance_data}

    def _clear_maps(self) -> None:
        """Resets the internal node and edge ID maps."""
        self.node_id_map.clear()
        self.edge_id_map.clear()

    def _build_cytoscape_graph(self, elements: List[Dict[str, Any]], 
                               timeline: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Assembles the final Cytoscape.js graph structure.

        Args:
            elements (List[Dict[str, Any]]): The list of node and edge elements.
            timeline (Optional[List[Dict[str, Any]]]): Timeline data for animations.

        Returns:
            Dict[str, Any]: The complete graph definition for Cytoscape.js.
        """
        graph_data = {
            'elements': elements,
            'style': self._get_default_style(),
            'layout': {'name': self.layout_name}
        }
        if timeline:
            graph_data['timeline'] = timeline
        return graph_data

    def _get_default_style(self) -> List[Dict[str, Any]]:
        """Returns the default style sheet for the graph."""
        return [
            {
                'selector': 'node',
                'style': {
                    'background-color': '#666',
                    'label': 'data(label)',
                    'text-valign': 'center',
                    'text-halign': 'center',
                    'color': '#fff',
                    'shape': 'roundrectangle',
                    'width': 'label',
                    'height': 'label',
                    'padding': '10px'
                }
            },
            {
                'selector': 'edge',
                'style': {
                    'curve-style': 'bezier',
                    'target-arrow-shape': 'triangle',
                    'target-arrow-color': '#ccc',
                    'line-color': '#ccc',
                    'width': 2
                }
            },
            {
                'selector': '.function-node',
                'style': {
                    'background-color': '#0074D9',
                    'shape': 'rectangle',
                    'width': 150,
                    'height': 50
                }
            },
            {
                'selector': '.function-node-in-execution',
                'style': {
                    'background-color': '#2ECC40',
                    'shape': 'rectangle',
                    'opacity': 0.7
                }
            },
            {
                'selector': '.call-node',
                'style': {
                    'background-color': '#FF851B',
                    'shape': 'ellipse',
                    'width': 120,
                    'height': 40,
                    'text-wrap': 'wrap'
                }
            },
            {
                'selector': '.static-call-edge',
                'style': {
                    'line-style': 'dashed',
                    'line-color': '#AAAAAA'
                }
            },
            {
                'selector': '.stack-call-edge',
                'style': {
                    'line-color': '#FF4136',
                    'width': 3
                }
            },
            {
                'selector': 'node[active="true"]',
                'style': {
                    'background-color': '#FFDC00',
                    'border-width': 3,
                    'border-color': '#FF851B',
                    'width': 150,
                    'height': 50
                }
            }
        ]
