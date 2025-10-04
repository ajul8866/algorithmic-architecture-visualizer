"""Instrumentation module for tracking runtime behavior of Python code.

This module provides monkey-patching capabilities to track function calls,
variable states, and memory usage during code execution.
"""

import sys
import time
import gc
import inspect
import functools
import psutil
from collections import defaultdict, deque
from typing import Any, Callable, Dict, List, Optional, Set, Union
from .logger import get_logger
from .data_models import CallEvent, VariableSnapshot, PerformanceSnapshot


class InstrumentationMixin:
    """Mixin class providing core instrumentation capabilities."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self.active_traces: Set[str] = set()
        self.call_stack: List[CallEvent] = []
        self.variable_history: Dict[str, List[VariableSnapshot]] = defaultdict(list)
        self.performance_history: deque = deque(maxlen=1000)
        self.start_time: Optional[float] = None
        self.process = psutil.Process()
        self.enabled = False
        
    def enable(self):
        """Enable instrumentation."""
        self.enabled = True
        self.start_time = time.time()
        self.logger.info("Instrumentation enabled")
        
    def disable(self):
        """Disable instrumentation."""
        self.enabled = False
        self.logger.info("Instrumentation disabled")
        
    def _get_caller_info(self, skip_frames: int = 2) -> Dict[str, Any]:
        """Get information about the calling frame."""
        frame = inspect.currentframe()
        try:
            for _ in range(skip_frames):
                if frame is None:
                    break
                frame = frame.f_back
            
            if frame is None:
                return {}
                
            info = {
                'filename': frame.f_code.co_filename,
                'function': frame.f_code.co_name,
                'lineno': frame.f_lineno,
                'locals': dict(frame.f_locals),
                'globals': dict(frame.f_globals)
            }
            return info
        finally:
            del frame
            
    def _capture_performance_snapshot(self, context: Optional[Dict[str, Any]] = None) -> PerformanceSnapshot:
        """Capture current system performance metrics."""
        try:
            memory_info = self.process.memory_info()
            cpu_percent = self.process.cpu_percent()
            threads = self.process.num_threads()
            
            return PerformanceSnapshot(
                timestamp=time.time(),
                memory_used=memory_info.rss,
                cpu_percent=cpu_percent,
                thread_count=threads,
                context=context or {}
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.warning(f"Failed to capture performance snapshot: {e}")
            return PerformanceSnapshot(
                timestamp=time.time(),
                memory_used=0,
                cpu_percent=0.0,
                thread_count=0,
                context=context or {}
            )


class FunctionTracer(InstrumentationMixin):
    """Traces function calls and tracks their execution."""
    
    def __init__(self):
        super().__init__()
        self.wrapped_functions: Dict[Callable, Callable] = {}
        self.call_counts: Dict[str, int] = defaultdict(int)
        
    def trace_function(self, func: Callable) -> Callable:
        """Wrap a function to trace its execution."""
        if func in self.wrapped_functions:
            return self.wrapped_functions[func]
            
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not self.enabled:
                return func(*args, **kwargs)
                
            # Get caller information
            caller_info = self._get_caller_info()
            func_name = func.__name__
            func_module = func.__module__
            
            # Create call event
            call_event = CallEvent(
                function_name=func_name,
                module_name=func_module,
                line_number=caller_info.get('lineno', 0),
                args=self._sanitize_args(args),
                kwargs=self._sanitize_args(kwargs),
                timestamp=time.time(),
                call_id=f"{func_name}_{time.time()}"
            )
            
            # Add to call stack
            self.call_stack.append(call_event)
            
            # Capture performance before
            perf_before = self._capture_performance_snapshot({
                'event': 'function_start',
                'function': func_name
            })
            
            try:
                result = func(*args, **kwargs)
                
                # Capture performance after
                perf_after = self._capture_performance_snapshot({
                    'event': 'function_end',
                    'function': func_name
                })
                
                # Update metrics
                call_event.duration = perf_after.timestamp - perf_before.timestamp
                call_event.return_value = self._sanitize_value(result)
                self.call_counts[func_name] += 1
                
                return result
            except Exception as e:
                # Record exception
                call_event.exception = str(e)
                perf_after = self._capture_performance_snapshot({
                    'event': 'function_error',
                    'function': func_name
                })
                raise
            finally:
                # Remove from call stack
                if self.call_stack and self.call_stack[-1].call_id == call_event.call_id:
                    self.call_stack.pop()
                    
                # Store performance data
                self.performance_history.append(perf_before)
                if 'perf_after' in locals():
                    self.performance_history.append(perf_after)
        
        self.wrapped_functions[func] = wrapper
        return wrapper
        
    def _sanitize_args(self, args: Union[tuple, dict]) -> Union[tuple, dict]:
        """Sanitize function arguments to prevent storing sensitive data."""
        if isinstance(args, dict):
            return {k: self._sanitize_value(v) for k, v in args.items()}
        return tuple(self._sanitize_value(arg) for arg in args)
        
    def _sanitize_value(self, value: Any) -> str:
        """Convert a value to a safe string representation."""
        try:
            if isinstance(value, (str, int, float, bool)):
                return str(value)
            return f"<{type(value).__name__}>"
        except Exception:
            return "<?>"


class VariableTracker(InstrumentationMixin):
    """Tracks variable state changes during execution."""
    
    def __init__(self):
        super().__init__()
        self.tracked_vars: Dict[str, Any] = {}
        self.var_snapshots: List[VariableSnapshot] = []
        
    def track_variable(self, name: str, value: Any) -> None:
        """Track a variable's state change."""
        if not self.enabled:
            return
            
        # Get current context
        context = self._get_caller_info()
        
        # Create snapshot
        snapshot = VariableSnapshot(
            variable_name=name,
            value=self._sanitize_value(value),
            type_name=type(value).__name__,
            timestamp=time.time(),
            function_name=context.get('function', 'unknown'),
            line_number=context.get('lineno', 0)
        )
        
        # Store snapshot
        self.variable_history[name].append(snapshot)
        self.var_snapshots.append(snapshot)
        
        # Update tracked value
        self.tracked_vars[name] = value
        
    def _sanitize_value(self, value: Any) -> str:
        """Convert a value to a safe string representation."""
        try:
            if isinstance(value, (str, int, float, bool)):
                return str(value)
            return f"<{type(value).__name__}>"
        except Exception:
            return "<?>"


