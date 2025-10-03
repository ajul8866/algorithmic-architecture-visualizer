"""
Code instrumentation module for runtime tracking.

This module provides decorators and monkey-patching utilities
to track function calls, variable states, and execution flow.
"""

import builtins
import functools
import inspect
import sys
import threading
import time
import traceback
from collections import defaultdict
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from .config import config
from .data_models import CallEvent, VariableSnapshot, FunctionInfo
from .logger import get_logger
from .performance_tracker import performance_tracker

logger = get_logger(__name__)


class CallStackManager:
    """Manages the call stack during execution."""
    
    def __init__(self):
        """Initialize call stack manager."""
        self._stack: List[CallEvent] = []
        self._lock = threading.Lock()
        self._call_events: List[CallEvent] = []
        self._active_threads: Set[int] = set()
        
    def push_call(self, func_name: str, args: Tuple[Any, ...], kwargs: Dict[str, Any]) -> CallEvent:
        """Push a new function call onto the stack."""
        with self._lock:
            event = CallEvent(
                id=len(self._call_events),
                function_name=func_name,
                args=args,
                kwargs=kwargs,
                timestamp=time.time(),
                thread_id=threading.get_ident(),
                depth=len(self._stack)
            )
            
            self._stack.append(event)
            self._call_events.append(event)
            self._active_threads.add(event.thread_id)
            
            # Record function entry with performance tracker
            performance_tracker.record_function_entry(func_name)
            
            return event
    
    def pop_call(self, return_value: Any = None, exception: Optional[Exception] = None) -> Optional[CallEvent]:
        """Pop the current function call from the stack."""
        with self._lock:
            if not self._stack:
                return None
                
            event = self._stack.pop()
            
            # Update event with completion details
            event.return_value = return_value
            event.exception = exception
            event.duration = time.time() - event.timestamp
            
            # Record function exit with performance tracker
            performance_tracker.record_function_exit(event.function_name)
            
            return event
    
    def get_current_depth(self, thread_id: Optional[int] = None) -> int:
        """Get the current call stack depth."""
        with self._lock:
            if thread_id:
                return sum(1 for e in self._stack if e.thread_id == thread_id)
            return len(self._stack)
    
    def get_call_events(self) -> List[CallEvent]:
        """Get all recorded call events."""
        with self._lock:
            return self._call_events.copy()
    
    def get_active_stack(self) -> List[CallEvent]:
        """Get the current active call stack."""
        with self._lock:
            return self._stack.copy()
    
    def reset(self) -> None:
        """Reset the call stack manager."""
        with self._lock:
            self._stack.clear()
            self._call_events.clear()
            self._active_threads.clear()


class VariableTracker:
    """Tracks variable states during execution."""
    
    def __init__(self):
        """Initialize variable tracker."""
        self._snapshots: List[VariableSnapshot] = []
        self._lock = threading.Lock()
        self._tracked_modules: Set[str] = set()
        
    def track_module(self, module_name: str) -> None:
        """Add a module to track variables from."""
        with self._lock:
            self._tracked_modules.add(module_name)
    
    def capture_snapshot(self, frame, event: str) -> Optional[VariableSnapshot]:
        """Capture a variable snapshot from the current frame."""
        if event not in ('line', 'call', 'return'):
            return None
            
        # Only track frames from modules we're interested in
        module_name = frame.f_globals.get('__name__', '')
        if module_name not in self._tracked_modules:
            return None
            
        try:
            # Capture local variables
            local_vars = {}
            for name, value in frame.f_locals.items():
                # Skip special variables and large objects
                if not name.startswith('__') and not inspect.ismodule(value):
                    try:
                        # Get variable size approximation
                        size = sys.getsizeof(value)
                        if size < config.get('instrumentation.max_var_size', 10240):  # 10KB default
                            local_vars[name] = {
                                'type': type(value).__name__,
                                'size': size,
                                'repr': repr(value)[:100],  # Truncate long representations
                                'id': id(value)
                            }
                    except Exception:
                        # Skip variables that can't be introspected
                        continue
            
            if not local_vars:
                return None
                
            snapshot = VariableSnapshot(
                timestamp=time.time(),
                frame_info=f'{module_name}:{frame.f_lineno}',
                variables=local_vars,
                thread_id=threading.get_ident()
            )
            
            with self._lock:
                self._snapshots.append(snapshot)
            
            return snapshot
            
        except Exception as e:
            logger.debug(f"Error capturing variable snapshot: {e}")
            return None
    
    def get_snapshots(self) -> List[VariableSnapshot]:
        """Get all variable snapshots."""
        with self._lock:
            return self._snapshots.copy()
    
    def reset(self) -> None:
        """Reset the variable tracker."""
        with self._lock:
            self._snapshots.clear()
            self._tracked_modules.clear()


