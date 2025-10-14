"""Defines data models for storing visualization and execution data."""
from typing import Any, Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class FunctionCall:
    """Represents a single function call event."""
    name: str
    file_path: str
    line_number: int
    timestamp: float
    call_stack: List[Tuple[str, str, int]]
    args: Dict[str, Any]
    parent: str = "N/A"

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the FunctionCall to a dictionary."""
        return {
            "name": self.name,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "timestamp": self.timestamp,
            "call_stack": self.call_stack,
            "args": self.args,
            "parent": self.parent,
        }

@dataclass
class VariableState:
    """Represents the state of variables within a specific scope at a point in time."""
    scope: str  # Usually the function name or 'global'
    variables: Dict[str, Any]
    timestamp: float

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the VariableState to a dictionary."""
        return {
            "scope": self.scope,
            "variables": self.variables,
            "timestamp": self.timestamp,
        }

@dataclass
class ExecutionTrace:
    """A collection of all tracked events during a code execution."""
    function_calls: List[FunctionCall]
    variable_states: List[VariableState]
    # Resource usage will be added later, e.g., from PerformanceTracker

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the ExecutionTrace to a dictionary."""
        return {
            "function_calls": [call.to_dict() for call in self.function_calls],
            "variable_states": [state.to_dict() for state in self.variable_states],
        }
