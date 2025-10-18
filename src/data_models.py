import json
from typing import Dict, Any, List, Optional
from datetime import datetime

class Node:
    """Represents a node in the architecture graph (e.g., a function, class, or module)."""

    def __init__(self, id: str, type: str, label: str, ast_type: Optional[str] = None, 
                 parent_id: Optional[str] = None, line: Optional[int] = None):
        self.id = id
        self.type = type
        self.label = label
        self.ast_type = ast_type
        self.parent_id = parent_id
        self.line = line
        # For Cytoscape.js
        self.data = {
            'id': self.id,
            'label': self.label,
            'type': self.type,
            'ast_type': self.ast_type,
            'parent_id': self.parent_id,
            'line': self.line
        }
        self.position = None

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the node to a dictionary."""
        return {'data': self.data, 'position': self.position}

    def __repr__(self) -> str:
        return f"Node(id={self.id!r}, type={self.type!r}, label={self.label!r})"

class Edge:
    """Represents an edge in the architecture graph (e.g., a function call or inheritance)."""

    def __init__(self, source: str, target: str, type: str, label: Optional[str] = None,
                 control_flow_type: Optional[str] = None):
        self.source = source
        self.target = target
        self.type = type
        self.label = label
        self.control_flow_type = control_flow_type
        # For Cytoscape.js
        self.data = {
            'source': self.source,
            'target': self.target,
            'type': self.type,
            'label': self.label,
            'control_flow_type': self.control_flow_type
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the edge to a dictionary."""
        return {'data': self.data}

    def __repr__(self) -> str:
        return f"Edge(source={self.source!r}, target={self.target!r}, type={self.type!r})"

class GraphData:
    """Container for the nodes and edges of the architecture graph."""

    def __init__(self):
        self.nodes: List[Node] = []
        self.edges: List[Edge] = []
        self.metadata: Dict[str, Any] = {
            'generated_at': datetime.now().isoformat(),
            'project_name': 'Untitled Project',
            'total_nodes': 0,
            'total_edges': 0
        }

    def add_node(self, node: Node):
        """Adds a node to the graph."""
        self.nodes.append(node)
        self.metadata['total_nodes'] = len(self.nodes)

    def add_edge(self, edge: Edge):
        """Adds an edge to the graph."""
        self.edges.append(edge)
        self.metadata['total_edges'] = len(self.edges)

    def find_node(self, node_id: str) -> Optional[Node]:
        """Finds a node by its ID."""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the entire graph data for JSON output."""
        return {
            'metadata': self.metadata,
            'nodes': [node.to_dict() for node in self.nodes],
            'edges': [edge.to_dict() for edge in self.edges]
        }

    def to_json(self) -> str:
        """Serializes the graph data to a JSON string."""
        return json.dumps(self.to_dict(), indent=2)

    def __repr__(self) -> str:
        return (f"GraphData(nodes={len(self.nodes)}, edges={len(self.edges)}, "
                f"project={self.metadata.get('project_name')!r})")

class ExecutionEvent:
    """Represents a single event during code execution."""

    def __init__(self, event_type: str, node_id: str, timestamp: Optional[float] = None,
                 call_stack: Optional[List[str]] = None, variables: Optional[Dict[str, Any]] = None):
        self.event_type = event_type  # 'call', 'return', 'line'
        self.node_id = node_id
        self.timestamp = timestamp or datetime.now().timestamp()
        self.call_stack = call_stack or []
        self.variables = variables or {}

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the event to a dictionary."""
        return {
            'type': self.event_type,
            'node_id': self.node_id,
            'timestamp': self.timestamp,
            'call_stack': self.call_stack,
            'variables': self.variables
        }

    def __repr__(self) -> str:
        return (f"ExecutionEvent(type={self.event_type!r}, node_id={self.node_id!r}, "
                f"timestamp={self.timestamp})")


class PerformanceSnapshot:
    """A snapshot of system performance metrics at a point in time."""

    def __init__(self, timestamp: Optional[float] = None, cpu_percent: Optional[float] = None,
                 memory_usage_mb: Optional[float] = None, node_id: Optional[str] = None):
        self.timestamp = timestamp or datetime.now().timestamp()
        self.cpu_percent = cpu_percent
        self.memory_usage_mb = memory_usage_mb
        self.node_id = node_id

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the snapshot to a dictionary."""
        return {
            'timestamp': self.timestamp,
            'cpu_percent': self.cpu_percent,
            'memory_usage_mb': self.memory_usage_mb,
            'node_id': self.node_id
        }

    def __repr__(self) -> str:
        return (f"PerformanceSnapshot(timestamp={self.timestamp}, cpu={self.cpu_percent}, "
                f"mem={self.memory_usage_mb}MB, node_id={self.node_id})")
