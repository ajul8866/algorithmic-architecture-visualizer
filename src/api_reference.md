# API Reference

## `ast_parser.py`

### `parse_source(source_code: str) -> ast.AST`
Parses a string of Python source code into an Abstract Syntax Tree (AST).

**Parameters:**
- `source_code` (str): The Python code as a string.

**Returns:**
- `ast.AST`: The root node of the generated AST.

**Raises:**
- `SyntaxError`: If the source code is not valid Python.

### `build_cfg(ast_tree: ast.AST) -> dict`
Builds a Control Flow Graph (CFG) from an AST.

**Parameters:**
- `ast_tree` (ast.AST): The AST to analyze.

**Returns:**
- `dict`: A dictionary representing the CFG, with nodes as keys and lists of successors as values.

### `extract_function_definitions(ast_tree: ast.AST) -> list[dict]`
Extracts function definitions (name, arguments, docstring) from an AST.

**Parameters:**
- `ast_tree` (ast.AST): The AST to analyze.

**Returns:**
- `list[dict]`: A list of dictionaries, where each dictionary represents a function definition.

---

## `instrumentation.py`

### `instrument_module(module: types.ModuleType, callback: Callable) -> None`
Instruments all functions within a given module to call a callback before and after execution.

**Parameters:**
- `module` (types.ModuleType): The module to instrument.
- `callback` (Callable): A function to be called on function entry/exit. It receives the function object and its arguments.

### `start_tracking(target_path: str, host: str = '127.0.0.1', port: int = 8080) -> None`
Sets up a Flask server to receive telemetry data from instrumented code.

**Parameters:**
- `target_path` (str): The path to the directory or file containing the code to instrument and run.
- `host` (str): The host address for the telemetry server.
- `port` (int): The port for the telemetry server.

---

## `renderers.py`

### `render_graph(graph_data: dict, layout: str = 'breadthfirst') -> str`
Renders a network graph as an interactive HTML string using Cytoscape.js.

**Parameters:**
- `graph_data` (dict): A dictionary containing `nodes` and `edges` lists in Cytoscape.js format.
- `layout` (str): The name of the layout algorithm to use (e.g., 'breadthfirst', 'circle', 'grid').

**Returns:**
- `str`: A string containing the complete HTML for the graph visualization.

### `render_execution_timeline(events: list[dict]) -> str`
Renders a timeline of execution events as an HTML string.

**Parameters:**
- `events` (list[dict]): A list of events, where each event is a dictionary with keys like 'timestamp', 'function_name', 'event_type'.

**Returns:**
- `str`: A string containing the complete HTML for the timeline visualization.

---

## `web_visualizer.py`

### `run_visualizer(data_source: str, port: int = 5000) -> None`
Starts the main web application for the visualizer.

**Parameters:**
- `data_source` (str): The path to the source code to visualize or a pre-generated data file.
- `port` (int): The port on which to run the web application.

### `setup_flask_app(data_source: str) -> flask.Flask`
Configures and returns a Flask application instance with the necessary routes.

**Parameters:**
- `data_source` (str): The path to the data source.

**Returns:**
- `flask.Flask`: The configured Flask application instance.

---

## `controller.py`

### `main(source_path: str) -> None`
Main entry point for orchestrating the visualization pipeline.

**Parameters:**
- `source_path` (str): Path to the Python file or project directory to visualize.

This function performs the following steps:
1.  Parses the source code into an AST.
2.  Builds a Control Flow Graph (CFG).
3.  Instruments and runs the code to collect execution data.
4.  Starts the web visualizer to display the results.

---

## `data_models.py`

### `class FunctionCall`
Represents a single function call event.

**Attributes:**
- `function_name` (str): The name of the function.
- `line_number` (int): The line number where the call occurred.
- `timestamp` (float): The time of the call.
- `args` (dict): A dictionary of argument names and their values.
- `return_value` (any): The value returned by the function.

### `class VariableSnapshot`
Represents the state of variables at a specific point in time.

**Attributes:**
- `timestamp` (float): The time of the snapshot.
- `variables` (dict): A dictionary mapping variable names to their values.
- `scope` (str): The scope (e.g., function name) where the variables were captured.

---

## `performance_tracker.py`

### `class CPUMonitor`
A class to monitor CPU usage.

**Methods:**
- `start()`: Starts the CPU monitoring loop in a background thread.
- `stop()`: Stops the monitoring thread.
- `get_usage() -> list[float]`: Returns a list of CPU usage percentages recorded since monitoring started.

### `class MemoryMonitor`
A class to monitor memory usage.

**Methods:**
- `start()`: Starts the memory monitoring loop in a background thread.
- `stop()`: Stops the monitoring thread.
- `get_usage() -> list[float]`: Returns a list of memory usage percentages recorded since monitoring started.

---

## `config.py`

Contains configuration constants used throughout the application.

**Constants:**
- `TELEMETRY_PORT` (int): The default port for the telemetry server.
- `VISUALIZER_PORT` (int): The default port for the web visualizer.
- `TRACKED_MODULES` (list[str]): A list of module names to be instrumented by default.

---

## `logger.py`

Provides a configured logger instance for the application.

**Functions:**
- `get_logger(name: str) -> logging.Logger`: Returns a configured logger instance with the specified name.
