"""Provides instrumentation capabilities for tracking code execution."""
import sys
import inspect
import time
import psutil
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from .logger import get_logger
from .performance_tracker import PerformanceTracker
from .data_models import FunctionCall, VariableState

logger = get_logger(__name__)

class Instrumentor:
    """Handles the instrumentation of Python code for execution tracking."""

    def __init__(self, performance_tracker: PerformanceTracker):
        self._tracker = performance_tracker
        self._instrumented_modules: Dict[str, Dict[str, Any]] = {}
        self._active_instrumentations: Dict[str, Dict] = {}
        self._tracer_active = False

    def start_tracing(self) -> None:
        """Activate the system-level trace function."""
        if self._tracer_active:
            logger.warning("Tracing is already active. Ignoring call to start_tracing.")
            return
        sys.settrace(self._trace_calls)
        self._tracer_active = True
        logger.info("Tracing started.")

    def stop_tracing(self) -> None:
        """Deactivate the system-level trace function."""
        if not self._tracer_active:
            return
        sys.settrace(None)
        self._tracer_active = False
        logger.info("Tracing stopped.")

    def _trace_calls(self, frame, event, arg):
        """The trace function passed to sys.settrace()."""
        # We only care about 'call' events at the top level for now
        if event == 'call':
            code = frame.f_code
            # Ignore CPython internal frames and our own instrumentation
            if code.co_filename.startswith(('<', '[')) or 'instrumentation' in code.co_filename:
                return
            
            func_name = code.co_name
            file_path = code.co_filename
            line_number = code.co_firstlineno
            parent_frame = frame.f_back
            parent_name = parent_frame.f_code.co_name if parent_frame else 'N/A'
            parent_file = parent_frame.f_code.co_filename if parent_frame else 'N/A'
            
            self._track_function_entry(
                func_name=func_name,
                file_path=file_path,
                line_number=line_number,
                parent_name=parent_name,
                parent_file=parent_file
            )
            
            # Return a local trace function to watch for returns
            return self._trace_returns

    def _trace_returns(self, frame, event, arg):
        """Local trace function to watch for 'return' events."""
        if event == 'return':
            code = frame.f_code
            func_name = code.co_name
            file_path = code.co_filename
            return_value = str(arg)

            self._track_function_exit(
                func_name=func_name,
                file_path=file_path,
                return_value=return_value
            )

    def _track_function_entry(self, func_name: str, file_path: str, line_number: int, parent_name: str, parent_file: str):
        """Record the entry into a function."""
        call_data = FunctionCall(
            name=func_name,
            file_path=file_path,
            line_number=line_number,
            parent=parent_name,
            args=self._get_func_args_from_frame(sys._getframe(2)),
            timestamp=time.time(),
            call_stack=self._get_current_call_stack()
        )
        self._tracker.log_function_call(call_data)

    def _track_function_exit(self, func_name: str, file_path: str, return_value: str):
        """Record the exit from a function."""
        self._tracker.log_function_return(func_name, file_path, return_value, time.time())

    def _get_func_args_from_frame(self, frame) -> Dict[str, Any]:
        """Extract function arguments from a given frame."""
        args_info = inspect.getargvalues(frame)
        args = {}
        for arg_name in args_info.args:
            args[arg_name] = str(args_info.locals[arg_name])
        if args_info.keywords:
            for k, v in args_info.locals[args_info.keywords].items():
                args[f"**{k}"] = str(v)
        return args
        
    def _get_current_call_stack(self) -> List[Tuple[str, str, int]]:
        """Gets the current call stack as a list of (function, file, line) tuples."""
        stack = []
        for frame_info in inspect.stack()[3:]: # Skip self and _trace frames
            frame = frame_info.frame
            code = frame.f_code
            stack.append((code.co_name, code.co_filename, frame.f_lineno))
        return stack

    def instrument_function(self, func: Callable) -> Callable:
        """Decorator to instrument a single function."""
        # Store original function info to enable de-instrumentation
        func_name = f"{func.__module__}.{func.__name__}"
        if func_name not in self._active_instrumentations:
            self._active_instrumentations[func_name] = {
                'original': func,
                'wrapper': None
            }

        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            process = psutil.Process()
            mem_before = process.memory_info().rss
            
            # Log entry
            call_data = FunctionCall(
                name=func.__name__,
                file_path=inspect.getfile(func),
                line_number=func.__code__.co_firstlineno,
                args={**{f"arg{i}": v for i, v in enumerate(args)}, **kwargs},
                timestamp=time.time(),
                call_stack=self._get_current_call_stack()
            )
            self._tracker.log_function_call(call_data)

            try:
                result = func(*args, **kwargs)
                
                # Log variable state before return
                local_vars = {}
                caller_frame = inspect.currentframe().f_back
                if caller_frame:
                    for name, val in caller_frame.f_locals.items():
                        if not name.startswith('__'):
                            local_vars[name] = str(val)
                    self._tracker.log_variable_state(VariableState(
                        scope=func.__name__,
                        variables=local_vars,
                        timestamp=time.time()
                    ))
                
                # Log successful exit
                self._tracker.log_function_return(func.__name__, inspect.getfile(func), str(result), time.time())
                return result

            except Exception as e:
                # Log exception
                self._tracker.log_function_return(func.__name__, inspect.getfile(func), f"Exception: {e}", time.time())
                raise
            finally:
                end_time = time.perf_counter()
                mem_after = process.memory_info().rss
                self._tracker.log_resource_usage(func.__name__, end_time - start_time, mem_after - mem_before)

        # Store the created wrapper
        self._active_instrumentations[func_name]['wrapper'] = wrapper
        return wrapper

    def uninstrument_function(self, func_name: str) -> bool:
        """Restores a previously instrumented function to its original state."""
        if func_name in self._active_instrumentations:
            # This is tricky. Replacing functions in other modules is complex.
            # For now, we just remove it from our registry.
            # A more robust solution might involve weakrefs or direct module manipulation.
            del self._active_instrumentations[func_name]
            logger.info(f"Un-instrumented function: {func_name}")
            return True
        return False

    def instrument_module(self, module_name: str, only_functions: bool = True) -> None:
        """Instruments all functions in a given module."""
        try:
            module = sys.modules[module_name]
        except KeyError:
            logger.error(f"Module '{module_name}' not found. Cannot instrument.")
            return

        if module_name in self._instrumented_modules:
            logger.warning(f"Module '{module_name}' is already instrumented.")
            return
            
        instrumented_count = 0
        for name, obj in inspect.getmembers(module):
            if only_functions:
                if inspect.isfunction(obj) and obj.__module__ == module_name:
                    setattr(module, name, self.instrument_function(obj))
                    instrumented_count += 1
            elif inspect.isfunction(obj) or inspect.isclass(obj):
                # This is more complex - requires iterating over class methods too
                pass # Placeholder for future class-level instrumentation

        self._instrumented_modules[module_name] = module.__dict__.copy()
        logger.info(f"Instrumented module '{module_name}'. {instrumented_count} functions patched.")

    def uninstrument_module(self, module_name: str) -> None:
        """Restores all instrumented functions in a given module."""
        if module_name not in self._instrumented_modules:
            logger.warning(f"Module '{module_name}' was not instrumented. Cannot uninstrument.")
            return
        
        module = sys.modules[module_name]
        original_module_dict = self._instrumented_modules[module_name]
        
        # Find members that were changed and restore them
        for name, original_obj in original_module_dict.items():
            if hasattr(module, name):
                current_obj = getattr(module, name)
                if current_obj is not original_obj:
                    setattr(module, name, original_obj)

        del self._instrumented_modules[module_name]
        logger.info(f"Un-instrumented module '{module_name}'.")

# Global instance for easy access
_instrumentor_instance: Optional[Instrumentor] = None

def get_instrumentor() -> Optional[Instrumentor]:
    """Retrieves the singleton Instrumentor instance."""
    return _instrumentor_instance

def initialize_instrumentor(performance_tracker: PerformanceTracker) -> Instrumentor:
    """Initializes the global Instrumentor instance."""
    global _instrumentor_instance
    if _instrumentor_instance is None:
        _instrumentor_instance = Instrumentor(performance_tracker)
        logger.info("Instrumentor initialized.")
    return _instrumentor_instance

def track_execution(func: Callable) -> Callable:
    """Convenient decorator for the global instrumentor instance."""
    instrumentor = get_instrumentor()
    if instrumentor is None:
        raise RuntimeError("Instrumentor has not been initialized. Call initialize_instrumentor first.")
    return instrumentor.instrument_function(func)
