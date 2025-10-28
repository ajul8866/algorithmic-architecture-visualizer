from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import uuid
import time

from .performance_tracker import PerformanceMetrics

@dataclass(frozen=True)
class FunctionInfo:
    path: str
    name: str
    lineno: int

@dataclass
class CallEvent:
    call_id: str
    parent_id: Optional[str]
    function_info: FunctionInfo
    args: Dict[str, Any]
    kwargs: Dict[str, Any]
    timestamp: float
    duration_ms: Optional[float] = None
    return_value: Optional[Any] = None
    exception: Optional[str] = None

@dataclass
class VariableChange:
    name: str
    old_value: Any
    new_value: Any
    lineno: int

@dataclass
class SystemResourceSnapshot:
    timestamp: float
    cpu_percent: float
    memory_rss_mb: float
    memory_vms_mb: float
    num_threads: int
    open_fds: int

@dataclass(frozen=True)
class CallStackItem:
    call_id: str

@dataclass
class ExecutionSnapshot:
    snapshot_id: str
    trace_id: str
    timestamp: float
    active_call: CallEvent
    call_stack: List[CallStackItem]
    locals_snapshot: Dict[str, Any]
    variable_changes: List[VariableChange]
    system_resources: SystemResourceSnapshot
    performance_metrics: PerformanceMetrics

@dataclass
class InstrumentationState:
    snapshots: List[ExecutionSnapshot] = field(default_factory=list)
    event_log: List[CallEvent] = field(default_factory=list)
    call_stack: List[str] = field(default_factory=list)
    current_call_id: Optional[str] = None

    def push_to_stack(self, call_id: str):
        self.current_call_id = call_id
        self.call_stack.append(call_id)

    def pop_from_stack(self):
        if self.call_stack:
            self.call_stack.pop()
            self.current_call_id = self.call_stack[-1] if self.call_stack else None

    def add_snapshot(self, snapshot: ExecutionSnapshot):
        self.snapshots.append(snapshot)

    def add_event(self, event: CallEvent):
        self.event_log.append(event)

    def clear_state(self):
        self.snapshots.clear()
        self.event_log.clear()
        self.call_stack.clear()
        self.current_call_id = None

@dataclass
class ControlFlowNode:
    node_id: str
    node_type: str  # 'function_call', 'loop', 'conditional', 'return', etc.
    code: str
    lineno: int
    end_lineno: Optional[int] = None
    parent_id: Optional[str] = None
    children_ids: List[str] = field(default_factory=list)

@dataclass
class ControlFlowGraph:
    nodes: Dict[str, ControlFlowNode] = field(default_factory=dict)
    entry_point_id: Optional[str] = None

    def add_node(self, node: ControlFlowNode):
        self.nodes[node.node_id] = node
        if self.entry_point_id is None:
            self.entry_point_id = node.node_id

    def get_node(self, node_id: str) -> Optional[ControlFlowNode]:
        return self.nodes.get(node_id)
