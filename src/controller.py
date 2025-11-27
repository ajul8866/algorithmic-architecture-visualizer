"""
Controller module to coordinate visualization workflow.

This module acts as the central point for parsing, instrumenting,
and rendering code, managing the interactions between components.
"""

import os
from typing import Optional, Dict, Any

from .config import config
from .logger import get_logger
from .ast_parser import parse_code_to_ast
from .instrumentation import instrument_and_execute
from .renderers import get_renderer
from .data_models import ArchitecturalGraph

logger = get_logger(__name__)

class VisualizationController:
    """
    Coordinates the process of visualizing code architecture and execution.
    
    This controller handles the end-to-end workflow:
    1. Parse source code into an AST.
    2. (Optional) Instrument and execute code to collect runtime data.
    3. Render the collected data using the configured renderer.
    4. Return the visualization data or serve it via a web interface.
    """
    
    def __init__(self, renderer_config: Optional[Dict[str, Any]] = None):
        """
        Initialize the controller.
        
        Args:
            renderer_config: Optional configuration to override the default renderer settings.
        """
        self.config = config
        # Merge renderer config with defaults if provided
        final_renderer_config = self.config.get('renderer', {})
        if renderer_config:
            if 'options' in renderer_config:
                final_renderer_options = final_renderer_config.get('options', {})
                final_renderer_options.update(renderer_config['options'])
                final_renderer_config['options'] = final_renderer_options
            final_renderer_config.update({k: v for k, v in renderer_config.items() if k != 'options'})
        
        self.renderer_name = final_renderer_config.get('name', 'cytoscape')
        self.renderer_options = final_renderer_config.get('options', {})
        
        logger.info(f"Controller initialized with '{self.renderer_name}' renderer.")
        self.renderer = get_renderer(self.renderer_name, **self.renderer_options)

    def visualize_from_file(self, file_path: str, execute_code: bool = False) -> Dict[str, Any]:
        """
        Generate visualization from a Python source file.
        
        Args:
            file_path: Path to the Python file.
            execute_code: If True, instrument and run the code to get execution data.
            
        Returns:
            A dictionary containing the rendered visualization data.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            source_code = f.read()
        
        return self.visualize_from_string(source_code, execute_code)

    def visualize_from_string(self, source_code: str, execute_code: bool = False) -> Dict[str, Any]:
        """
        Generate visualization from a Python source code string.
        
        Args:
            source_code: The Python source code as a string.
            execute_code: If True, instrument and run the code to get execution data.
            
        Returns:
            A dictionary containing the rendered visualization data.
        """
        logger.info("Parsing source code to build architectural graph...")
        ast_graph = parse_code_to_ast(source_code)
        
        execution_graph = None
        if execute_code:
            logger.info("Instrumenting and executing code...")
            instrumentation_config = self.config.get('instrumentation', {})
            execution_graph = instrument_and_execute(source_code, **instrumentation_config)
        
        logger.info("Rendering visualization...")
        # The renderer now combines both graphs if both are provided
        rendered_data = self.renderer.render(ast_graph, execution_graph)
        
        logger.info("Visualization generation complete.")
        return rendered_data
