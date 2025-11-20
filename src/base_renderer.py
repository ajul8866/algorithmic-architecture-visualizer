from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseRenderer(ABC):
    """
    Abstract base class for rendering the collected data.
    Defines the interface for different visualization backends.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    @abstractmethod
    def render(self, data: Dict[str, Any]) -> str:
        """
        Takes the collected execution data and renders it.
        Returns a string representation (e.g., HTML, JSON for a graph).
        """
        pass

    @abstractmethod
    def setup(self) -> None:
        """
        Initializes the renderer environment.
        """
        pass

    def _format_node_data(self, node_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        A helper function to standardize node data for rendering.
        """
        return {
            'id': node_data.get('id'),
            'label': node_data.get('label', str(node_data.get('id'))),
            'type': node_data.get('type', 'default'),
            'data': node_data
        }