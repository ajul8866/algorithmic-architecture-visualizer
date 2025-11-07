"""
Controller for coordinating visualization generation and rendering.

This module acts as the central controller, orchestrating the interaction
between the AST parser, instrumentation, and rendering components to
produce a complete visualization.
"""
import os
import importlib.util
from types import ModuleType
from typing import Optional, Dict, Any, List
from . import logger
from .ast_parser import parse_source
from .instrumentation import Tracer
from .renderers import CytoscapeRenderer
from .performance_tracker import PerformanceTracker
from .data_models import CodeStructure, TraceEvent, Node, Edge


class VisualizationController:
    """
    Orchestrates the process of creating and managing visualizations.

    This class provides a high-level API for:
    1. Parsing source code to build an AST/CFG.
    2. Instrumenting and executing the code to trace its behavior.
    3. Collecting performance metrics during execution.
    4. Generating the final visualization using a renderer.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logger.setup_logger(__name__)
        self.code_structure: Optional[CodeStructure] = None
        self.tracer: Optional[Tracer] = None
        self.performance_tracker: Optional[PerformanceTracker] = None
        self.trace_events: List[TraceEvent] = []

        self._initialize_components()

    def _initialize_components(self) -> None:
        """Initialize or re-initialize the core components."""
        self.logger.debug("Initializing controller components.")
        self.tracer = Tracer()
        self.performance_tracker = PerformanceTracker()

    def load_source_from_file(self, file_path: str) -> CodeStructure:
        """Parses a Python source file and builds the code structure model."""
        self.logger.info(f"Loading source from file: {file_path}")
        if not os.path.exists(file_path):
            self.logger.error(f"File not found: {file_path}")
            raise FileNotFoundError(f"Source file not found at {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            source_code = f.read()

        try:
            self.code_structure = parse_source(source_code, file_path)
            self.logger.info(f"Successfully parsed AST and CFG for {file_path}")
            return self.code_structure
        except Exception as e:
            self.logger.error(f"Failed to parse source file {file_path}: {e}")
            raise

    def execute_and_trace(self, file_path: str, function_name: Optional[str] = None, 
                          args: tuple = (), kwargs: Optional[dict] = None) -> None:
        """Executes the source code and records execution trace and performance."""
        if self.code_structure is None:
            self.logger.error("Code structure not initialized. Call load_source_from_file first.")
            raise RuntimeError("Source code has not been parsed.")

        self.logger.info(f"Executing and tracing code from {file_path}")
        kwargs = kwargs or {}
        
        self._clear_previous_trace()
        
        try:
            module = self._load_module_from_path(file_path)
            self._start_tracking(module)
            
            if function_name:
                self.logger.info(f"Executing specific function: {function_name}")
                func_to_call = getattr(module, function_name)
                func_to_call(*args, **kwargs)
            else:
                self.logger.info("Executing module-level code.")
                # Module-level code is already executed on import

            self._stop_tracking()
            self.logger.info("Execution and tracing complete.")

        except Exception as e:
            self.logger.error(f"Error during code execution: {e}")
            self._stop_tracking() # Ensure tracking is stopped on error
            raise

    def _load_module_from_path(self, file_path: str) -> ModuleType:
        """Dynamically loads a Python module from a file path."""
        spec = importlib.util.spec_from_file_location("dynamic_module", file_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not create module spec for {file_path}")
            
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def _start_tracking(self, module: ModuleType) -> None:
        """Starts tracing and performance monitoring."""
        if not self.tracer or not self.performance_tracker:
            raise RuntimeError("Tracer or PerformanceTracker not initialized.")

        self.tracer.start()
        self.performance_tracker.start()
        self.tracer.patch_module(module)

    def _stop_tracking(self) -> None:
        """Stops tracing and collects all gathered data."""
        if self.tracer:
            self.tracer.stop()
            self.trace_events.extend(self.tracer.get_events())
        if self.performance_tracker:
            self.performance_tracker.stop()
            # In a real implementation, we would correlate performance data with events
            self.logger.info("Collected performance metrics.")

    def _clear_previous_trace(self) -> None:
        """Resets state from any previous execution."""
        self.trace_events.clear()
        if self.tracer:
            self.tracer.clear_events()

    def generate_visualization_data(self) -> Dict[str, Any]:
        """Generates the structured data required for rendering the visualization."""
        if self.code_structure is None:
            self.logger.error("Cannot generate visualization: No code structure available.")
            raise RuntimeError("Source code has not been parsed.")
        
        self.logger.info("Generating visualization data...")
        renderer = CytoscapeRenderer(self.code_structure, self.trace_events)
        viz_data = renderer.render()
        
        self.logger.info("Visualization data generated successfully.")
        return viz_data

    def generate_full_visualization(self, file_path: str, function_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Convenience method to perform the full pipeline in one call.
        
        Loads, executes, and generates visualization data for a given source file.
        """
        self.load_source_from_file(file_path)
        self.execute_and_trace(file_path, function_name=function_name)
        return self.generate_visualization_data()
