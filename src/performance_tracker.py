"""Tracks and records performance metrics during code execution."""
import threading
import time
from typing import Dict, List, Any, Optional
from collections import defaultdict
from .logger import get_logger
from .data_models import FunctionCall, VariableState

logger = get_logger(__name__)

class PerformanceTracker:
    """Records runtime events like function calls and variable changes."""

    def __init__(self):
        # Use a list for now for simple append operations
        self._function_calls: List[FunctionCall] = []
        self._variable_states: List[VariableState] = []
        
        # Use a defaultdict to track resource usage per function
        self._resource_usage = defaultdict(lambda: {'total_time': 0.0, 'total_memory_delta': 0, 'call_count': 0, 'return_values': []})
        
        self._lock = threading.Lock()
        self._is_recording = False
        self._start_time: Optional[float] = None

    def start_recording(self) -> None:
        """Starts a new recording session."""
        with self._lock:
            if self._is_recording:
                logger.warning("Recording is already in progress.")
                return
            self.clear_data()
            self._is_recording = True
            self._start_time = time.time()
            logger.info("Recording started.")

    def stop_recording(self) -> None:
        """Stops the current recording session."""
        with self._lock:
            if not self._is_recording:
                logger.warning("Cannot stop recording: no session is active.")
                return
            self._is_recording = False
            self._start_time = None
            logger.info("Recording stopped.")

    def clear_data(self) -> None:
        """Clears all recorded data from the current session."""
        with self._lock:
            self._function_calls.clear()
            self._variable_states.clear()
            self._resource_usage.clear()
            logger.info("Performance tracker data cleared.")

    def is_recording(self) -> bool:
        """Checks if a recording session is currently active."""
        return self._is_recording

    def log_function_call(self, call_data: FunctionCall) -> None:
        """Records a function call event."""
        if not self.is_recording():
            return
        with self._lock:
            self._function_calls.append(call_data)
            self._resource_usage[call_data.name]['call_count'] += 1

    def log_variable_state(self, state_data: VariableState) -> None:
        """Records a change in variable state."""
        if not self.is_recording():
            return
        with self._lock:
            self._variable_states.append(state_data)

    def log_resource_usage(self, func_name: str, time_elapsed: float, memory_delta: int) -> None:
        """Records resource usage for a function execution."""
        if not self.is_recording():
            return
        with self._lock:
            usage_data = self._resource_usage[func_name]
            usage_data['total_time'] += time_elapsed
            usage_data['total_memory_delta'] += memory_delta

    def log_function_return(self, func_name: str, file_path: str, return_value: str, timestamp: float) -> None:
        """Records the return value of a function."""
        if not self.is_recording():
            return
        with self._lock:
            # We store a simplified record here; the full trace is reconstructed later.
            self._resource_usage[func_name]['return_values'].append((timestamp, return_value))

    def get_recorded_data(self) -> Dict[str, Any]:
        """Retrieves all recorded data for the current session."""
        with self._lock:
            if self._is_recording:
                logger.warning("Fetching data while recording is still active.")
            return {
                "function_calls": [call.to_dict() for call in self._function_calls],
                "variable_states": [state.to_dict() for state in self._variable_states],
                "resource_usage": dict(self._resource_usage),
            }

    def get_summary(self) -> Dict[str, Any]:
        """Generates a summary of the recorded performance data."""
        if self.is_recording():
            return {"error": "Cannot generate summary while recording is active."}
        
        data = self.get_recorded_data()
        if not data['function_calls']:
            return {"message": "No function calls recorded."}
            
        total_time = sum(u['total_time'] for u in data['resource_usage'].values())
        total_calls = sum(u['call_count'] for u in data['resource_usage'].values())
        
        return {
            "total_execution_time_seconds": total_time,
            "total_function_calls": total_calls,
            "functions_per_second": total_calls / total_time if total_time > 0 else 0,
            "resource_usage_by_function": data['resource_usage']
        }
