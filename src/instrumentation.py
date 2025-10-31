import sys
import time
import inspect
import functools
from typing import Callable, Dict, Any, Optional, Tuple

from .data_models import (
    Call,
    Variable,
    CallStack,
    InstrumentationState,
    Event,
)
from .performance_tracker import PerformanceTracker
from .logger import get_logger

logger = get_logger(__name__)

# Global state to track instrumentation
class InstrumentationContext:
    def __init__(self):
        self.state = InstrumentationState()
        self.original_functions: Dict[Callable, Callable] = {}
        self.tracker = PerformanceTracker()

_context = InstrumentationContext()


def instrument(func: Callable) -> Callable:
    """
    Decorator to instrument a function for tracking calls and variables.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        func_name = f"{func.__module__}.{func.__qualname__}"
        frame = inspect.currentframe()
        
        try:
            # Get caller info
            caller_frame_record = frame.f_back
            caller_filename = caller_frame_record.f_code.co_filename
            caller_lineno = caller_frame_record.f_lineno
            
            # Log call start
            start_time = time.perf_counter()
            logger.debug(f"CALL START: {func_name} (from {caller_filename}:{caller_lineno})")
            
            # Update performance tracker context
            _context.tracker.update_context(active_function=func_name, line_number=caller_lineno)
            
            # Add call to history
            _context.state.call_history.append(
                Call(
                    function=func_name,
                    line_number=caller_lineno,
                    timestamp=start_time,
                )
            )
            
            # Push to call stack
            _context.state.call_stack.push(
                Call(
                    function=func_name,
                    line_number=caller_lineno,
                    timestamp=start_time,
                )
            )
            
            # Capture initial variables in the function's local scope
            var_states = {
                name: str(value) for name, value in caller_frame_record.f_locals.items()
            }
            _context.state.variable_history.append(
                Variable(
                    name="locals",
                    value=var_states,
                    timestamp=start_time,
                    function=func_name,
                )
            )
            
            # Execute the function
            result = func(*args, **kwargs)
            
            # Log call end
            end_time = time.perf_counter()
            duration = end_time - start_time
            logger.debug(f"CALL END: {func_name} (duration: {duration:.4f}s)")
            
            # Record execution event
            _context.state.execution_events.append(
                Event(
                    type="return",
                    function=func_name,
                    line_number=caller_lineno,
                    timestamp=end_time,
                    data={"duration": duration, "return_value": str(result)},
                )
            )
            
            return result
            
        finally:
            # Always pop from call stack on exit, even on error
            if _context.state.call_stack.is_not_empty():
                popped_call = _context.state.call_stack.pop()
                if popped_call.function != func_name:
                    # This indicates an error or unexpected flow
                    logger.error(f"Call stack mismatch: expected {func_name}, found {popped_call.function}")
                    # To maintain consistency, we should push the popped call back
                    # and find the one we meant to pop.
                    _context.state.call_stack.push(popped_call)
                    # This is a simplistic recovery; a more robust solution would
                    # search the stack.
                    if _context.state.call_stack.is_not_empty():
                         _context.state.call_stack.pop() # Pop the top item and assume it's the correct one

    # Store the original function for potential restoration
    _context.original_functions[func] = wrapper
    return wrapper


def start_instrumentation() -> None:
    """Initialize and start the instrumentation context."""
    logger.info("Starting instrumentation.")
    _context.state = InstrumentationState()
    _context.tracker.start_tracking()


def stop_instrumentation() -> Tuple[InstrumentationState, Any]:
    """
    Stop instrumentation and return the collected state and performance data.
    """
    logger.info("Stopping instrumentation.")
    _context.tracker.stop_tracking()
    performance_data = _context.tracker.get_data()
    # Clear the tracker for the next run
    _context.tracker.clear_data()
    return _context.state, performance_data


def get_current_state() -> InstrumentationState:
    """Returns a copy of the current instrumentation state."""
    return _context.state
