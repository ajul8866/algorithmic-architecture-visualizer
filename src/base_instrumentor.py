import sys
import inspect
import importlib
from types import FunctionType, MethodType
from typing import Dict, Any, Callable, Optional, List, Set

from src.data_models import (
    ExecutionNode,
    ExecutionEdge,
    VariableSnapshot,
    ExecutionGraph
)
from src.logger import get_logger

logger = get_logger(__name__)


class BaseInstrumentor:
    """
    Base class for instrumenting Python code execution.
    Provides core monkey-patching mechanisms to track function calls,
    variable states, and control flow.
    """

    def __init__(self):
        self._wrapped_functions: Dict[Callable, Callable] = {}
        self._execution_graph: ExecutionGraph = ExecutionGraph()
        self._current_path: List[str] = []
        self._enabled = False

    def instrument(self, target_object: Any):
        """
        Instrument a Python object (module, class, or function).
        Wraps all methods and functions to add tracking.
        """
        if inspect.ismodule(target_object):
            self._instrument_module(target_object)
        elif inspect.isclass(target_object):
            self._instrument_class(target_object)
        elif inspect.isfunction(target_object) or inspect.ismethod(target_object):
            self._instrument_function(target_object)
        else:
            logger.error(f"Cannot instrument object of type {type(target_object)}")

    def _instrument_module(self, module):
        """Instrument all classes and functions in a module."""
        logger.info(f"Instrumenting module: {module.__name__}")
        for name, obj in inspect.getmembers(module):
            if inspect.isclass(obj) and obj.__module__ == module.__name__:
                self._instrument_class(obj)
            elif inspect.isfunction(obj) and obj.__module__ == module.__name__:
                self._instrument_function(obj)

    def _instrument_class(self, cls):
        """Instrument all methods of a class."""
        logger.info(f"Instrumenting class: {cls.__name__}")
        for name, method in inspect.getmembers(cls, inspect.isfunction):
            # Avoid wrapping private/special methods if not necessary
            if name.startswith('_') and not name.startswith('__'):
                continue
            self._instrument_function(method, class_context=cls)

    def _instrument_function(self, func: Callable, class_context: Optional[type] = None):
        """Wrap a single function or method with a tracking wrapper."""
        if func in self._wrapped_functions:
            return # Already instrumented

        func_name = func.__name__
        if class_context:
            full_name = f"{class_context.__name__}.{func_name}"
            # Bind the method to the class to replace it correctly
            bound_method = MethodType(func, class_context)
            target_wrapper = self._create_wrapper(bound_method, full_name)
            setattr(class_context, func_name, target_wrapper)
        else:
            full_name = f"{func.__module__}.{func_name}"
            target_wrapper = self._create_wrapper(func, full_name)
            # Replace function in its module
            module = inspect.getmodule(func)
            if module:
                setattr(module, func_name, target_wrapper)

        self._wrapped_functions[func] = target_wrapper
        logger.debug(f"Instrumented function: {full_name}")

    def _create_wrapper(self, original_func: Callable, full_name: str) -> Callable:
        """
        Create the wrapper function that will be called instead of the original.
        This is the core of the instrumentation logic.
        """
        @functools.wraps(original_func)
        def wrapper(*args, **kwargs):
            if not self._enabled:
                return original_func(*args, **kwargs)

            call_id = full_name
            self._current_path.append(call_id)
            
            node = ExecutionNode(
                id=call_id,
                type='function',
                name=call_id,
                file=inspect.getfile(original_func),
                line=inspect.getsourcelines(original_func)[1],
            )
            self._execution_graph.add_node(node)
            
            if len(self._current_path) > 1:
                parent_call_id = self._current_path[-2]
                edge = ExecutionEdge(source=parent_call_id, target=call_id, type='call')
                self._execution_graph.add_edge(edge)
            
            # Pre-execution snapshot
            self._capture_snapshot(f"{call_id}_pre", args, kwargs)
            
            try:
                result = original_func(*args, **kwargs)
                # Post-execution snapshot
                self._capture_snapshot(f"{call_id}_post", args, kwargs, result)
                return result
            except Exception as e:
                logger.error(f"Exception in instrumented function {call_id}: {e}")
                self._capture_snapshot(f"{call_id}_error", args, kwargs, exception=str(e))
                raise
            finally:
                self._current_path.pop()

        return wrapper

    def _capture_snapshot(self, snapshot_id: str, args: tuple, kwargs: dict, result: Any = None, exception: Optional[str] = None):
        """
        Capture the state of variables at a specific point in execution.
        """
        snapshot = VariableSnapshot(
            id=snapshot_id,
            locals=locals().copy(),
            globals=globals().copy(),
            result=result,
            exception=exception
        )
        self._execution_graph.add_snapshot(snapshot)

    def start(self):
        """Enable instrumentation."""
        if not self._enabled:
            logger.info("Starting instrumentation...")
            self._enabled = True
            self._execution_graph = ExecutionGraph()
            self._current_path = []

    def stop(self):
        """Disable instrumentation."""
        if self._enabled:
            logger.info("Stopping instrumentation...")
            self._enabled = False

    def get_execution_graph(self) -> ExecutionGraph:
        """Return the collected execution data."""
        return self._execution_graph

    def restore(self):
        """Unwrap all instrumented functions to restore original behavior."""
        logger.info("Restoring original functions...")
        for original_func, wrapped_func in self._wrapped_functions.items():
            # Find where the wrapped function lives and replace it with the original
            module = inspect.getmodule(wrapped_func)
            if module:
                for name, obj in inspect.getmembers(module):
                    if obj is wrapped_func:
                        setattr(module, name, original_func)
                        break
        self._wrapped_functions.clear()
        logger.info("Original functions restored.")

# Required for functools.wraps in the wrapper
import functools