class InstrumentationManager:
    """Main instrumentation manager that coordinates all tracking."""
    
    def __init__(self):
        """Initialize instrumentation manager."""
        self.call_stack = CallStackManager()
        self.variable_tracker = VariableTracker()
        self._instrumented_functions: Set[Callable] = set()
        self._original_functions: Dict[Callable, Callable] = {}
        self._is_active = False
        self._trace_function: Optional[Callable] = None
        
    def instrument_function(self, func: Callable) -> Callable:
        """Instrument a single function for tracking."""
        if func in self._instrumented_functions:
            return func
            
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Push call onto stack
            event = self.call_stack.push_call(func.__name__, args, kwargs)
            
            try:
                # Execute the original function
                result = func(*args, **kwargs)
                
                # Pop call with successful result
                self.call_stack.pop_call(return_value=result)
                
                return result
                
            except Exception as e:
                # Pop call with exception
                self.call_stack.pop_call(exception=e)
                raise
        
        # Store original function and mark as instrumented
        self._original_functions[wrapper] = func
        self._instrumented_functions.add(func)
        
        return wrapper
    
    def instrument_module(self, module) -> None:
        """Instrument all functions in a module."""
        if not hasattr(module, '__name__'):
            raise ValueError("Invalid module object")
            
        module_name = module.__name__
        logger.debug(f"Instrumenting module: {module_name}")
        
        # Track variables from this module
        self.variable_tracker.track_module(module_name)
        
        # Instrument all functions and methods
        for name, obj in inspect.getmembers(module):
            if inspect.isfunction(obj) and obj.__module__ == module_name:
                try:
                    # Replace the function with instrumented version
                    setattr(module, name, self.instrument_function(obj))
                except Exception as e:
                    logger.warning(f"Could not instrument function {name}: {e}")
            elif inspect.isclass(obj) and obj.__module__ == module_name:
                # Instrument methods in the class
                for method_name, method in inspect.getmembers(obj, inspect.isfunction):
                    if method.__module__ == module_name:
                        try:
                            setattr(obj, method_name, self.instrument_function(method))
                        except Exception as e:
                            logger.warning(f"Could not instrument method {method_name}: {e}")
    
    def _trace_calls(self, frame, event, arg):
        """Trace function for capturing line-by-line execution."""
        if not self._is_active:
            return None
            
        try:
            # Capture variable snapshots
            self.variable_tracker.capture_snapshot(frame, event)
        except Exception as e:
            logger.debug(f"Error in trace function: {e}")
        
        return self._trace_function
    
    def start_instrumentation(self) -> None:
        """Start global instrumentation."""
        if self._is_active:
            logger.warning("Instrumentation is already active")
            return
            
        self._is_active = True
        
        # Start performance tracking
        performance_tracker.start_tracking()
        
        # Set up tracing
        self._trace_function = self._trace_calls
        sys.settrace(self._trace_function)
        
        logger.info("Started code instrumentation")
    
    def stop_instrumentation(self) -> None:
        """Stop global instrumentation."""
        if not self._is_active:
            return
            
        self._is_active = False
        
        # Stop tracing
        sys.settrace(None)
        
        # Stop performance tracking
        performance_tracker.stop_tracking()
        
        logger.info("Stopped code instrumentation")
    
    def get_execution_data(self) -> Dict:
        """Get all collected execution data."""
        return {
            'call_events': [event.to_dict() for event in self.call_stack.get_call_events()],
            'variable_snapshots': [snapshot.to_dict() for snapshot in self.variable_tracker.get_snapshots()],
            'performance': performance_tracker.get_performance_summary()
        }
    
    def reset(self) -> None:
        """Reset all instrumentation data."""
        self.stop_instrumentation()
        self.call_stack.reset()
        self.variable_tracker.reset()
        performance_tracker.reset()
        self._instrumented_functions.clear()
        self._original_functions.clear()


# Global instrumentation manager instance
instrumentation_manager = InstrumentationManager()


# Decorator for easy function instrumentation
def track_execution(func: Callable) -> Callable:
    """Decorator to track function execution."""
    return instrumentation_manager.instrument_function(func)


def monkey_patch_builtins() -> None:
    """Monkey-patch built-in functions for tracking."""
    if not config.get('instrumentation.patch_builtins', False):
        return
        
    logger.info("Monkey-patching built-in functions")
    
    # Track common built-in functions
    builtins_to_track = ['print', 'len', 'range', 'enumerate', 'map', 'filter']
    
    for name in builtins_to_track:
        if hasattr(builtins, name):
            original_func = getattr(builtins, name)
            if original_func not in instrumentation_manager._instrumented_functions:
                try:
                    patched_func = instrumentation_manager.instrument_function(original_func)
                    setattr(builtins, f"_{name}_original", original_func)
                    setattr(builtins, name, patched_func)
                except Exception as e:
                    logger.warning(f"Could not patch builtin {name}: {e}")
