import sys
import inspect
import threading
import time
from typing import Any, Callable, Dict, List, Optional
from src.base_instrumentor import BaseInstrumentor
from src.performance_tracker import PerformanceTracker
from src.data_models import ExecutionEvent


class RuntimeInstrumentor(BaseInstrumentor):
    """
    Instruments code to trace function calls, variable changes, and performance.
    """

    def __init__(self, performance_tracker: Optional[PerformanceTracker] = None):
        super().__init__()
        self.events: List[ExecutionEvent] = []
        self.call_stack: List[str] = []
        self.performance_tracker = performance_tracker or PerformanceTracker()
        self._lock = threading.Lock()
        self._trace_id = 0

    def _generate_trace_id(self) -> int:
        with self._lock:
            self._trace_id += 1
            return self._trace_id

    def trace_call(self, func: Callable, func_name: str, *args, **kwargs) -> Any:
        """
        Intercepts a function call, records it, executes it, and records its completion.
        """
        event_id = self._generate_trace_id()
        timestamp = time.time()

        # Record function entry
        event = ExecutionEvent(
            event_id=event_id,
            event_type="call",
            func_name=func_name,
            timestamp=timestamp,
            data={'args': self._serialize_args(args), 'kwargs': self._serialize_args(kwargs)}
        )
        self._record_event(event)
        self.call_stack.append(func_name)

        start_perf = self.performance_tracker.get_current_snapshot()

        try:
            result = func(*args, **kwargs)
            event_type = "return"
            data = {'result': self._serialize_result(result)}
        except Exception as e:
            event_type = "exception"
            data = {'exception': str(e), 'type': type(e).__name__}
            raise
        finally:
            end_perf = self.performance_tracker.get_current_snapshot()
            self.performance_tracker.record_call(func_name, start_perf, end_perf)

            # Record function exit
            timestamp = time.time()
            exit_event = ExecutionEvent(
                event_id=event_id,
                event_type=event_type,
                func_name=func_name,
                timestamp=timestamp,
                data=data
            )
            self._record_event(exit_event)
            self.call_stack.pop()

        return result

    def _serialize_args(self, args: Any) -> List[Any]:
        """
        Serializes function arguments for logging.
        """
        return [self._safe_repr(arg) for arg in args]

    def _serialize_result(self, result: Any) -> Any:
        """
        Serializes the result of a function call.
        """
        return self._safe_repr(result)

    def _safe_repr(self, obj: Any) -> str:
        """
        Generates a safe string representation of an object, avoiding recursion errors.
        """
        try:
            return repr(obj)
        except Exception:
            return f"<object of type {type(obj).__name__}>"

    def _record_event(self, event: ExecutionEvent) -> None:
        """
        Thread-safely records an execution event.
        """
        with self._lock:
            self.events.append(event)

    def get_events(self) -> List[ExecutionEvent]:
        return self.events

    def get_performance_data(self) -> Dict[str, Any]:
        return self.performance_tracker.get_data()

    def clear(self) -> None:
        """
        Clears all recorded data.
        """
        with self._lock:
            self.events.clear()
            self.call_stack.clear()
            self.performance_tracker.clear()
            self._trace_id = 0