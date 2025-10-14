"""AST Parser module for building control flow graphs from Python source.

This module provides functionality to parse Python source code,
build an Abstract Syntax Tree (AST), and analyze the structure
to create detailed control flow graphs suitable for visualization.
"""

import ast
import sys
from typing import Dict, List, Optional, Set, Any
from pathlib import Path

from src.logger import setup_logger
from src.data_models import ASTNode, FunctionInfo

logger = setup_logger(__name__)


class ASTParseError(Exception):
    """Custom exception for errors during AST parsing."""
    pass


class ASTParser:
    """Parses Python source code to build AST and control flow graphs."""

    def __init__(self):
        """Initialize the AST parser with state containers."""
        self.nodes: List[ASTNode] = []
        self.edges: List[Dict[str, str]] = []
        self.functions: Dict[str, FunctionInfo] = {}
        self.global_vars: Set[str] = set()
        self.current_function: Optional[str] = None
        self.imports: Dict[str, Set[str]] = {}

    def parse_file(self, filepath: str) -> Dict[str, Any]:
        """Parse a Python file and extract its AST structure.
        
        Args:
            filepath: Path to the Python file to parse.
            
        Returns:
            Dictionary containing nodes, edges, functions, and metadata.
            
        Raises:
            ASTParseError: If file cannot be parsed or has syntax errors.
        """
        if not Path(filepath).exists():
            raise ASTParseError(f"File not found: {filepath}")
            
        if not filepath.endswith('.py'):
            raise ASTParseError(f"Invalid file type: {filepath}. Expected .py file")
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                source_code = f.read()
        except IOError as e:
            raise ASTParseError(f"Failed to read file {filepath}: {str(e)}")
            
        return self.parse_source(source_code, filepath=filepath)

    def parse_source(self, source_code: str, filepath: Optional[str] = None) -> Dict[str, Any]:
        """Parse Python source code to extract AST structure.
        
        Args:
            source_code: The Python source code to parse.
            filepath: Optional path to the source file for reference.
            
        Returns:
            Dictionary containing nodes, edges, functions, and metadata.
            
        Raises:
            ASTParseError: If source code cannot be parsed or has syntax errors.
        """
        # Reset state for new parse
        self.nodes = []
        self.edges = []
        self.functions = {}
        self.global_vars = set()
        self.current_function = None
        self.imports = {}
        
        if not source_code.strip():
            logger.warning("Empty source code provided")
            return {
                "nodes": [],
                "edges": [],
                "functions": {},
                "imports": {},
                "metadata": {
                    "filepath": filepath,
                    "language": "python",
                    "version": f"{sys.version_info.major}.{sys.version_info.minor}"
                }
            }
        
        try:
            tree = ast.parse(source_code, filename=filepath)
        except SyntaxError as e:
            error_msg = f"Syntax error in {filepath or 'source code'}: {str(e)}"
            logger.error(error_msg)
            raise ASTParseError(error_msg) from e
        except Exception as e:
            error_msg = f"Failed to parse {filepath or 'source code'}: {str(e)}"
            logger.error(error_msg)
            raise ASTParseError(error_msg) from e
            
        try:
            # Visit AST nodes to build structure
            self._visit_module(tree)
            
            return {
                "nodes": self.nodes,
                "edges": self.edges,
                "functions": self.functions,
                "imports": self.imports,
                "metadata": {
                    "filepath": filepath,
                    "language": "python",
                    "version": f"{sys.version_info.major}.{sys.version_info.minor}"
                }
            }
        except Exception as e:
            error_msg = f"Error analyzing AST structure: {str(e)}"
            logger.error(error_msg)
            raise ASTParseError(error_msg) from e

    def _visit_module(self, node: ast.Module) -> None:
        """Visit a module node and process its contents."""
        # Create module node
        module_node = ASTNode(
            id="module",
            type="module",
            name=node.__dict__.get('name', '<module>'),
            line=1,
            column=0
        )
        self.nodes.append(module_node)
        
        # Visit all children
        for child in node.body:
            self._visit_node(child, parent_id="module")

    def _visit_node(self, node: ast.AST, parent_id: Optional[str] = None) -> None:
        """Visit any AST node and dispatch to appropriate handler."""
        node_type = type(node).__name__
        
        # Create node for most AST types
        node_id = f"{node_type}_{len(self.nodes)}"
        ast_node = ASTNode(
            id=node_id,
            type=node_type,
            name=getattr(node, 'name', None),
            line=getattr(node, 'lineno', None),
            column=getattr(node, 'col_offset', None)
        )
        self.nodes.append(ast_node)
        
        # Create edge from parent if provided
        if parent_id:
            self.edges.append({
                "source": parent_id,
                "target": node_id,
                "type": "contains"
            })
        
        # Handle specific node types
        if isinstance(node, ast.FunctionDef):
            self._visit_function_def(node, node_id)
        elif isinstance(node, ast.ClassDef):
            self._visit_class_def(node, node_id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            self._visit_import(node)
        elif isinstance(node, ast.Global):
            self._visit_global(node)
        elif isinstance(node, ast.Call):
            self._visit_call(node, node_id)
        
        # Visit child nodes
        for field, value in ast.iter_fields(node):
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, ast.AST):
                        self._visit_node(item, parent_id=node_id)
            elif isinstance(value, ast.AST):
                self._visit_node(value, parent_id=node_id)

    def _visit_function_def(self, node: ast.FunctionDef, node_id: str) -> None:
        """Visit a function definition node."""
        func_name = node.name
        self.current_function = func_name
        
        # Store function information
        self.functions[func_name] = FunctionInfo(
            name=func_name,
            line=node.lineno,
            args=[arg.arg for arg in node.args.args],
            returns=self._get_return_annotation(node),
            decorators=[self._get_decorator_name(d) for d in node.decorator_list]
        )
        
        # Mark function call edges
        if node_id and parent_id := [e['source'] for e in self.edges if e['target'] == node_id]:
            self.edges.append({
                "source": parent_id[0],
                "target": node_id,
                "type": "defines"
            })

    def _visit_class_def(self, node: ast.ClassDef, node_id: str) -> None:
        """Visit a class definition node."""
        # Store class information
        class_info = {
            "name": node.name,
            "line": node.lineno,
            "bases": [self._get_base_name(base) for base in node.bases],
            "methods": []
        }
        
        self.functions[node.name] = FunctionInfo(
            name=node.name,
            line=node.lineno,
            args=[],
            returns=None,
            decorators=[]
        )
        
        # Process class body for methods
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                class_info["methods"].append(item.name)
                
                # Store method with qualified name
                method_name = f"{node.name}.{item.name}"
                self.functions[method_name] = FunctionInfo(
                    name=method_name,
                    line=item.lineno,
                    args=[arg.arg for arg in item.args.args],
                    returns=self._get_return_annotation(item),
                    decorators=[self._get_decorator_name(d) for d in item.decorator_list]
                )

    def _visit_import(self, node: ast.AST) -> None:
        """Visit import statements."""
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname if alias.asname else alias.name
                if "imports" not in self.imports:
                    self.imports["imports"] = set()
                self.imports["imports"].add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module not in self.imports:
                self.imports[module] = set()
            for alias in node.names:
                self.imports[module].add(alias.name)

    def _visit_global(self, node: ast.Global) -> None:
        """Visit global variable declarations."""
        for name in node.names:
            self.global_vars.add(name)

    def _visit_call(self, node: ast.Call, node_id: str) -> None:
        """Visit function call nodes."""
        func_name = self._get_call_name(node)
        if func_name:
            # Create edge representing function call
            if self.current_function:
                self.edges.append({
                    "source": self.current_function,
                    "target": func_name,
                    "type": "calls"
                })

    def _get_call_name(self, node: ast.Call) -> Optional[str]:
        """Extract the name of a function being called."""
        if isinstance(node.func, ast.Name):
            return node.func.id
        elif isinstance(node.func, ast.Attribute):
            return self._get_attribute_chain(node.func)
        return None

    def _get_attribute_chain(self, node: ast.Attribute) -> str:
        """Get the full attribute chain (e.g., obj.method.attr)."""
        if isinstance(node.value, ast.Name):
            return f"{node.value.id}.{node.attr}"
        elif isinstance(node.value, ast.Attribute):
            return f"{self._get_attribute_chain(node.value)}.{node.attr}"
        return node.attr

    def _get_return_annotation(self, node: ast.FunctionDef) -> Optional[str]:
        """Extract return type annotation from function."""
        if node.returns:
            if isinstance(node.returns, ast.Name):
                return node.returns.id
            elif isinstance(node.returns, ast.Attribute):
                return self._get_attribute_chain(node.returns)
            elif isinstance(node.returns, ast.Constant):
                return str(node.returns.value)
        return None

    def _get_decorator_name(self, node: ast.AST) -> str:
        """Extract decorator name."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return self._get_attribute_chain(node)
        elif isinstance(node, ast.Call):
            return self._get_call_name(node) or "<decorator>"
        return "<decorator>"

    def _get_base_name(self, node: ast.AST) -> str:
        """Extract base class name."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return self._get_attribute_chain(node)
        return "<base>"

    def extract_dependencies(self) -> Dict[str, Set[str]]:
        """Extract module dependencies from imports.
        
        Returns:
            Dictionary mapping module names to their imported symbols.
        """
        return self.imports

    def get_function_call_graph(self) -> Dict[str, List[str]]:
        """Build a call graph from the parsed functions.
        
        Returns:
            Dictionary mapping function names to lists of called functions.
        """
        call_graph = {func: [] for func in self.functions.keys()}
        
        for edge in self.edges:
            if edge.get("type") == "calls":
                source = edge["source"]
                target = edge["target"]
                if source in call_graph and target not in call_graph[source]:
                    call_graph[source].append(target)
                    
        return call_graph
