"""Data models for the algorithmic architecture visualizer.

This module defines the core data structures used to represent
parsed code, execution traces, and visualization elements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Union
import uuid


@dataclass
class Position:
    """Represents a location in source code."""
    line: int
    column: int

    def __str__(self):
        return f"{self.line}:{self.column}"


@dataclass
class SourceLocation:
    """Represents a range in source code with a start and end position."""
    start: Position
    end: Position
    source_file: str

    def __post_init__(self):
        if not isinstance(self.start, Position):
            self.start = Position(**self.start)
        if not isinstance(self.end, Position):
            self.end = Position(**self.end)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "start": self.start.__dict__,
            "end": self.end.__dict__,
            "source_file": self.source_file
        }


@dataclass
class ASTNode:
    """Represents a node in the Abstract Syntax Tree."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    node_type: str = ""  # e.g., 'FunctionDef', 'Call', 'Name'
    name: Optional[str] = None
    value: Optional[Any] = None  # For constants
    children_ids: List[str] = field(default_factory=list)
    location: Optional[SourceLocation] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if self.location and not isinstance(self.location, SourceLocation):
            self.location = SourceLocation(**self.location)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "node_type": self.node_type,
            "name": self.name,
            "value": self.value,
            "children_ids": self.children_ids,
            "location": self.location.to_dict() if self.location else None,
            "metadata": self.metadata
        }


@dataclass
class Edge:
    """Represents a connection between two nodes in a graph."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source: str = ""
    target: str = ""
    edge_type: str = ""  # e.g., 'child_of', 'calls', 'fl_to'
    label: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "edge_type": self.edge_type,
            "label": self.label,
            "metadata": self.metadata
        }


@dataclass
class Graph:
    """A collection of nodes and edges forming a graph structure."""
    nodes: List[ASTNode] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)

    def add_node(self, node: ASTNode):
        """Add a node to the graph, ensuring no duplicate IDs."""
        if not any(n.id == node.id for n in self.nodes):
            self.nodes.append(node)

    def add_edge(self, edge: Edge):
        """Add an edge to the graph, ensuring no duplicate IDs."""
        if not any(e.id == edge.id for e in self.edges):
            self.edges.append(edge)

    def get_node_by_id(self, node_id: str) -> Optional[ASTNode]:
        """Find a node in the graph by its ID."""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges]
        }


@dataclass
class VariableChange:
    """Represents a change in a variable's state."""
    name: str
    old_value: Any
    new_value: Any
    type: Optional[str] = None
    location: Optional[SourceLocation] = None

    def __post_init__(self):
        if self.location and not isinstance(self.location, SourceLocation):
            self.location = SourceLocation(**self.location)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "old_value": str(self.old_value),
            "new_value": str(self.new_value),
            "type": str(self.type),
            "location": self.location.to_dict() if self.location else None
        }


@dataclass
class ExecutionStep:
    """Represents a single step in code execution."""
    step_id: int
    timestamp: float
    active_node_id: str
    call_stack: List[str]  # List of node IDs
    variable_state: Dict[str, Any] = field(default_factory=dict)
    variable_changes: List[VariableChange] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "timestamp": self.timestamp,
            "active_node_id": self.active_node_id,
            "call_stack": self.call_stack,
            "variable_state": {k: str(v) for k, v in self.variable_state.items()},
            "variable_changes": [change.to_dict() for change in self.variable_changes]
        }


@dataclass
class PerformanceMetric:
    """Represents a system performance metric at a point in time."""
    timestamp: float
    cpu_percent: Optional[float] = None
    memory_mb: Optional[float] = None
    network_io: Optional[Dict[str, int]] = None
    step_id: Optional[int] = None  # Correlates with an ExecutionStep

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "cpu_percent": self.cpu_percent,
            "memory_mb": self.memory_mb,
            "network_io": self.network_io,
            "step_id": self.step_id
        }


@dataclass
class VisualizationData:
    """The complete dataset required to render a visualization."""
    ast_graph: Graph = field(default_factory=Graph)
    control_flow_graph: Graph = field(default_factory=Graph)
    execution_trace: List[ExecutionStep] = field(default_factory=list)
    performance_data: List[PerformanceMetric] = field(default_factory=list)
    source_files: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the entire visualization data to a dictionary."""
        return {
            "ast_graph": self.ast_graph.to_dict(),
            "control_flow_graph": self.control_flow_graph.to_dict(),
            "execution_trace": [step.to_dict() for step in self.execution_trace],
            "performance_data": [metric.to_dict() for metric in self.performance_data],
            "source_files": self.source_files
        }


# Helper function to create nodes from dictionaries (e.g., from a DB)
def create_node_from_dict(node_dict: Dict[str, Any]) -> ASTNode:
    """Factory function to create an ASTNode from a dictionary."""
    return ASTNode(**node_dict)


# Helper function to create edges from dictionaries
def create_edge_from_dict(edge_dict: Dict[str, Any]) -> Edge:
    """Factory function to create an Edge from a dictionary."""
    return Edge(**edge_dict)


# Helper function to create visualization data from a dictionary
def create_viz_data_from_dict(data_dict: Dict[str, Any]) -> VisualizationData:
    """Factory function to create VisualizationData from a dictionary."""
    # Reconstruct nested graph objects
    ast_graph = Graph(
        nodes=[create_node_from_dict(n) for n in data_dict.get("ast_graph", {}).get("nodes", [])],
        edges=[create_edge_from_dict(e) for e in data_dict.get("ast_graph", {}).get("edges", [])]
    )
    control_flow_graph = Graph(
        nodes=[create_node_from_dict(n) for n in data_dict.get("control_flow_graph", {}).get("nodes", [])],
        edges=[create_edge_from_dict(e) for e in data_dict.get("control_flow_graph", {}).get("edges", [])]
    )

    # Reconstruct execution trace
    execution_trace = [
        ExecutionStep(**step_dict) for step_dict in data_dict.get("execution_trace", [])
    ]

    # Reconstruct performance data
    performance_data = [
        PerformanceMetric(**metric_dict) for metric_dict in data_dict.get("performance_data", [])
    ]

    return VisualizationData(
        ast_graph=ast_graph,
        control_flow_graph=control_flow_graph,
        execution_trace=execution_trace,
        performance_data=performance_data,
        source_files=data_dict.get("source_files", {})
    )
