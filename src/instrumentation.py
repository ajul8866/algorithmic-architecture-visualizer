import sys
import inspect
import functools
from typing import Callable, Any, Dict, List
import importlib
import types


class CallTrace:
    def __init__(self, func_name: str, args: tuple, kwargs: dict):
        self.func_name = func_name
        self.args = args
        self.kwargs = kwargs
        self.return_value = None
        self.error = None
        self.local_variables = {}

    def __repr__(self) -> str:
        return f"<CallTrace {self.func_name}(...)"


class Instrumentor:
    def __init__(self):
        self._traces: List[CallTrace] = []
        self._instrumented_modules: Dict[str, Dict[str, Callable]] = {}
        self._active_trace: CallTrace = None

    def start_instrumentation(self, target_module_name: str):
        if target_module_name in self._instrumented_modules:
            return

        self._instrumented_modules[target_module_name] = {}
        
        try:
            target_module = importlib.import_module(target_module_name)
        except ImportError:
            print(f"Warning: Could not import module '{target_module_name}' for instrumentation.", file=sys.stderr)
            return

        for name, obj in inspect.getmembers(target_module):
            if inspect.isfunction(obj) and obj.__module__ == target_module_name:
                self._instrument_function(obj)
                self._instrumented_modules[target_module_name][name] = obj

            if inspect.isclass(obj) and obj.__module__ == target_module_name:
                for method_name, method_obj in inspect.getmembers(obj, inspect.isfunction):
                    if method_obj.__module__ == target_module_name:
                        self._instrument_function(method_obj)
                        self._instrumented_modules[target_module_name][f"{name}.{method_name}"] = method_obj

    def _instrument_function(self, func: Callable) -> None:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            trace = CallTrace(func.__name__, args, kwargs)
            self._active_trace = trace

            try:
                return_value = func(*args, **kwargs)
                trace.return_value = return_value
                return return_value
            except Exception as e:
                trace.error = e
                raise
            finally:
                frame = inspect.currentframe()
                try:
                    # Go back 2 frames to get the context of the original function call
                    caller_frame = frame.f_back.f_back
                    if caller_frame:
                        trace.local_variables = caller_frame.f_locals.items()
                finally:
                    del frame
                self._traces.append(trace)
                self._active_trace = None

        if hasattr(func, '__self__'):
            # Method
            func.__self__.__dict__[func.__name__] = wrapper
        elif inspect.ismethod(func):
            # Unbound method
            setattr(func.__self__, func.__name__, wrapper)
        else:
            # Function
            module_name = func.__module__
            module = sys.modules.get(module_name)
            if module:
                setattr(module, func.__name__, wrapper)

    def stop_instrumentation(self):
        # This is a simplified restoration. A more robust implementation would
        # store the original functions and restore them.
        print("Instrumentation stopped. Note: Original functions may remain wrapped.")
        self._instrumented_modules.clear()

    def get_traces(self) -> List[CallTrace]:
        return self._traces

    def clear_traces(self):
        self._traces.clear()

    def get_last_trace(self) -> CallTrace:
        return self._traces[-1] if self._traces else None

    def record_variable_mutation(self, name: str, value: Any):
        if self._active_trace:
            self._active_trace.local_variables[name] = value


class InstrumentationManager:
    def __init__(self):
        self._instrumentor = Instrumentor()

    def instrument_module(self, module_name: str):
        self._instrumentor.start_instrumentation(module_name)

    def get_traces(self) -> List[Dict]:
        traces = self._instrumentor.get_traces()
        return [
            {
                "func_name": t.func_name,
                "args": t.args,
                "kwargs": t.kwargs,
                "return_value": t.return_value,
                "error": str(t.error) if t.error else None,
                "local_vars": {k: str(v) for k, v in t.local_variables}
            }
            for t in traces
        ]

    def clear_traces(self):
        self._instrumentor.clear_traces()

    def stop_instrumentation(self):
        self._instrumentor.stop_instrumentation()
