from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
import time

@dataclass
class SourceLocation:
    """Represents a location in source code."""
    file: str
    line: int
    column: int = 0

    def __str__(self) -> str:
        return f"{self.file}:{self.line}:{self.column}"

@dataclass
class CallEvent:
    """Represents a function call event."""
    timestamp: float
    call_id: str
    function_name: str
    module_name: str
    args: List[Any] = field(default_factory=list)
    kwargs: Dict[str, Any] = field(default_factory=dict)
    parent_call_id: Optional[str] = None
    thread_id: Optional[int] = None

@dataclass
class ReturnEvent:
    """Represents a function return event."""
    timestamp: float
    call_id: str
    function_name: str
    module_name: str
    outcome: str  # 'success' or 'error'
    result: Optional[Any] = None
    duration: Optional[float] = None
    thread_id: Optional[int] = None

@dataclass
class VariableEvent:
    """Represents a variable state change."""
    timestamp: float
    call_id: str
    name: str
    value: Any
    type: str
    location: Optional[SourceLocation] = None

@dataclass
class PerformanceSnapshot:
    """Represents a snapshot of system performance at a given time."""
    timestamp: float
    cpu_percent: Optional[float] = None
    memory_rss_mb: Optional[float] = None
    memory_vms_mb: Optional[float] = None
    network_io: Dict[str, int] = field(default_factory=dict)
    active_call_ids: List[str] = field(default_factory=list)
    thread_id: Optional[int] = None

# A union type for any event type
Event = Union[CallEvent, ReturnEvent, VariableEvent, PerformanceSnapshot]
