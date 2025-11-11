import sys
import inspect
import threading
import time
import psutil
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Set

from .logger import get_logger
from .data_models import CallEvent, VariableEvent, PerformanceSnapshot
from .performance_tracker import PerformanceTracker

logger = get_logger(__name__)

class InstrumentationError(Exception):
    """Custom exception for instrumentation errors."""
    pass

class InstrumentationManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):
            with self._lock:
                if not hasattr(self, '_initialized'):
                    self._initialized = True
                    self._instrumented_modules: Set[str] = set()
                    self._instrumented_functions: Set[Callable] = set()
                    self._original_functions: Dict[Callable, Callable] = {}
                    self._events: List[Dict] = []
                    self._event_lock = threading.Lock()
                    self._performance_tracker = PerformanceTracker()
                    self._is_active = False
                    self._thread_local = threading.local()
                    self._call_stack = threading.local()
                    self._variable_state = threading.local()
                    logger.debug("InstrumentationManager initialized.")

    @property
    def is_active(self) -> bool:
        return self._is_active

    def start(self):
        """Activate instrumentation."""
        with self._lock:
            if self._is_active:
                logger.warning("Instrumentation is already active.")
                return
            self._is_active = True
            self._performance_tracker.start()
            logger.info("Instrumentation activated.")

    def stop(self):
        """Deactivate instrumentation and clear data."""
        with self._lock:
            if not self._is_active:
                logger.warning("Instrumentation is not active.")
                return
            self._is_active = False
            self._performance_tracker.stop()
            self.clear_data()
            logger.info("Instrumentation deactivated.")

    def clear_data(self):
        """Clear all collected events and local thread data."""
        with self._event_lock:
            self._events = []
        self._call_stack = threading.local()
        self._variable_state = threading.local()
        logger.debug("Instrumentation data cleared.")

    def get_events(self) -> List[Dict]:
        """Return a copy of the collected events."""
        with self._event_lock:
            return list(self._events)

    def _get_current_stack(self) -> List[Dict]:
        """Retrieve the call stack for the current thread."""
        if not hasattr(self._thread_local, 'stack'):
            self._thread_local.stack = []
        return self._thread_local.stack

    def _get_current_locals(self) -> Dict[str, Any]:
        """Retrieve the variable state for the current thread."""
        if not hasattr(self._thread_local, 'locals'):
            self._thread_local.locals = {}
        return self._thread_local.locals

    def _record_event(self, event_type: str, data: Dict):
        """Thread-safely record an instrumentation event."""
        if not self._is_active:
            return
        try:
            with self._event_lock:
                event = {
                    'timestamp': time.perf_counter(),
                    'type': event_type,
                    'thread_id': threading.get_ident(),
                    **data
                }
                self._events.append(event)
        except Exception as e:
            logger.error(f"Failed to record event: {e}", exc_info=True)

    def instrument_module(self, module_name: str, whitelist: Optional[List[str]] = None):
        """Instrument all user-defined functions in a module."""
        if module_name in self._instrumented_modules:
            logger.debug(f"Module '{module_name}' already instrumented.")
            return

        logger.info(f"Attempting to instrument module '{module_name}'...")
        if module_name not in sys.modules:
            raise InstrumentationError(f"Module '{module_name}' is not loaded.")

        module = sys.modules[module_name]
        members = inspect.getmembers(module, inspect.isfunction)

        instrumented_count = 0
        for name, func in members:
            if func.__module__ == module_name and func not in self._instrumented_functions:
                try:
                    # Apply whitelist if provided
                    if whitelist and name not in whitelist:
                        continue
                    # Avoid instrumenting the instrumentation code itself
                    if func.__module__ == __name__:
                        continue
                    self.instrument_function(func)
                    instrumented_count += 1
                except Exception as e:
                    logger.error(f"Failed to instrument function {name}: {e}", exc_info=True)

        self._instrumented_modules.add(module_name)
        logger.info(f"Successfully instrumented {instrumented_count} functions in module '{module_name}'.")

    def instrument_function(self, func: Callable):
        """Monkey-patch a function to add instrumentation."""
        if func in self._instrumented_functions:
            return
        if func is None or not callable(func):
            raise InstrumentationError("Provided object is not a callable function.")

        logger.debug(f"Instrumenting function: {func.__module__}.{func.__qualname__}")

        @wraps(func)
        def instrumented_wrapper(*args, **kwargs):
            if not self._is_active:
                # If instrumentation is globally disabled, just call the original function
                return self._original_functions[func](*args, **kwargs)

            call_start_time = time.perf_counter()
            func_name = func.__qualname__
            module_name = func.__module__
            current_stack = self._get_current_stack()
            parent_id = current_stack[-1]['call_id'] if current_stack else None
            
            # Use a simple counter for call_id for this implementation
            if not hasattr(instrumented_wrapper, '_call_counter'):
                instrumented_wrapper._call_counter = 0
            call_id = f"{func_name}_{instrumented_wrapper._call_counter}"
            instrumented_wrapper._call_counter += 1

            call_stack_info = {'call_id': call_id, 'func_name': func_name}
            current_stack.append(call_stack_info)

            # Record 'call' event
            self._record_event('call', {
                'module': module_name,
                'function': func_name,
                'args': [repr(a) for a in args],
                'kwargs': {k: repr(v) for k, v in kwargs.items()},
                'parent_call_id': parent_id,
                'call_id': call_id,
            })
            self._performance_tracker.start_call(call_id)

            # Track initial state of arguments and locals
            try:
                frame = inspect.currentframe()
                if frame and frame.f_back:
                    local_vars = frame.f_back.f_locals
                    # Save variables from the frame of the original function
                    self._thread_local.locals = {k: v for k, v in local_vars.items() if not k.startswith('_')}
            except Exception as e:
                logger.error(f"Could not capture initial locals for {func_name}: {e}")
                self._thread_local.locals = {}

            # Execute the original function
            try:
                result = self._original_functions[func](*args, **kwargs)
                outcome = 'success'
                result_repr = repr(result)
            except Exception as e:
                outcome = 'error'
                result_repr = f"Exception: {repr(e)}"
                raise
            finally:
                call_end_time = time.perf_counter()
                duration = call_end_time - call_start_time
                current_stack.pop()

                # Record 'return' event
                self._record_event('return', {
                    'module': module_name,
                    'function': func_name,
                    'call_id': call_id,
                    'outcome': outcome,
                    'result': result_repr,
                    'duration': duration,
                })
                self._performance_tracker.end_call(call_id)
                
                # Reset local variables for the thread
                self._thread_local.locals = {}

            return result

        self._original_functions[func] = func
        self._instrumented_functions.add(func)

        # Replace the function with the wrapper in its module
        module = sys.modules[func.__module__]
        setattr(module, func.__name__, instrumented_wrapper)

    def deinstrument_function(self, func: Callable):
        """Restore a function to its original implementation."""
        if func not in self._instrumented_functions:
            logger.warning(f"Function {func.__qualname__} is not instrumented.")
            return

        logger.debug(f"De-instrumenting function: {func.__qualname__}")
        original_func = self._original_functions[func]
        module = sys.modules[func.__module__]
        setattr(module, func.__name__, original_func)

        del self._original_functions[func]
        self._instrumented_functions.remove(func)

# Global singleton instance
instrumentation_manager = InstrumentationManager()

# Exposed functions for easy use
def start_instrumentation():
    instrumentation_manager.start()

def stop_instrumentation():
    instrumentation_manager.stop()

def get_instrumented_data() -> List[Dict]:
    events = instrumentation_manager.get_events()
    performance_data = instrumentation_manager._performance_tracker.get_metrics()
    
    # Combine events and performance data into a single structure
    return {
        'events': events,
        'performance': performance_data,
        'system_info': {
            'cpu_count': psutil.cpu_count(),
            'memory_total': psutil.virtual_memory().total,
        }
    }

def instrument_module(module_name: str, whitelist: Optional[List[str]] = None):
    instrumentation_manager.instrument_module(module_name, whitelist)
