"""
Algorithmic Architecture Visualizer

A framework to generate interactive, explorable visualizations of code execution and system architecture.
"""

from .ast_parser import ASTParser
from .instrumentation import CodeInstrumenter
from .renderers import CytoscapeRenderer
from .web_visualizer import WebVisualizer
from .logger import get_logger, setup_logger
from .config import Config

__version__ = "0.1.0"
__author__ = "Algorithmic Architecture Visualizer Team"

__all__ = [
    "ASTParser",
    "CodeInstrumenter",
    "CytoscapeRenderer",
    "WebVisualizer",
    "get_logger",
    "setup_logger",
    "Config"
]
