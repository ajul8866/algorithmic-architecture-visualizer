"""Web application to serve the algorithmic architecture visualizer.

This module sets up a Flask-based web server that provides endpoints for
inputting code (pasting text or providing a URL), generating visualizations
by orchestrating the AST parser, instrumentation, and rendering modules,
and serving the resulting interactive web-based visualizations.
"""

import io
import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename

# Import necessary modules from the same package
from .config import Config
from .logger import get_logger
from .ast_parser import ASTParser
from .renderers import CytoscapeRenderer
from .data_models import VisualizationData

# Initialize Flask app
app = Flask(__name__)
# Use a configuration object for better management
app.config.from_object(Config)
app.logger.addHandler(get_logger().handlers)

# --- Helper Functions ---

def is_github_url(url):
    """Check if the provided URL is a valid GitHub raw file URL."""
    try:
        parsed = urlparse(url)
        return parsed.netloc == 'raw.githubusercontent.com' and bool(parsed.path)
    except (ValueError, AttributeError):
        return False

def fetch_code_from_url(url):
    """Fetch Python code from a URL.

    Args:
        url (str): The URL pointing to the raw Python file.

    Returns:
        str: The content of the Python file.

    Raises:
        ValueError: If fetching from the URL fails.
    """
    try:
        with urlopen(url, timeout=10) as response:
            # Read content and decode, ensuring it's text
            encoding = response.headers.get_content_charset('utf-8')
            content = response.read().decode(encoding)
        if not content:
            raise ValueError("The URL returned an empty file.")
        return content
    except Exception as e:
        raise ValueError(f"Could not fetch code from URL: {e}")

# --- API Endpoints ---

@app.route('/', methods=['GET'])
def index():
    """Serve the main input page."""
    return render_template('index.html')

@app.route('/visualize', methods=['GET'])
def visualize_page():
    """Serve the page that displays the visualization."""
    # For now, this page expects data to be passed via a separate route.
    # In a more complex app, we might use session or a database.
    return render_template('visualize.html')

@app.route('/api/visualize', methods=['POST'])
def visualize_code():
    """API endpoint to process code and return visualization data."""
    code = None
    temp_dir = None

    try:
        # --- 1. Input Parsing ---
        if 'file' in request.files and request.files['file'].filename:
            file = request.files['file']
            filename = secure_filename(file.filename)
            if not filename.endswith('.py'):
                return jsonify({"error": "Invalid file type. Please upload a .py file."}), 400

            # Use a temporary directory for security and isolation
            temp_dir = tempfile.mkdtemp()
            file_path = os.path.join(temp_dir, filename)
            file.save(file_path)

            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()

        elif request.is_json:
            data = request.get_json()
            if not data or 'code' not in data and 'url' not in data:
                return jsonify({"error": "Request body must contain 'code' or 'url' field."}), 400
            
            if 'url' in data:
                url = data['url']
                if not is_github_url(url):
                    return jsonify({"error": "Invalid or unsupported URL. Please provide a raw GitHub URL."}), 400
                code = fetch_code_from_url(url)
            else:
                code = data['code']

        elif 'code' in request.form:
            code = request.form['code']
        
        # Fallback check if no code was found
        if not code:
            return jsonify({"error": "No code provided."}), 400

        # --- 2. Data Processing Pipeline ---
        app.logger.info("Processing code to generate visualization data...")
        
        # Step 1: Parse the code to get the AST structure
        parser = ASTParser(code)
        ast_nodes = parser.get_nodes()
        
        # Step 2: Create the visualization data model
        vis_data = VisualizationData(
            ast_nodes=ast_nodes,
            # runtime_data will be populated by the client or future endpoint
            runtime_data=[],
            performance_data={}
        )
        
        # Step 3: Render the data into the Cytoscape.js format
        renderer = CytoscapeRenderer(vis_data)
        cytoscape_elements = renderer.render_graph()
        
        # Step 4: Combine and prepare the JSON response
        response_data = {
            "elements": cytoscape_elements,
            "source_code": code  # Send source code back for display in the UI
        }
        
        app.logger.info("Visualization data generated successfully.")
        return jsonify(response_data)

    except ValueError as e:
        app.logger.warning(f"User input error: {str(e)}")
        return jsonify({"error": str(e)}), 400
    except SyntaxError as e:
        app.logger.warning(f"Python syntax error: {str(e)}")
        return jsonify({"error": f"Syntax error in provided code: {str(e)}"}), 400
    except Exception as e:
        app.logger.error(f"An unexpected error occurred: {str(e)}", exc_info=True)
        return jsonify({"error": "An internal server error occurred."}), 500
    finally:
        # --- 3. Cleanup ---
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
                app.logger.debug(f"Cleaned up temporary directory: {temp_dir}")
            except OSError as e:
                app.logger.error(f"Error cleaning up temp dir {temp_dir}: {e}")

# --- Error Handlers ---

@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"error": "Endpoint not found."}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error."}), 500

if __name__ == '__main__':
    # Note: In production, use a proper WSGI server like Gunicorn or uWSGI
    app.logger.info(f"Starting web visualizer server on http://{Config.HOST}:{Config.PORT}")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
