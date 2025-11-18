import json
from typing import Dict, Any, List
from src.data_models import ExecutionGraph
from src.logger import get_logger

logger = get_logger(__name__)


class BaseRenderer:
    """
    Base class for rendering the visualization of an execution graph.
    Provides a generic structure to convert ExecutionGraph data into
    a format suitable for a specific visualization library.
    """

    def __init__(self, execution_graph: ExecutionGraph):
        if not execution_graph:
            raise ValueError("ExecutionGraph cannot be None")
        self.graph = execution_graph
        self.rendered_data: Dict[str, Any] = {}

    def _convert_nodes(self) -> List[Dict[str, Any]]:
        """
        Convert ExecutionNode objects to the target renderer's node format.
        Subclasses should implement this for specific libraries (e.g., Cytoscape.js).
        """
        nodes = []
        for node in self.graph.nodes.values():
            node_data = {
                'data': {
                    'id': node.id,
                    'label': node.name, # Primary label
                    'type': node.type,
                    'file': node.file,
                    'line': node.line,
                }
            }
            nodes.append(node_data)
        return nodes

    def _convert_edges(self) -> List[Dict[str, Any]]:
        """
        Convert ExecutionEdge objects to the target renderer's edge format.
        Subclasses should implement this for specific libraries (e.g., Cytoscape.js).
        """
        edges = []
        for edge in self.graph.edges.values():
            edge_data = {
                'data': {
                    'id': f"{edge.source}-{edge.target}",
                    'source': edge.source,
                    'target': edge.target,
                    'label': edge.type or 'call', # Label for the edge
                }
            }
            edges.append(edge_data)
        return edges

    def _process_snapshots(self) -> List[Dict[str, Any]]:
        """
        Process VariableSnapshot objects into a format for rendering.
        This might involve flattening complex objects into JSON-serializable data.
        """
        snapshots = []
        for snap_id, snapshot in self.graph.snapshots.items():
            try:
                # Attempt to serialize snapshots, handle non-serializable objects
                locals_data = self._serialize_dict(snapshot.locals)
                globals_data = self._serialize_dict(snapshot.globals)
            except Exception as e:
                logger.error(f"Failed to serialize snapshot {snap_id}: {e}")
                locals_data, globals_data = {}, {}

            snapshots.append({
                'id': snap_id,
                'locals': locals_data,
                'globals': globals_data,
                'result': self._serialize_value(snapshot.result),
                'exception': snapshot.exception
            })
        return snapshots

    def _serialize_dict(self, data: Dict) -> Dict:
        """
        Helper to recursively serialize a dictionary, handling non-JSON types.
        """
        if not isinstance(data, dict):
            return self._serialize_value(data)
        serialized = {}
        for k, v in data.items():
            try:
                serialized[str(k)] = self._serialize_value(v)
            except Exception:
                serialized[str(k)] = f"<unserializable object of type {type(v).__name__}>"
        return serialized

    def _serialize_value(self, value: Any) -> Any:
        """
        Helper to serialize a single value into a JSON-compatible type.
        """
        if isinstance(value, (str, int, float, bool, type(None))):
            return value
        if isinstance(value, (list, tuple, set)):
            return [self._serialize_value(v) for v in value]
        if isinstance(value, dict):
            return self._serialize_dict(value)
        if hasattr(value, '__dict__'):
            return {
                '_type': f"{type(value).__module__}.{type(value).__name__}",
                '_attrs': self._serialize_dict(value.__dict__)
            }
        return f"<object of type {type(value).__name__}>"

    def render(self) -> str:
        """
        Generate the final visualization data as a string (e.g., JSON).
        This method orchestrates the conversion process.
        """
        logger.info("Starting rendering process...")
        self.rendered_data['nodes'] = self._convert_nodes()
        self.rendered_data['edges'] = self._convert_edges()
        self.rendered_data['snapshots'] = self._process_snapshots()
        
        try:
            json_data = json.dumps(self.rendered_data, indent=2)
            logger.info("Rendering complete.")
            return json_data
        except (TypeError, OverflowError) as e:
            logger.error(f"JSON serialization failed during rendering: {e}")
            return json.dumps({'error': 'Serialization failed', 'details': str(e)})
