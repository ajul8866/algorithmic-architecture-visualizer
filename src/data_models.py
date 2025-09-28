"""Data models for representing code structure and execution state."""

from typing import Any, Dict, List, Optional, Set
from enum import Enum, auto
import uuid


class NodeType(Enum):
    """Enumeration of possible node types in the graph."""
    FUNCTION = auto()
    CLASS = auto()
    MODULE = auto()
    CALL = auto()
    CONTROL_FLOW = auto()
    ENTRY = auto()
    EXIT = auto()


class EdgeType(Enum):
    """Enumeration of possible edge types in the graph."""
    CALLS = auto()
    DEFINES = auto()
    CONTAINS = auto()
    FLOWS_TO = auto()
    RETURN_VALUE = auto()


class GraphNode:
    """Represents a single node in the architecture graph."""

    def __init__(
        self,
        node_id: Optional[str] = None,
        node_type: NodeType = NodeType.FUNCTION,
        label: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.id = node_id or str(uuid.uuid4())
        self.type = node_type
        self.label = label
        self.metadata = metadata or {}
        self.position = self.metadata.get('position', {'x': 0, 'y': 0})
        
    def to_dict(self) -> Dict[str, Any]:
        """Serialize the node to a dictionary format for rendering."""
        return {
            'data': {
                'id': self.id,
                'type': self.type.name.lower(),
                'label': self.label,
                **self.metadata
            },
            'position': self.position
        }


class GraphEdge:
    """Represents a directed edge between two nodes."""

    def __init__(
        self,
        source_id: str,
        target_id: str,
        edge_type: EdgeType = EdgeType.CALLS,
        label: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.id = str(uuid.uuid4())
        self.source_id = source_id
        self.target_id = target_id
        self.type = edge_type
        self.label = label
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the edge to a dictionary format for rendering."""
        return {
            'data': {
                'id': self.id,
                'source': self.source_id,
                'target': self.target_id,
                'type': self.type.name.lower(),
                'label': self.label,
                **self.metadata
            }
        }


class Graph:
    """Represents the complete architecture graph with nodes and edges."""

    def __init__(self):
        self._nodes: Dict[str, GraphNode] = {}
        self._edges: List[GraphEdge] = []

    def add_node(self, node: GraphNode) -> None:
        """Adds a node to the graph."""
        if node.id in self._nodes:
            raise ValueError(f"Node with ID '{node.id}' already exists.")
        self._nodes[node.id] = node

    def add_edge(self, edge: GraphEdge) -> None:
        """Adds an edge to the graph."""
        if edge.source_id not in self._nodes:
            raise ValueError(f"Source node '{edge.source_id}' does not exist.")
        if edge.target_id not in self._nodes:
            raise ValueError(f"Target node '{edge.target_id}' does not exist.")
        self._edges.append(edge)

    def get_node(self, node_id: str) -> Optional[GraphNode]:
        """Retrieves a node by its ID."""
        return self._nodes.get(node_id)

    def get_nodes(self) -> List[GraphNode]:
        """Returns a list of all nodes in the graph."""
        return list(self._nodes.values())

    def get_edges(self) -> List[GraphEdge]:
        """Returns a list of all edges in the graph."""
        return list(self._edges)

    def to_dict(self) -> Dict[str, List[Dict[str, Any]]]:
        """Serializes the entire graph to a dictionary format for rendering."""
        return {
            'nodes': [node.to_dict() for node in self.get_nodes()],
            'edges': [edge.to_dict() for edge in self.get_edges()]
        }


class SystemMetrics:
    """Data class for system resource metrics."""

    def __init__(
        self,
        cpu_percent: float = 0.0,
        memory_mb: float = 0.0,
        network_io: Optional[Dict[str, int]] = None
    ):
        self.cpu_percent = cpu_percent
        self.memory_mb = memory_mb
        self.network_io = network_io or {'sent': 0, 'recv': 0}


class ExecutionSnapshot:
    """Represents a snapshot of the program state at a point in time."""

    def __init__(
        self,
        timestamp: float,
        active_call_stack: List[str],
        variable_states: Dict[str, Any],
        active_node_id: Optional[str] = None,
        system_metrics: Optional[SystemMetrics] = None
    ):
        self.timestamp = timestamp
        self.active_call_stack = active_call_stack
        self.variable_states = variable_states
        self.active_node_id = active_node_id
        self.system_metrics = system_metrics or SystemMetrics()
