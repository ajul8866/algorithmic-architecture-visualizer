"""Main web interface for the visualizer using Flask.

This module provides the primary entry point for the web application,
serving the frontend and handling API requests for visualization generation.
"""

import os
import logging
import uuid
from datetime import datetime
from typing import Dict, Any, Tuple

from flask import Flask, render_template, request, jsonify, flash, url_for, redirect
from werkzeug.utils import secure_filename

from .controller import VisualizerController
from .data_models import Graph, ExecutionFrame, PerformanceSnapshot
from .config import app_config
from .logger import get_logger

# Initialize logger
logger = get_logger(__name__)

# Get the absolute path of the directory containing this file
# This ensures templates are found reliably
THIS_DIR = os.path.dirname(os.path.abspath(__file__))

# Initialize Flask App
app = Flask(
    __name__,
    template_folder=os.path.join(THIS_DIR, 'templates')
)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.secret_key = os.urandom(24)  # Needed for flashing messages
app.config['UPLOAD_FOLDER'] = app_config.UPLOAD_FOLDER

# Initialize controller
controller = VisualizerController()


def _render_error_page(error_message: str, status_code: int = 500) -> Tuple[str, int]:
    """Renders a generic error page with the provided message."""
    logger.error(f"Rendering error page: {error_message}")
    return render_template('error.html', error=error_message), status_code


def _handle_jsonify_error(error: Exception) -> Tuple[Dict[str, str], int]:
    """Formats an exception into a JSON response for API endpoints."""
    logger.error(f"API Error: {error}", exc_info=True)
    return jsonify({"error": str(error)}), 400


def _validate_input_text(text: str) -> None:
    """Validates user-submitted text input for code."""
    if not text or not text.strip():
        raise ValueError("Input code cannot be empty.")
    if len(text) > 10000:  # Example limit
        raise ValueError("Input code is too long (max 10000 characters).")


def _validate_file_upload(file) -> None:
    """Validates the uploaded file."""
    if file.filename == '':
        raise ValueError("No file selected.")
    
    filename = secure_filename(file.filename)
    if not filename or '.' not in filename:
        raise ValueError("Invalid file name.")
        
    extension = filename.rsplit('.', 1)[1].lower()
    if extension != 'py':
        raise ValueError("Only Python (.py) files are allowed.")


@app.route('/')
def index() -> str:
    """Serves the main index page."""
    logger.info("Serving index page.")
    return render_template('index.html')


@app.route('/visualize')
def visualize_page() -> str:
    """Serves the visualization page where results are displayed."""
    logger.info("Serving visualize page.")
    return render_template('visualize.html')


@app.route('/api/visualize', methods=['POST'])
def api_visualize() -> Any:
    """API endpoint to generate visualization from provided code or file."""
    logger.info("Received request at /api/visualize")
    
    try:
        source_code = None
        session_id = str(uuid.uuid4())
        
        # --- Handle File Upload ---
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename != '':
                logger.info("Processing file upload.")
                _validate_file_upload(file)
                source_code = file.read().decode('utf-8')
        
        # --- Handle Text Input ---
        elif 'code' in request.form:
            code_text = request.form['code']
            logger.info("Processing text input.")
            _validate_input_text(code_text)
            source_code = code_text
            
        else:
            raise ValueError("Request must contain a 'code' field or a 'file'.")
        
        # --- Generate Visualization ---
        logger.info(f"Generating visualization for session {session_id}.")
        result: Dict[str, Any] = controller.generate_visualization(
            source_code=source_code, session_id=session_id
        )

        if not result or 'nodes' not in result:
            logger.error("Controller returned an invalid or empty result.")
            raise RuntimeError("Failed to generate visualization data.")

        logger.info("Successfully generated visualization.")
        return jsonify({"status": "success", "data": result, "session_id": session_id})

    except ValueError as e:
        return _handle_jsonify_error(e)
    except Exception as e:
        # Catch any other unexpected errors
        logger.critical(f"An unexpected error occurred in /api/visualize: {e}", exc_info=True)
        return jsonify({"error": "An internal server error occurred."}), 500


@app.route('/api/execute', methods=['POST'])
def api_execute() -> Any:
    """API endpoint to run a snippet and return its execution trace."""
    logger.info("Received request at /api/execute")
    try:
        if 'code' not in request.form:
            raise ValueError("Request must contain a 'code' field.")
        
        source_code = request.form['code']
        _validate_input_text(source_code)
        
        session_id = str(uuid.uuid4())
        logger.info(f"Generating execution trace for session {session_id}.")
        
        trace: list[Dict[str, Any]] = controller.run_and_trace(
            source_code, session_id
        )
        
        logger.info("Successfully generated execution trace.")
        return jsonify({"status": "success", "trace": trace})

    except (ValueError, SyntaxError) as e:
        return _handle_jsonify_error(e)
    except Exception as e:
        logger.critical(f"An unexpected error occurred in /api/execute: {e}", exc_info=True)
        return jsonify({"error": "An internal server error occurred."}), 500


@app.errorhandler(413)
def too_large(e) -> Tuple[str, int]:
    """Handler for file size errors."""
    error_message = "File is too large. The maximum size is 16MB."
    return _render_error_page(error_message, 413)


@app.errorhandler(500)
def internal_error(e) -> Tuple[str, int]:
    """Handler for general server errors."""
    error_message = "An internal server error occurred. Please try again later."
    return _render_error_page(error_message, 500)


if __name__ == '__main__':
    # Basic development server setup
    logger.info("Starting Flask development server.")
    app.run(host='0.0.0.0', port=app_config.WEB_PORT, debug=app_config.FLASK_DEBUG)
