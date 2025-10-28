from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import time

from .config import Config

@dataclass
class VariableState:
    """Represents the state of a variable at a specific point in execution."""
    name: str
    value: Any
    data_type: str
    scope: str  # e.g., 'local', 'global', 'nonlocal'
    is_argument: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the VariableState to a dictionary."""
        try:
            # Use repr() for values to capture more complex types than str()
            return {
                'name': self.name,
                'value': repr(self.value),
                'data_type': self.data_type,
                'scope': self.scope,
                'is_argument': self.is_argument
            }
        except Exception:
            # Fallback for values that cannot be represented
            return {
                'name': self.name,
                'value': '<unrepresentable object>',
                'data_type': self.data_type,
                'scope': self.scope,
                'is_argument': self.is_argument
            }


@dataclass
class ExecutionStep:
    """Represents a single step in the execution trace."""
    call_id: int
    event_type: str  # e.g., 'call', 'return', 'line', 'exception'
    function_name: str
    filename: str
    line_number: int
    timestamp: float = field(default_factory=time.time)
    local_variables: List[VariableState] = field(default_factory=list)
    # fields for the call event
    arguments: List[VariableState] = field(default_factory=list)
    # fields for the return event
    return_value: Optional[Any] = None
    # fields for the exception event
    exception: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Serializes the ExecutionStep to a dictionary."""
        return {
            'call_id': self.call_id,
            'event_type': self.event_type,
            'function_name': self.function_name,
            'filename': self.filename,
            'line_number': self.line_number,
            'timestamp': self.timestamp,
            'local_variables': [var.to_dict() for var in self.local_variables],
            'arguments': [arg.to_dict() for arg in self.arguments],
            'return_value': repr(self.return_value) if self.return_value is not None else None,
            'exception': str(self.exception) if self.exception is not None else None,
        }


@dataclass
class ExecutionTrace:
    """A complete trace of a program's execution."""
    root_call_id: int
    steps: List[ExecutionStep] = field(default_factory=list)
    total_duration: Optional[float] = None
    max_depth: int = 0

    def add_step(self, step: ExecutionStep):
        """Adds a step to the execution trace."""
        self.steps.append(step)
        # Recalculate duration from first to last step
        if len(self.steps) > 1:
            self.total_duration = self.steps[-1].timestamp - self.steps[0].timestamp

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the ExecutionTrace to a dictionary."""
        return {
            'root_call_id': self.root_call_id,
            'steps': [step.to_dict() for step in self.steps],
            'total_duration': self.total_duration,
            'max_depth': self.max_depth
        }


@dataclass
class SystemResourceSnapshot:
    """Represents a snapshot of system resource usage at a point in time."""
    timestamp: float = field(default_factory=time.time)
    cpu_percent: Optional[float] = None
    memory_info_bytes: Optional[int] = None
    network_io_recv_bytes: Optional[int] = None
    network_io_sent_bytes: Optional[int] = None
    # Optional reference to the specific execution step that triggered this snapshot
    execution_call_id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the snapshot to a dictionary."""
        return {
            'timestamp': self.timestamp,
            'cpu_percent': self.cpu_percent,
            'memory_info_bytes': self.memory_info_bytes,
            'network_io_recv_bytes': self.network_io_recv_bytes,
            'network_io_sent_bytes': self.network_io_sent_bytes,
            'execution_call_id': self.execution_call_id
        }
