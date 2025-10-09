import os
import json
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
from .ast_parser import ASTParser
from .data_models import ProjectGraph, Node, Edge
from .config import Config
from .logger import get_logger

logger = get_logger(__name__)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    def allowed_file(filename):
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in {'py'}
    
    @app.route('/')
    def index():
        return render_template('index.html')
    
    @app.route('/parse', methods=['POST'])
    def parse_code():
        if 'file' in request.files:
            file = request.files['file']
            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                try:
                    parser = ASTParser(filepath)
                    ast_data = parser.parse()
                    control_flow = parser.build_control_flow_graph()
                    
                    # Build project graph
                    project_graph = ProjectGraph()
                    
                    # Add nodes for each function/class
                    for item in ast_data:
                        if item['type'] in ['function', 'class']:
                            node = Node(
                                id=item['name'],
                                type=item['type'],
                                data={
                                    'name': item['name'],
                                    'file': filename,
                                    'start_line': item['line'],
                                    'end_line': item['end_line'],
                                    'ast': item
                                }
                            )
                            project_graph.add_node(node)
                    
                    # Add edges for control flow
                    for flow in control_flow:
                        if 'source' in flow and 'target' in flow:
                            edge = Edge(
                                id=f"{flow['source']}-{flow['target']}",
                                source=flow['source'],
                                target=flow['target'],
                                type=flow.get('type', 'control_flow')
                            )
                            project_graph.add_edge(edge)
                    
                    return jsonify(project_graph.to_dict())
                    
                except Exception as e:
                    logger.error(f"Error parsing file {filename}: {str(e)}")
                    return jsonify({'error': str(e)}), 500
                finally:
                    # Clean up uploaded file
                    if os.path.exists(filepath):
                        os.remove(filepath)
            else:
                return jsonify({'error': 'Invalid file type. Please upload a Python file (.py)'}), 400
        
        elif 'code' in request.form:
            code = request.form['code']
            if not code.strip():
                return jsonify({'error': 'No code provided'}), 400
            
            try:
                # Create a temporary file with the code
                temp_file = os.path.join(app.config['UPLOAD_FOLDER'], 'temp_code.py')
                with open(temp_file, 'w') as f:
                    f.write(code)
                
                parser = ASTParser(temp_file)
                ast_data = parser.parse()
                control_flow = parser.build_control_flow_graph()
                
                # Build project graph
                project_graph = ProjectGraph()
                
                # Add nodes for each function/class
                for item in ast_data:
                    if item['type'] in ['function', 'class']:
                        node = Node(
                            id=item['name'],
                            type=item['type'],
                            data={
                                'name': item['name'],
                                'file': 'temp_code.py',
                                'start_line': item['line'],
                                'end_line': item['end_line'],
                                'ast': item
                            }
                        )
                        project_graph.add_node(node)
                
                # Add edges for control flow
                for flow in control_flow:
                    if 'source' in flow and 'target' in flow:
                        edge = Edge(
                            id=f"{flow['source']}-{flow['target']}",
                            source=flow['source'],
                            target=flow['target'],
                            type=flow.get('type', 'control_flow')
                        )
                        project_graph.add_edge(edge)
                
                return jsonify(project_graph.to_dict())
                
            except Exception as e:
                logger.error(f"Error parsing code: {str(e)}")
                return jsonify({'error': str(e)}), 500
            finally:
                # Clean up temporary file
                if os.path.exists(temp_file):
                    os.remove(temp_file)
        else:
            return jsonify({'error': 'No file or code provided'}), 400
    
    @app.route('/visualize')
    def visualize():
        return render_template('visualize.html')
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
