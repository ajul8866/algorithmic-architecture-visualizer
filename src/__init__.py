"""
Algorithmic Architecture Visualizer

A framework to generate interactive, explorable visualizations of code execution
and system architecture.
"""

__version__ = "0.1.0"

from .ast_parser import AstParser
from .instrumentation import InstrumentationManager

__all__ = [
    'AstParser',
    'InstrumentationManager',
]
