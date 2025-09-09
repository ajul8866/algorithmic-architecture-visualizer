# algorithmic-architecture-visualizer

A framework to generate interactive, explorable visualizations of code execution and system architecture.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

## Features

- Parse Python source code to build a detailed Abstract Syntax Tree (AST) and control flow graph.
- Instrument existing code using monkey-patching to track function calls, variable states, and memory usage at runtime.
- Render an interactive web-based graph of the architecture using a graph library like Cytoscape.js.
- Visualize step-by-step code execution with animation, highlighting the active call stack and variable mutations.
- Display real-time system resource usage, such as CPU, memory, and network I/O, correlated with specific code segments.
- Provide a web interface for users to input code or connect to a repository and generate the visualization on-demand.
