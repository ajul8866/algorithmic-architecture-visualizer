import sys
import inspect
import functools
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional, Type


class BaseInstrumentor(ABC):
    """
    Abstract base class for code instrumentation.
    Provides a framework for monkey-patching and tracking execution state.
    """

    def __init__(self):
        self._patches: Dict[Any, Callable] = {}
        self._wrapped_objects: List[Any] = []

    @abstractmethod
    def trace_call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Called when a traced function is invoked.
        Should execute the function and record relevant data.
        """
        pass

    def _create_wrapper(self, func: Callable, class_name: Optional[str] = None) -> Callable:
        """
        Creates a wrapper function that calls trace_call.
        """
        if inspect.ismethod(func):
            func_name = f"{class_name}.{func.__name__}" if class_name else func.__name__
        elif inspect.isfunction(func):
            func_name = f"{func.__module__}.{func.__name__}"
        else:
            func_name = str(func)

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return self.trace_call(func, func_name, *args, **kwargs)
        return wrapper

    def patch_module(self, module_name: str) -> None:
        """
        Patches all functions and methods in a given module.
        """
        if module_name not in sys.modules:
            try:
                __import__(module_name)
            except ImportError as e:
                print(f"Warning: Could not import module '{module_name}' for instrumentation: {e}")
                return

        module = sys.modules[module_name]
        class_name = None

        for name, obj in inspect.getmembers(module):
            if inspect.isclass(obj):
                self._patch_class(obj)
            elif inspect.isfunction(obj) and obj.__module__ == module.__name__:
                self._patch_function(module, name, obj)

    def _patch_class(self, cls: Type) -> None:
        """
        Patches all methods in a given class.
        """
        for name, method in inspect.getmembers(cls, inspect.isfunction):
            if not name.startswith('__') or name == '__init__':
                wrapped_method = self._create_wrapper(method, class_name=cls.__name__)
                setattr(cls, name, wrapped_method)
                self._patches[cls.__name__ + '.' + name] = method
                self._wrapped_objects.append((cls, name))

    def _patch_function(self, module: Any, name: str, func: Callable) -> None:
        """
        Patches a single function in a module.
        """
        if name.startswith('_') and not name.startswith('__'):
            return

        wrapped_func = self._create_wrapper(func)
        setattr(module, name, wrapped_func)
        self._patches[func.__module__ + '.' + name] = func
        self._wrapped_objects.append((module, name))

    def unpatch_all(self) -> None:
        """
        Restores all patched objects to their original state.
        """
        for module_or_class, name in self._wrapped_objects:
            if module_or_class is not None:
                for patched_name, original_func in self._patches.items():
                    parts = patched_name.split('.')
                    if parts[-1] == name and '.'.join(parts[:-1]) in (module_or_class.__name__, module_or_class.__name__ + '.' + module_or_class.__class__.__name__):
                        setattr(module_or_class, name, original_func)
                        break

        self._patches.clear()
        self._wrapped_objects.clear()
        print("Unpatched all instrumented objects.")