import ast
from typing import Dict, List, Any, Optional

class ASTNode:
    def __init__(self, node: ast.AST, parent: Optional['ASTNode'] = None):
        self.node = node
        self.parent = parent
        self.children: List['ASTNode'] = []
        self.type = type(node).__name__
        self.name = self._get_name()
        self.start_line = node.lineno if hasattr(node, 'lineno') else None
        self.end_line = node.end_lineno if hasattr(node, 'end_lineno') else None
        
    def _get_name(self) -> str:
        if isinstance(self.node, ast.FunctionDef):
            return self.node.name
        elif isinstance(self.node, ast.ClassDef):
            return self.node.name
        elif isinstance(self.node, ast.Name):
            return self.node.id
        return self.type.lower()
        
    def add_child(self, child: 'ASTNode'):
        self.children.append(child)
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            'type': self.type,
            'name': self.name,
            'start_line': self.start_line,
            'end_line': self.end_line,
            'children': [child.to_dict() for child in self.children]
        }

class ASTParser:
    def __init__(self, source_code: str):
        self.source_code = source_code
        self.tree = ast.parse(source_code)
        self.root = ASTNode(self.tree)
        self._build_tree()
        
    def _build_tree(self):
        def _walk(node: ast.AST, parent: ASTNode):
            ast_node = ASTNode(node, parent)
            parent.add_child(ast_node)
            for child in ast.iter_child_nodes(node):
                _walk(child, ast_node)
        
        for child in ast.iter_child_nodes(self.tree):
            _walk(child, self.root)
            
    def get_functions(self) -> List[ASTNode]:
        def _find_functions(node: ASTNode) -> List[ASTNode]:
            functions = []
            if node.type == 'FunctionDef':
                functions.append(node)
            for child in node.children:
                functions.extend(_find_functions(child))
            return functions
        return _find_functions(self.root)
        
    def get_classes(self) -> List[ASTNode]:
        def _find_classes(node: ASTNode) -> List[ASTNode]:
            classes = []
            if node.type == 'ClassDef':
                classes.append(node)
            for child in node.children:
                classes.extend(_find_classes(child))
            return classes
        return _find_classes(self.root)
        
    def to_dict(self) -> Dict[str, Any]:
        return self.root.to_dict()
