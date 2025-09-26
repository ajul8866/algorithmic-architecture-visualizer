"""
Web-based visualizer for the algorithmic architecture.

This module provides a web interface for rendering and interacting with
visualizations of code execution and system architecture.
"""
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import TCPServer
from typing import Dict, Any, Optional, List
import webbrowser
import threading
import time

from .renderers import CytoscapeRenderer
from .logger import get_logger


class VisualizationHandler(SimpleHTTPRequestHandler):
    """Custom HTTP request handler for serving visualizations."""

    def __init__(self, *args, data: Optional[Dict[str, Any]] = None, **kwargs):
        self.data = data or {}
        super().__init__(*args, **kwargs)

    def do_GET(self):
        """Handle GET requests."""
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            html_content = self._generate_html()
            self.wfile.write(html_content.encode())
        elif self.path == '/data':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            json_data = json.dumps(self.data)
            self.wfile.write(json_data.encode())
        else:
            super().do_GET()

    def _generate_html(self) -> str:
        """Generate the HTML content for the visualization."""
        return '''<!DOCTYPE html>
<html>
<head>
    <title>Algorithmic Architecture Visualizer</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.21.0/cytoscape.min.js"></script>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 0;
            display: flex;
            flex-direction: column;
            height: 100vh;
        }
        #header {
            background-color: #f8f9fa;
            padding: 10px;
            border-bottom: 1px solid #dee2e6;
        }
        #controls {
            display: flex;
            gap: 10px;
            margin-bottom: 10px;
        }
        #controls button {
            padding: 5px 10px;
            border: 1px solid #ced4da;
            border-radius: 3px;
            background-color: #e9ecef;
            cursor: pointer;
        }
        #controls button:hover {
            background-color: #dee2e6;
        }
        #content {
            display: flex;
            flex: 1;
        }
        #cy {
            flex: 1;
            border: 1px solid #dee2e6;
        }
        #info {
            width: 300px;
            padding: 10px;
            background-color: #f8f9fa;
            border-left: 1px solid #dee2e6;
            overflow-y: auto;
        }
        #info h3 {
            margin-top: 0;
            margin-bottom: 10px;
        }
        #info p {
            margin: 5px 0;
        }
        #status {
            margin-top: 10px;
            padding: 5px 10px;
            background-color: #e9ecef;
            border-radius: 3px;
            text-align: center;
        }
    </style>
</head>
<body>
    <div id="header">
        <h1>Algorithmic Architecture Visualizer</h1>
        <div id="controls">
            <button id="reset-btn">Reset View</button>
            <button id="fit-btn">Fit to Screen</button>
            <button id="layout-btn">Change Layout</button>
        </div>
        <div id="status">Loading visualization data...</div>
    </div>
    <div id="content">
        <div id="cy"></div>
        <div id="info">
            <h3>Node Information</h3>
            <div id="node-info">
                <p>Click on a node to view its details.</p>
            </div>
        </div>
    </div>

    <script>
        // Fetch visualization data
        fetch('/data')
            .then(response => response.json())
            .then(data => {
                document.getElementById('status').textContent = 'Visualization loaded successfully';
                initializeVisualization(data);
            })
            .catch(error => {
                console.error('Error fetching visualization data:', error);
                document.getElementById('status').textContent = 'Error loading visualization data';
            });

        function initializeVisualization(data) {
            const cy = cytoscape({
                container: document.getElementById('cy'),
                elements: data.elements,
                style: data.style,
                layout: {
                    name: 'breadthfirst',
                    directed: true,
                    padding: 10
                }
            });

            // Node click event
            cy.on('tap', 'node', function(evt) {
                const node = evt.target;
                const nodeData = node.data();
                updateNodeInfo(nodeData);
            });

            // Reset button
            document.getElementById('reset-btn').addEventListener('click', function() {
                cy.reset();
            });

            // Fit button
            document.getElementById('fit-btn').addEventListener('click', function() {
                cy.fit();
            });

            // Layout button
            let layoutIndex = 0;
            const layouts = ['breadthfirst', 'circle', 'grid', 'cose'];
            document.getElementById('layout-btn').addEventListener('click', function() {
                layoutIndex = (layoutIndex + 1) % layouts.length;
                cy.layout({
                    name: layouts[layoutIndex],
                    directed: true,
                    padding: 10
                }).run();
            });

            function updateNodeInfo(nodeData) {
                const infoDiv = document.getElementById('node-info');
                let infoHTML = `<p><strong>Name:</strong> ${nodeData.id}</p>`;
                
                if (nodeData.type) {
                    infoHTML += `<p><strong>Type:</strong> ${nodeData.type}</p>`;
                }
                
                if (nodeData.line) {
                    infoHTML += `<p><strong>Line:</strong> ${nodeData.line}</p>`;
                }
                
                if (nodeData.col) {
                    infoHTML += `<p><strong>Column:</strong> ${nodeData.col}</p>`;
                }
                
                if (nodeData.code) {
                    infoHTML += `<p><strong>Code:</strong> <code>${nodeData.code}</code></p>`;
                }
                
                if (nodeData.docstring) {
                    infoHTML += `<p><strong>Documentation:</strong> ${nodeData.docstring}</p>`;
                }
                
                infoDiv.innerHTML = infoHTML;
            }
        }
    </script>
</body>
</html>'''


class WebVisualizer:
    """Web-based visualizer for code execution and architecture."""

    def __init__(self, host: str = 'localhost', port: int = 8000):
        """
        Initialize the web visualizer.

        Args:
            host: Host address to bind to
            port: Port number to bind to
        """
        self.host = host
        self.port = port
        self.server = None
        self.logger = get_logger(__name__)

    def visualize(self, data: Dict[str, Any], open_browser: bool = True) -> None:
        """
        Start the web server and visualize the data.

        Args:
            data: Data to visualize
            open_browser: Whether to open a browser automatically
        """
        self.logger.info(f"Starting web server at http://{self.host}:{self.port}")

        # Create a custom handler with data
        handler = lambda *args, **kwargs: VisualizationHandler(*args, data=data, **kwargs)

        try:
            self.server = HTTPServer((self.host, self.port), handler)
            
            # Start server in a separate thread
            server_thread = threading.Thread(target=self.server.serve_forever)
            server_thread.daemon = True
            server_thread.start()
            
            if open_browser:
                webbrowser.open(f"http://{self.host}:{self.port}")
                
            self.logger.info(f"Web server started. Open http://{self.host}:{self.port} in your browser.")
        except Exception as e:
            self.logger.error(f"Failed to start web server: {e}")
            if self.server:
                self.server.server_close()
                self.server = None

    def visualize_from_renderer(self, renderer: CytoscapeRenderer, open_browser: bool = True) -> None:
        """
        Visualize data from a renderer.

        Args:
            renderer: The renderer to get data from
            open_browser: Whether to open a browser automatically
        """
        data = renderer.get_data()
        self.visualize(data, open_browser)

    def stop(self) -> None:
        """Stop the web server."""
        if self.server:
            self.logger.info("Stopping web server")
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
