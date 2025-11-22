"""Data models for the visualizer components.

This module defines the data structures used throughout the application,
including representations for nodes, edges, and the overall graph.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import sys


def _validate_string(value: str, field_name: str) -> str:
    """Validates that a value is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{field_name}' must be a non-empty string.")
    return value.strip()


def _validate_positive_int(value: int, field_name: str) -> int:
    """Validates that a value is a positive integer."""
    if not isinstance(value, int) or value <= 0:
        raise ValueError(f"'{field_name}' must be a positive integer.")
    return value


def _validate_dict(value: Dict[Any, Any], field_name: str) -> Dict[Any, Any]:
    """Validates that a value is a dictionary."""
    if not isinstance(value, dict):
        raise ValueError(f"'{field_name}' must be a dictionary.")
    return value


@dataclass
class Node:
    """Represents a single node in the architecture graph.

    Attributes:
        id: A unique identifier for the node.
        label: A human-readable name for the node.
        type: The type of the node (e.g., 'function', 'class', 'module').
        metadata: Additional information about the node.
        position: The (x, y) coordinates of the node for layout.
    """
    id: str
    label: str
    type: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    position: tuple[float, float] = (0.0, 0.0)

    def __post_init__(self) -> None:
        self.id = _validate_string(self.id, 'id')
        self.label = _validate_string(self.label, 'label')
        self.type = _validate_string(self.type, 'type')
        self.metadata = _validate_dict(self.metadata, 'metadata')

        if not isinstance(self.position, tuple) or len(self.position) != 2:
            raise ValueError("'position' must be a tuple of two floats.")
        if not all(isinstance(coord, (int, float)) for coord in self.position):
            raise ValueError("Both coordinates in 'position' must be numeric.")


@dataclass
class Edge:
    """Represents a connection between two nodes in the graph.

    Attributes:
        source: The ID of the source node.
        target: The ID of the target node.
        label: A label describing the relationship.
        type: The type of edge (e.g., 'call', 'inheritance').
        metadata: Additional information about the edge.
    """
    source: str
    target: str
    label: str
    type: str
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.source = _validate_string(self.source, 'source')
        self.target = _validate_string(self.target, 'target')
        self.label = _validate_string(self.label, 'label')
        self.type = _validate_string(self.type, 'type')
        self.metadata = _validate_dict(self.metadata, 'metadata')


@dataclass
class Graph:
    """Represents the complete architecture graph.

    Attributes:
        nodes: A list of all nodes in the graph.
        edges: A list of all edges in the graph.
        metadata: Global metadata for the graph.
    """
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.nodes, list):
            raise ValueError("'nodes' must be a list.")
        if not isinstance(self.edges, list):
            raise ValueError("'edges' must be a list.")
        if not isinstance(self.metadata, dict):
            raise ValueError("'metadata' must be a dictionary.")

        # Check for duplicate node IDs
        node_ids = [node.id for node in self.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("All node IDs must be unique within a graph.")

    def add_node(self, node: Node) -> None:
        """Adds a node to the graph, ensuring uniqueness of its ID."""
        if not isinstance(node, Node):
            raise TypeError("Can only add Node objects to the graph.")
        if any(n.id == node.id for n in self.nodes):
            raise ValueError(f"Node with ID '{node.id}' already exists.")
        self.nodes.append(node)

    def add_edge(self, edge: Edge) -> None:
        """Adds an edge to the graph after validating source and target nodes."""
        if not isinstance(edge, Edge):
            raise TypeError("Can only add Edge objects to the graph.")
        
        node_ids = {node.id for node in self.nodes}
        if edge.source not in node_ids:
            raise ValueError(f"Source node '{edge.source}' does not exist.")
        if edge.target not in node_ids:
            raise ValueError(f"Target node '{edge.target}' does not exist.")
            
        self.edges.append(edge)

    def find_node(self, node_id: str) -> Optional[Node]:
        """Finds and returns a node by its ID, or None if not found."""
        return next((n for n in self.nodes if n.id == node_id), None)

    def find_edges_for_node(self, node_id: str) -> List[Edge]:
        """Returns a list of all edges connected to a given node ID."""
        return [e for e in self.edges if e.source == node_id or e.target == node_id]


@dataclass
class ExecutionFrame:
    """Represents a single frame in the execution trace.

    Attributes:
        function_name: The name of the function being executed.
        line_number: The line number being executed.
        locals_snapshot: A snapshot of local variables at this point.
        globals_snapshot: A snapshot of global variables at this point.
        event_type: The type of event ('call', 'line', 'return').
        timestamp: The timestamp of when the event occurred.
    """
    function_name: str
    line_number: int
    locals_snapshot: Dict[str, Any] = field(default_factory=dict)
    globals_snapshot: Dict[str, Any] = field(default_factory=dict)
    event_type: str = 'line'
    timestamp: float = 0.0

    def __post_init__(self) -> None:
        self.function_name = _validate_string(self.function_name, 'function_name')
        self.line_number = _validate_positive_int(self.line_number, 'line_number')
        self.event_type = _validate_string(self.event_type, 'event_type')
        self.locals_snapshot = _validate_dict(self.locals_snapshot, 'locals_snapshot')
        self.globals_snapshot = _validate_dict(self.globals_snapshot, 'globals_snapshot')
        
        if not isinstance(self.timestamp, (int, float)) or self.timestamp < 0:
            raise ValueError("'timestamp' must be a non-negative number.")

        if self.event_type not in {'call', 'line', 'return'}:
            raise ValueError("'event_type' must be one of 'call', 'line', or 'return'.")


@dataclass
class PerformanceSnapshot:
    """Represents a snapshot of system performance at a point in time.

    Attributes:
        timestamp: The timestamp of the snapshot.
        cpu_percent: The CPU usage percentage.
        memory_mb: The memory usage in megabytes.
        network_io: A dictionary with network I/O statistics.
    """
    timestamp: float
    cpu_percent: float
    memory_mb: float
    network_io: Dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.timestamp, (int, float)) or self.timestamp < 0:
            raise ValueError("'timestamp' must be a non-negative number.")
        if not (0.0 <= self.cpu_percent <= 100.0):
            raise ValueError("'cpu_percent' must be between 0.0 and 100.0.")
        if not isinstance(self.memory_mb, (int, float)) or self.memory_mb < 0:
            raise ValueError("'memory_mb' must be a non-negative number.")
        self.network_io = _validate_dict(self.network_io, 'network_io')

        for key, value in self.network_io.items():
            if not isinstance(value, int) or value < 0:
                raise ValueError(f"Value for network key '{key}' must be a non-negative integer.")
