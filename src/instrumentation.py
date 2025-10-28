import sys
import inspect
import importlib
import functools
import psutil
from typing import Dict, List, Any, Callable, Optional, Set
import threading
import time
import uuid

from .data_models import (
    CallEvent, VariableChange, FunctionInfo, InstrumentationState,
    ExecutionSnapshot, CallStackItem, SystemResourceSnapshot
)
from .logger import get_logger
from .performance_tracker import PerformanceTracker

logger = get_logger(__name__)

class InstrumentationManager:
    """Manages the instrumentation of Python code for execution tracking."""

    def __init__(self):
        self.state = InstrumentationState()
        self._instrumented_modules: Set[str] = set()
        self._original_functions: Dict[str, Callable] = {}
        self._lock = threading.Lock()
        self._performance_tracker = PerformanceTracker()
        self._trace_id = uuid.uuid4().hex

    def start_instrumentation(self, module_name: str, target_functions: Optional[List[str]] = None):
        """Start instrumenting a specific module or modules.

        Args:
            module_name: Name of the module to instrument, or '__main__' for the main module.
            target_functions: Optional list of specific functions to instrument.
        """
        with self._lock:
            if module_name in self._instrumented_modules:
                logger.warning(f"Module {module_name} is already instrumented.")
                return

            try:
                module = importlib.import_module(module_name) if module_name != '__main__' else sys.modules['__main__']
                self._instrument_module(module, target_functions)
                self._instrumented_modules.add(module_name)
                self._performance_tracker.start_tracking()
                logger.info(f"Successfully instrumented module: {module_name}")
            except ImportError as e:
                logger.error(f"Failed to import module {module_name}: {e}")
            except Exception as e:
                logger.error(f"Failed to instrument module {module_name}: {e}")

    def stop_instrumentation(self):
        """Stop instrumentation and restore all patched functions."""
        with self._lock:
            logger.info("Stopping instrumentation and restoring original functions...")
            for func_path, original_func in self._original_functions.items():
                try:
                    module_name, func_name = func_path.rsplit('.', 1)
                    module = sys.modules.get(module_name)
                    if module:
                        setattr(module, func_name, original_func)
                except Exception as e:
                    logger.error(f"Could not restore function {func_path}: {e}")
            
            self._original_functions.clear()
            self._instrumented_modules.clear()
            self.state.clear_state()
            self._performance_tracker.stop_tracking()
            logger.info("Instrumentation stopped.")

    def get_execution_snapshots(self) -> List[ExecutionSnapshot]:
        """Return all collected execution snapshots."""
        with self._lock:
            return self.state.snapshots

    def _instrument_module(self, module: Any, target_functions: Optional[List[str]] = None):
        """Recursively instrument functions and classes within a module."""
        for name, obj in inspect.getmembers(module):
            # Skip private members and modules
            if name.startswith('_') or inspect.ismodule(obj):
                continue

            # If target_functions is specified, only instrument those
            if target_functions and name not in target_functions:
                continue

            if inspect.isfunction(obj):
                self._patch_function(module, name)
            elif inspect.isclass(obj):
                self._instrument_class(obj)

    def _instrument_class(self, cls: type):
        """Instrument methods of a class."""
        for name, method in inspect.getmembers(cls, predicate=inspect.isfunction):
            if not name.startswith('_'):
                self._patch_function(cls, name)

    def _patch_function(self, owner: Any, func_name: str):
        """Patch a single function with the instrumentation wrapper."""
        original_func = getattr(owner, func_name)
        if inspect.ismethod(original_func) or not inspect.isfunction(original_func):
            return

        # Avoid re-instrumenting
        if hasattr(original_func, '_instrumented'):
            return

        func_path = f"{owner.__name__}.{func_name}" if inspect.isclass(owner) else f"{owner.__name__}.{func_name}"
        if owner.__name__ == "__main__":
            func_path = f"__main__.{func_name}"

        @functools.wraps(original_func)
        def wrapper(*args, **kwargs):
            return self._instrumented_function_wrapper(original_func, func_path, *args, **kwargs)

        # Mark and store the original function
        wrapper._instrumented = True
        self._original_functions[func_path] = original_func
        setattr(owner, func_name, wrapper)

    def _instrumented_function_wrapper(self, original_func: Callable, func_path: str, *args, **kwargs):
        """The actual wrapper that tracks function execution."""
        call_id = uuid.uuid4().hex
        parent_id = self.state.current_call_id
        
        # Get function info
        func_info = FunctionInfo(
            path=func_path,
            name=original_func.__name__,
            lineno=inspect.getsourcelines(original_func)[1]
        )
        
        # Track initial local variables
        frame = inspect.currentframe()
        try:
            # Go up the stack to find the original function's frame
            caller_frame = frame.f_back.f_back
            if caller_frame:
                initial_locals = {k: self._serialize_value(v) for k, v in caller_frame.f_locals.items()}
            else:
                initial_locals = {}
        finally:
            del frame

        # Create call event
        call_event = CallEvent(
            call_id=call_id,
            parent_id=parent_id,
            function_info=func_info,
            args={f"arg_{i}": self._serialize_value(arg) for i, arg in enumerate(args)},
            kwargs={k: self._serialize_value(v) for k, v in kwargs.items()},
            timestamp=time.time()
        )

        # Push to call stack and create snapshot
        with self._lock:
            self.state.push_to_stack(call_id)
            snapshot = self._create_snapshot(call_event, initial_locals)
            self.state.add_snapshot(snapshot)

        # Execute the original function
        start_time = time.perf_counter()
        result = None
        exception = None
        try:
            result = original_func(*args, **kwargs)
            return result
        except Exception as e:
            exception = e
            raise
        finally:
            duration = time.perf_counter() - start_time
            
            # Create return event and final snapshot
            return_event = CallEvent(
                call_id=call_id,
                parent_id=parent_id,
                function_info=func_info,
                args=call_event.args,
                kwargs=call_event.kwargs,
                return_value=self._serialize_value(result) if exception is None else None,
                exception=str(type(exception).__name__) if exception else None,
                timestamp=time.time(),
                duration_ms=duration * 1000
            )

            # Track final locals and variable changes
            final_locals = {}
            changes: List[VariableChange] = []
            frame = inspect.currentframe()
            try:
                caller_frame = frame.f_back.f_back
                if caller_frame:
                    final_locals = {k: self._serialize_value(v) for k, v in caller_frame.f_locals.items()}
                    for var_name, val in final_locals.items():
                        if var_name in initial_locals and initial_locals[var_name] != val:
                            changes.append(VariableChange(
                                name=var_name,
                                old_value=initial_locals[var_name],
                                new_value=val,
                                lineno=-1 # Can't easily determine line of change
                            ))
            finally:
                del frame
                
            with self._lock:
                # Add return event to history
                self.state.add_event(return_event)
                # Create snapshot with return info
                snapshot = self._create_snapshot(return_event, final_locals, changes)
                self.state.add_snapshot(snapshot)
                # Pop from call stack
                self.state.pop_from_stack()

    def _create_snapshot(
        self,
        event: CallEvent,
        locals_snapshot: Dict[str, Any],
        changes: Optional[List[VariableChange]] = None
    ) -> ExecutionSnapshot:
        """Create a complete execution snapshot at a point in time."""
        call_stack = [
            CallStackItem(call_id=call_id) for call_id in self.state.call_stack
        ]
        
        perf_data = self._performance_tracker.get_current_metrics()
        process = psutil.Process()
        resource_snapshot = SystemResourceSnapshot(
            timestamp=time.time(),
            cpu_percent=process.cpu_percent(),
            memory_rss_mb=process.memory_info().rss / (1024 * 1024),
            memory_vms_mb=process.memory_info().vms / (1024 * 1024),
            num_threads=process.num_threads(),
            open_fds=process.num_fds() if hasattr(process, 'num_fds') else 0,
        )

        return ExecutionSnapshot(
            snapshot_id=uuid.uuid4().hex,
            trace_id=self._trace_id,
            timestamp=event.timestamp,
            active_call=event,
            call_stack=call_stack,
            locals_snapshot=locals_snapshot,
            variable_changes=changes or [],
            system_resources=resource_snapshot,
            performance_metrics=perf_data
        )

    def _serialize_value(self, value: Any) -> Any:
        """Serialize a value for storage, handling complex types gracefully."""
        if value is None:
            return None
        if isinstance(value, (str, int, float, bool)):
            return value
        if isinstance(value, (list, tuple)):
            return f"[{type(value).__name__} of length {len(value)}]"
        if isinstance(value, dict):
            return f"{type(value).__name__} with {len(value)} items"
        if isinstance(value, set):
            return f"{type(value).__name__} with {len(value)} items"
        return f"<{type(value).__module__}.{type(value).__name__} object at hex(id(value))>"

    def clear_snapshots(self):
        """Clear all stored snapshots and events."""
        with self._lock:
            self.state.clear_state()

# Singleton instance for easy access
instrumentation_manager = InstrumentationManager()
