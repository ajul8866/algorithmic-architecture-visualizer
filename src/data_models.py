# src/data_models.py

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from enum import Enum
import uuid


class NodeType(Enum):
    """Enumeration for different node types in the AST and CFG."""
    MODULE = "module"
    FUNCTION = "function"
    CLASS = "class"
    STATEMENT = "statement"
    EXPRESSION = "expression"
    CALL = "call"
    IMPORT = "import"
    VARIABLE = "variable"
    LOOP = "loop"
    CONDITIONAL = "conditional"


class EdgeType(Enum):
    """Enumeration for different relationship types between nodes."""
    CALLS = "calls"  # Function A calls function B
    DEFINES = "defines"  # Module defines function/class
    USES = "uses"  # Function uses a variable
    INHERITS = "inherits"  # Class A inherits from Class B
    CONTAINS = "contains"  # Module contains class/function
    FLOWS_TO = "flows_to"  # Control flow from one statement to the next
    MODIFIES = "modifies" # Statement modifies a variable


@dataclass(frozen=True)
class CodePosition:
    """Represents a location in source code."""
    file_path: str
    line_no: int
    col_offset: int
    end_line_no: Optional[int] = None
    end_col_offset: Optional[int] = None


@dataclass
class Node:
    """Represents a node in the AST or control flow graph."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    node_type: NodeType = NodeType.STATEMENT
    position: Optional[CodePosition] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.name and self.position:
            # Generate a name based on position if not provided
            object.__setattr__(self, 'name', f"{self.node_type.value}_{self.position.line_no}")


@dataclass
class Edge:
    """Represents an edge (relationship) between two nodes."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source: Node = field(repr=False) # Don't print the full node in repr
    target: Node = field(repr=False)
    edge_type: EdgeType = EdgeType.CALLS
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_source_id(self) -> str:
        return self.source.id

    def get_target_id(self) -> str:
        return self.target.id


@dataclass
class Graph:
    """A generic graph data structure for representing code architecture."""
    nodes: Dict[str, Node] = field(default_factory=dict)
    edges: List[Edge] = field(default_factory=list)
    root_nodes: Set[str] = field(default_factory=set) # e.g., entry points
    
    def add_node(self, node: Node) -> None:
        """Adds a node to the graph. If a node with the same ID exists, it is updated."""
        self.nodes[node.id] = node

    def add_edge(self, edge: Edge) -> None:
        """Adds an edge to the graph. Raises ValueError if source or target nodes don't exist."""
        if edge.source.id not in self.nodes:
            raise ValueError(f"Source node with ID '{edge.source.id}' does not exist in the graph.")
        if edge.target.id not in self.nodes:
            raise ValueError(f"Target node with ID '{edge.target.id}' does not exist in the graph.")
        self.edges.append(edge)

    def get_node(self, node_id: str) -> Optional[Node]:
        """Retrieves a node by its ID."""
        return self.nodes.get(node_id)

    def get_outgoing_edges(self, node_id: str) -> List[Edge]:
        """Gets all edges originating from a given node ID."""
        return [edge for edge in self.edges if edge.source.id == node_id]

    def get_incoming_edges(self, node_id: str) -> List[Edge]:
        """Gets all edges pointing to a given node ID."""
        return [edge for edge in self.edges if edge.target.id == node_id]
    
    def to_cytoscape_format(self) -> List[Dict[str, Any]]:
        """Converts the graph into a format suitable for Cytoscape.js."""
        elements = []
        for node in self.nodes.values():
            node_data = {
                "data": {
                    "id": node.id,
                    "name": node.name,
                    "type": node.node_type.value,
                },
                "position": {'x': 0, 'y': 0} # Positioning will be handled by the layout
            }
            if node.position:
                node_data["data"]["position"] = {
                    "line": node.position.line_no,
                    "file": node.position.file_path
                }
            if node.metadata:
                 node_data["data"]["metadata"] = node.metadata
            elements.append(node_data)

        for edge in self.edges:
            edge_data = {
                "data": {
                    "id": edge.id,
                    "source": edge.source.id,
                    "target": edge.target.id,
                    "type": edge.edge_type.value,
                }
            }
            if edge.metadata:
                edge_data["data"]["metadata"] = edge.metadata
            elements.append(edge_data)

        return elements

