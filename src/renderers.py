class WebRenderer:
    """
    A renderer to generate an interactive web-based graph visualization.
    """
    def __init__(self, graph_data):
        if not isinstance(graph_data, dict):
            raise TypeError(f"graph_data must be a dictionary, got {type(graph_data)}")
        # Expects a dictionary in a format compatible with Cytoscape.js
        # e.g., {'nodes': [...], 'edges': [...]}
        self.graph_data = graph_data

    def render(self):
        """
        Generates the HTML string for the interactive graph visualization.

        Returns:
            str: A string containing the full HTML document.
        """
        # Basic HTML template for Cytoscape.js visualization
        html_template = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Architecture Visualizer</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                #cy {{
                    width: 100%;
                    height: 100%;
                    position: absolute;
                    left: 0;
                    top: 0;
                    background-color: #f9f9f9;
                }}
            </style>
            <script src="https://cdnjs.cloudflare.com/ajax/libs/cytoscape/3.21.0/cytoscape.min.js"></script>
        </head>
        <body>
            <div id="cy"></div>
            <script>
                const graphData = {self.graph_data};
                const cy = cytoscape({{
                    container: document.getElementById('cy'),

                    elements: graphData.elements,

                    style: [
                        {{
                            selector: 'node',
                            style: {{
                                'background-color': '#666',
                                'label': 'data(label)',
                                'text-valign': 'center',
                                'text-halign': 'center',
                                'color': 'white',
                                'text-outline-width': 2,
                                'text-outline-color': '#666'
                            }}
                        }},
                        {{
                            selector: 'edge',
                            style: {{
                                'width': 2,
                                'line-color': '#ccc',
                                'target-arrow-color': '#ccc',
                                'target-arrow-shape': 'triangle'
                            }}
                        }}
                    ],

                    layout: {{
                        name: 'breadthfirst',
                        directed: true
                    }}
                }});
            </script>
        </body>
        </html>
        """
        return html_template

    def save_to_file(self, filename="visualization.html"):
        """
        Saves the generated HTML to a file.

        Args:
            filename (str): The name of the file to save the output.
        """
        if not isinstance(filename, str):
            raise TypeError(f"filename must be a string, got {type(filename)}")
        if not filename.endswith(".html"):
            filename += ".html"

        with open(filename, 'w') as f:
            f.write(self.render())
        print(f"Visualization saved to {filename}")