class MemoryTracker(InstrumentationMixin):
    """Tracks memory usage and garbage collection events."""
    
    def __init__(self):
        super().__init__()
        self.gc_stats: List[Dict[str, Any]] = []
        self.memory_snapshots: List[PerformanceSnapshot] = []
        
    def start_monitoring(self) -> None:
        """Start memory monitoring."""
        if not self.enabled:
            return
            
        # Enable GC debugging
        gc.set_debug(gc.DEBUG_STATS)
        
        # Store initial snapshot
        snapshot = self._capture_performance_snapshot({
            'event': 'monitoring_start'
        })
        self.memory_snapshots.append(snapshot)
        
        self.logger.info("Memory monitoring started")
        
    def stop_monitoring(self) -> None:
        """Stop memory monitoring."""
        # Store final snapshot
        snapshot = self._capture_performance_snapshot({
            'event': 'monitoring_stop'
        })
        self.memory_snapshots.append(snapshot)
        
        # Disable GC debugging
        gc.set_debug(0)
        
        self.logger.info("Memory monitoring stopped")
        
    def force_gc(self) -> None:
        """Force garbage collection and record statistics."""
        if not self.enabled:
            return
            
        # Collect before stats
        before = {
            'counts': gc.get_count(),
            'threshold': gc.get_threshold(),
            'stats': gc.get_stats() if hasattr(gc, 'get_stats') else None
        }
        
        # Force collection
        collected = gc.collect()
        
        # Collect after stats
        after = {
            'counts': gc.get_count(),
            'threshold': gc.get_threshold(),
            'stats': gc.get_stats() if hasattr(gc, 'get_stats') else None
        }
        
        # Record GC event
        gc_event = {
            'timestamp': time.time(),
            'collected': collected,
            'before': before,
            'after': after
        }
        self.gc_stats.append(gc_event)
        
        # Capture memory snapshot
        snapshot = self._capture_performance_snapshot({
            'event': 'gc_collect',
            'collected': collected
        })
        self.memory_snapshots.append(snapshot)


class InstrumentationManager:
    """Manages all instrumentation components."""
    
    def __init__(self):
        self.function_tracer = FunctionTracer()
        self.variable_tracker = VariableTracker()
        self.memory_tracker = MemoryTracker()
        self.logger = get_logger(__name__)
        
    def enable_all(self) -> None:
        """Enable all instrumentation components."""
        self.function_tracer.enable()
        self.variable_tracker.enable()
        self.memory_tracker.enable()
        self.memory_tracker.start_monitoring()
        self.logger.info("All instrumentation components enabled")
        
    def disable_all(self) -> None:
        """Disable all instrumentation components."""
        self.function_tracer.disable()
        self.variable_tracker.disable()
        self.memory_tracker.stop_monitoring()
        self.memory_tracker.disable()
        self.logger.info("All instrumentation components disabled")
        
    def get_call_stack(self) -> List[CallEvent]:
        """Get the current call stack."""
        return list(self.function_tracer.call_stack)
        
    def get_variable_history(self, var_name: Optional[str] = None) -> Dict[str, List[VariableSnapshot]]:
        """Get variable change history."""
        if var_name:
            return {var_name: list(self.variable_tracker.variable_history[var_name])}
        return {k: list(v) for k, v in self.variable_tracker.variable_history.items()}
        
    def get_performance_data(self) -> List[PerformanceSnapshot]:
        """Get collected performance data."""
        return list(self.function_tracer.performance_history)
        
    def get_memory_snapshots(self) -> List[PerformanceSnapshot]:
        """Get memory usage snapshots."""
        return list(self.memory_tracker.memory_snapshots)
        
    def get_gc_stats(self) -> List[Dict[str, Any]]:
        """Get garbage collection statistics."""
        return list(self.memory_tracker.gc_stats)
        
    def reset_all(self) -> None:
        """Reset all collected data."""
        self.function_tracer.call_stack.clear()
        self.function_tracer.performance_history.clear()
        self.function_tracer.call_counts.clear()
        
        self.variable_tracker.variable_history.clear()
        self.variable_tracker.var_snapshots.clear()
        self.variable_tracker.tracked_vars.clear()
        
        self.memory_tracker.memory_snapshots.clear()
        self.memory_tracker.gc_stats.clear()
        
        self.logger.info("All instrumentation data reset")


# Global instrumentation manager instance
instrumentation_manager = InstrumentationManager()


def trace_function(func: Callable) -> Callable:
    """Decorator to trace function calls."""
    return instrumentation_manager.function_tracer.trace_function(func)


def track_variable(name: str, value: Any) -> None:
    """Track a variable's state change."""
    instrumentation_manager.variable_tracker.track_variable(name, value)


def get_instrumentation_data() -> Dict[str, Any]:
    """Get all collected instrumentation data."""
    return {
        'call_stack': instrumentation_manager.get_call_stack(),
        'variable_history': instrumentation_manager.get_variable_history(),
        'performance_data': instrumentation_manager.get_performance_data(),
        'memory_snapshots': instrumentation_manager.get_memory_snapshots(),
        'gc_stats': instrumentation_manager.get_gc_stats()
    }
