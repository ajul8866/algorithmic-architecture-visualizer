"""Data models for the algorithmic architecture visualizer.

This module defines the core data structures used throughout the
application for representing parsed code, instrumentation data,
and visualization elements.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from datetime import datetime


@dataclass
class ASTNode:
    """Represents a node in the Abstract Syntax Tree."""
    id: str
    type: str  # e.g., 'FunctionDef', 'ClassDef', 'Call'
    name: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None
    children: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FunctionInfo:
    """Information about a function definition."""
    name: str
    line: int
    args: List[str] = field(default_factory=list)
    returns: Optional[str] = None
    decorators: List[str] = field(default_factory=list)
    docstring: Optional[str] = None
    is_async: bool = False
    is_generator: bool = False
    complexity: Optional[int] = None


@dataclass
class CallEdge:
    """Represents a call relationship between functions."""
    source: str
    target: str
    line: int
    call_type: str = "function"  # function, method, etc.
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VariableState:
    """Represents the state of a variable at a point in time."""
    name: str
    value: Any
    type_name: str
    scope: str  # global, function, class
    line: int
    timestamp: datetime
    is_mutable: bool = True


@dataclass
class ExecutionEvent:
    """Represents an event during code execution."""
    event_type: str  # call, return, exception, line
    function_name: str
    line_number: int
    timestamp: datetime
    call_stack: List[str]
    variables: Dict[str, VariableState] = field(default_factory=dict)
    memory_usage: Optional[float] = None  # in MB
    cpu_usage: Optional[float] = None  # percentage
    duration_ms: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceMetric:
    """Represents a performance metric measurement."""
    metric_name: str
    value: float
    unit: str
    timestamp: datetime
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ModuleInfo:
    """Information about a parsed module."""
    name: str
    filepath: str
    functions: Dict[str, FunctionInfo] = field(default_factory=dict)
    classes: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    imports: Dict[str, Set[str]] = field(default_factory=dict)
    global_variables: Set[str] = field(default_factory=set)
    complexity: Optional[int] = None
    lines_of_code: int = 0
    docstring: Optional[str] = None


@dataclass
class VisualizationNode:
    """Node data for visualization."""
    id: str
    label: str
    type: str
    position: Optional[Dict[str, float]] = None
    color: Optional[str] = None
    size: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class VisualizationEdge:
    """Edge data for visualization."""
    id: str
    source: str
    target: str
    type: str
    label: Optional[str] = None
    color: Optional[str] = None
    width: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphData:
    """Complete graph data for visualization."""
    nodes: List[VisualizationNode]
    edges: List[VisualizationEdge]
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary format for JSON serialization."""
        return {
            "nodes": [
                {
                    "data": {
                        "id": node.id,
                        "label": node.label,
                        "type": node.type,
                        **node.metadata
                    },
                    "position": node.position
                }
                for node in self.nodes
            ],
            "edges": [
                {
                    "data": {
                        "id": edge.id,
                        "source": edge.source,
                        "target": edge.target,
                        "type": edge.type,
                        "label": edge.label,
                        **edge.metadata
                    }
                }
                for edge in self.edges
            ],
            "metadata": self.metadata
        }


@dataclass
class TraceSession:
    """Represents a complete trace session."""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    events: List[ExecutionEvent] = field(default_factory=list)
    metrics: List[PerformanceMetric] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def duration(self) -> Optional[float]:
        """Get session duration in seconds."""
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return None
