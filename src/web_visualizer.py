"""
Flask-based web interface for the algorithmic architecture visualizer.
"""
import os
import json
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from . import logger, config
from .controller import VisualizationController

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(APP_ROOT, 'templates')
STATIC_DIR = os.path.join(APP_ROOT, 'static')

app = Flask(__name__, template_folder=TEMPLATES_DIR, static_folder=STATIC_DIR)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = os.path.join(APP_ROOT, 'uploads')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# --- Global Controller ---
# In a production app, this would be managed more carefully, possibly
# with sessions or a database to store state.
controller = VisualizationController(config.get_config())
log = logger.setup_logger(__name__)


@app.route('/')
def index():
    """Renders the main page for uploading/pasting code."""
    return render_template('index.html')


@app.route('/visualize')
def visualize_page():
    """Renders the visualization page."""
    return render_template('visualize.html')


@app.route('/api/visualize', methods=['POST'])
def api_visualize():
    """API endpoint to generate visualization data from code."""
    try:
        file_path = None
        code_content = None
        
        # Check for uploaded file
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename.endswith('.py'):
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                log.info(f"Uploaded file saved to {file_path}")
            else:
                return jsonify({"error": "Invalid file type. Please upload a .py file."}), 400
        
        # Check for pasted code
        elif 'code' in request.form:
            code_content = request.form['code']
            if not code_content.strip():
                return jsonify({"error": "Pasted code is empty."}), 400
            
            # Create a temporary file for the pasted code
            filename = "pasted_code.py"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(code_content)
            log.info(f"Pasted code saved to temporary file {file_path}")

        else:
            return jsonify({"error": "No file or code provided."}), 400

        # Get function name if provided
        function_name = request.form.get('function_name')

        # Run the full visualization pipeline
        log.info(f"Generating visualization for {file_path}")
        visualization_data = controller.generate_full_visualization(file_path, function_name)
        
        # Clean up the temporary uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)

        return jsonify({"status": "success", "data": visualization_data})

    except FileNotFoundError as e:
        log.error(f"File not found: {e}")
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        log.error(f"An unexpected error occurred during visualization: {e}")
        return jsonify({"error": "An internal error occurred. Please check the server logs."}), 500


@app.route('/api/data/<path:filename>')
def serve_data(filename):
    """
    This is a placeholder for a more robust data serving mechanism.
    For large datasets, saving to a temporary file and serving it
    might be better than passing it all in the JSON response.
    """
    # In a real implementation, you would generate a file with the visualization data
    # and serve it from here.
    # For now, this is not used as we pass data directly in the JSON response.
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


if __name__ == '__main__':
    # Note: Flask's development server is not suitable for production.
    # Use a production WSGI server like gunicorn or uWSGI.
    debug_mode = config.get_config().get('FLASK_DEBUG', False)
    app.run(debug=debug_mode)
