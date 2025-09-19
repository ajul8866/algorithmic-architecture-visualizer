"""
Algorithmic Architecture Visualizer

A framework to generate interactive, explorable visualizations of code execution and system architecture.
"""

from .ast_parser import parse_source
from .instrumentation import Instrumentation
from .renderers import WebRenderer

__version__ = "0.1.0"
__all__ = ["parse_source", "Instrumentation", "WebRenderer"]
